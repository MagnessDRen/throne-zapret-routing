import base64
import copy
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

import update


class RoutingUpdateTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "kind": "throne-route-profile",
            "v": 1,
            "name": "Upstream",
            "default_outbound": "direct",
            "rules": [
                {"action": "hijack-dns", "protocol": "dns"},
                {"action": "resolve"},
                {"action": "route", "outbound": "proxy", "rule_set": ["geoip-ru-blocked"]},
                {"action": "reject", "domain": ["example.com"]},
            ],
            "metadata": {"example": True},
        }

    def test_decodes_all_supported_formats(self):
        plain = json.dumps(self.profile).encode()
        encoded = base64.urlsafe_b64encode(plain).rstrip(b"=")
        for payload in (b"\xef\xbb\xbf" + plain, encoded, b"throne://route/" + encoded):
            with self.subTest(payload=payload[:20]):
                self.assertEqual(update.decode_profile(payload), self.profile)

    def test_rejects_unknown_formats(self):
        for payload in (b"invalid!", b'{"kind":"throne-route-profile","v":true}',
                        b'{"kind":"throne-route-profile","v":2}', b'{"kind":"throne-route-profile","v":1,"raw":true}'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                update.decode_profile(payload)

    def test_preserves_upstream_and_inserts_overrides_before_proxy(self):
        original = copy.deepcopy(self.profile)
        zapret = update.patch_profile(
            self.profile, "Blocked +Zapret", "direct",
            [*update.ZAPRET_RULES, *update.SHARED_PROXY_RULES],
        )
        self.assertEqual(self.profile, original)
        self.assertEqual(zapret["rules"][:2] + zapret["rules"][7:], original["rules"])
        self.assertEqual(zapret["metadata"], original["metadata"])
        youtube, discord, tiktok, marketplaces, streaming = zapret["rules"][2:7]
        for rule, name, outbound in (
            (youtube, "geosite-youtube", "direct"),
            (discord, "geosite-discord", "direct"),
            (tiktok, "geosite-tiktok", "proxy"),
        ):
            self.assertEqual(rule["outbound"], outbound)
            self.assertEqual(rule["rule_set"], [name])
        self.assertEqual(marketplaces["outbound"], "proxy")
        self.assertEqual(set(marketplaces["domain_suffix"]),
                         {"ggsel.net", "ggsel.com", "plati.io", "plati.ru", "plati.market"})
        self.assertEqual(streaming["outbound"], "proxy")
        self.assertEqual(set(streaming["rule_set"]), {"geosite-spotify", "geosite-netflix"})

    def test_rejects_missing_or_misordered_dns_and_disabled_proxy(self):
        dns, resolve, proxy, reject = self.profile["rules"]
        for rules in ([proxy, dns], [resolve, proxy], [dns, {**proxy, "disabled": True}], [dns, reject], [dns, None]):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                update.patch_profile({**self.profile, "rules": rules}, "Blocked +Zapret", "direct", [])

    def test_main_generates_four_profiles_and_preserves_bypass_priorities(self):
        dns = self.profile["rules"][0]
        private = {"action": "route", "outbound": "direct", "ip_is_private": True}
        russia = {"action": "route", "outbound": "direct", "rule_set": ["geosite-category-ru"]}
        bypass = {
            **self.profile, "name": "Bypass Russia", "default_outbound": "proxy",
            "rules": [dns, private, russia],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with patch("update.Path.cwd", return_value=output), patch.dict(
                "update.os.environ", {"UPSTREAM_URL": "https://example.org/blocked"}, clear=True
            ), patch("update.download_profile", side_effect=[
                json.dumps(self.profile).encode(), json.dumps(bypass).encode(),
            ]) as download:
                update.main()
            download.assert_called_with(update.BYPASS_UPSTREAM_URL)
            profiles = {
                file.name: json.loads(file.read_bytes()) for file in output.glob("*.json")
            }
        self.assertEqual(set(profiles), {
            "routing-original.json", "routing.json",
            "bypass-russia-original.json", "bypass-russia.json",
        })
        for base, original, customized in (
            (self.profile, "routing-original.json", "routing.json"),
            (bypass, "bypass-russia-original.json", "bypass-russia.json"),
        ):
            for filename, zapret_rules in (
                (original, []), (customized, update.ZAPRET_RULES),
            ):
                with self.subTest(filename=filename):
                    profile = profiles[filename]
                    self.assertEqual(profile["default_outbound"], base["default_outbound"])
                    self.assertEqual(profile["rules"], [
                        *base["rules"][:2], *zapret_rules, *update.SHARED_PROXY_RULES,
                        *base["rules"][2:],
                    ])
            self.assertEqual(profiles[original]["name"], base["name"])
        self.assertEqual(profiles["bypass-russia.json"]["name"], "Bypass Russia +Zapret")

    def test_invalid_output_cannot_replace_any_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            filenames = (
                "routing.json", "routing-original.json",
                "bypass-russia-original.json", "bypass-russia.json",
            )
            for filename in filenames:
                (output / filename).write_bytes(b"last good profile")
            with self.assertRaises(ValueError):
                profiles = dict.fromkeys(filenames, self.profile)
                profiles["bypass-russia.json"] = {"invalid": float("nan")}
                update.write_profiles(output, profiles)
            for filename in filenames:
                self.assertEqual((output / filename).read_bytes(), b"last good profile")

    def test_retries_temporary_error(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"profile"
        error = urllib.error.HTTPError("https://example.org", 503, "Unavailable", {}, None)
        with patch("update.urllib.request.urlopen", side_effect=[error, response]) as request:
            with patch("update.time.sleep") as sleep:
                self.assertEqual(update.download_profile("https://example.org"), b"profile")
        self.assertEqual(request.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_does_not_retry_not_found(self):
        error = urllib.error.HTTPError("https://example.org", 404, "Not Found", {}, None)
        with patch("update.urllib.request.urlopen", side_effect=error) as request:
            with self.assertRaises(urllib.error.HTTPError):
                update.download_profile("https://example.org")
        request.assert_called_once()


if __name__ == "__main__":
    unittest.main()
