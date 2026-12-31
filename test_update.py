import base64
import copy
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

import update


FIXTURES = Path(__file__).with_name("fixtures")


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
        self.assertEqual(zapret["rules"][:2] + zapret["rules"][12:], original["rules"])
        self.assertEqual(zapret["metadata"], original["metadata"])
        agent, youtube, discord, discord_voice, domains, google, telegram, tiktok, marketplaces, streaming = zapret["rules"][2:12]
        self.assertEqual(agent["outbound"], "proxy")
        self.assertTrue({"Antigravity.exe", "language_server.exe", "agy.exe"} <= set(agent["process_name"]))
        self.assertEqual(domains["outbound"], "proxy")
        self.assertTrue({"googleapis.com", "google.com", "google"} <= set(domains["domain_suffix"]))
        self.assertEqual(google["outbound"], "proxy")
        self.assertEqual(set(google["rule_set"]), {"geoip-google", "geosite-google"})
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
        self.assertEqual(discord_voice["outbound"], "direct")
        self.assertEqual(telegram["outbound"], "proxy")
        self.assertEqual(set(telegram["rule_set"]), {"geoip-telegram", "geosite-telegram"})

    def test_rejects_misordered_dns_missing_public_proxy_and_disabled_proxy(self):
        dns, resolve, proxy, reject = self.profile["rules"]
        for rules in ([proxy, dns], [dns, {**proxy, "disabled": True}], [dns, reject], [dns, None]):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                update.patch_profile({**self.profile, "rules": rules}, "Blocked +Zapret", "direct", [])

    def test_inserts_before_public_route_even_when_it_uses_the_default_outbound(self):
        resolve, proxy = self.profile["rules"][1:3]
        direct = {"action": "route", "outbound": "direct", "rule_set": ["geosite-telegram"]}
        rules = [resolve, direct, proxy]
        patched = update.patch_profile(
            {**self.profile, "rules": rules}, "Blocked", "direct", [update.TELEGRAM_RULE],
        )
        self.assertEqual(patched["rules"], [resolve, update.ANTIGRAVITY_RULE, update.TELEGRAM_RULE, direct, proxy])

    def test_rejects_a_local_network_rule_after_a_public_route(self):
        public = self.profile["rules"][2]
        local = {"action": "route", "outbound": "direct", "ip_is_private": True}
        with self.assertRaisesRegex(ValueError, "local network rules"):
            update.patch_profile(
                {**self.profile, "rules": [public, local]}, "Blocked", "direct", [update.TELEGRAM_RULE],
            )

    def test_generates_from_both_dns_less_upstream_exports(self):
        blocked_data = (FIXTURES / "Proxy_Russia_Blocked.36b5533").read_bytes()
        bypass_data = (FIXTURES / "Bypass_Russia.36b5533").read_bytes()
        blocked = update.decode_profile(blocked_data)
        bypass = update.decode_profile(bypass_data)
        for profile in (blocked, bypass):
            self.assertFalse(any(rule["action"] == "hijack-dns" for rule in profile["rules"]))

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with patch("update.Path.cwd", return_value=output), patch.dict(
                "update.os.environ", {"UPSTREAM_URL": "https://example.org/blocked"}, clear=True,
            ), patch("update.download_profile", side_effect=[blocked_data, bypass_data]):
                update.main()
            generated = {path.name: json.loads(path.read_bytes()) for path in output.glob("*.json")}

        voice_proxy = blocked["rules"][1]
        self.assertEqual(voice_proxy["outbound"], "proxy")
        self.assertEqual(update.ZAPRET_RULES[2]["ip_cidr"], voice_proxy["ip_cidr"])
        local, russia_only, blocked_sites, russia = bypass["rules"]
        self.assertTrue(local["ip_is_private"])
        self.assertIn("home.arpa", local["domain_suffix"])
        self.assertEqual(local["outbound"], "direct")
        self.assertEqual([russia_only["outbound"], blocked_sites["outbound"], russia["outbound"]],
                         ["direct", "proxy", "direct"])
        self.assertEqual(
            {filename: profile["rules"] for filename, profile in generated.items()},
            {
                "routing-original.json": [update.ANTIGRAVITY_RULE, *update.SHARED_PROXY_RULES, *blocked["rules"]],
                "routing.json": [update.ANTIGRAVITY_RULE, *update.ZAPRET_RULES, *update.SHARED_PROXY_RULES, *blocked["rules"]],
                "bypass-russia-original.json": [local, update.ANTIGRAVITY_RULE, *update.SHARED_PROXY_RULES, *bypass["rules"][1:]],
                "bypass-russia.json": [local, update.ANTIGRAVITY_RULE, *update.ZAPRET_RULES, *update.SHARED_PROXY_RULES, *bypass["rules"][1:]],
            },
        )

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
                        *base["rules"][:2], update.ANTIGRAVITY_RULE, *zapret_rules, *update.SHARED_PROXY_RULES,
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
