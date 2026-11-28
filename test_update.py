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
        zapret = update.patch_profile(self.profile)
        self.assertEqual(self.profile, original)
        self.assertEqual(zapret["rules"][:2] + zapret["rules"][6:], original["rules"])
        self.assertEqual(zapret["metadata"], original["metadata"])
        youtube, discord, tiktok, marketplaces = zapret["rules"][2:6]
        for rule, name, outbound in (
            (youtube, "geosite-youtube", "direct"),
            (discord, "geosite-discord", "direct"),
            (tiktok, "geosite-tiktok", "proxy"),
        ):
            self.assertEqual(rule["outbound"], outbound)
            self.assertEqual(rule["rule_set"], [name])
        self.assertEqual(marketplaces["outbound"], "proxy")
        self.assertEqual(set(marketplaces["domain_suffix"]),
                         {"ggsel.net", "ggsel.com", "plati.ru", "plati.market"})

    def test_rejects_missing_or_misordered_dns_and_disabled_proxy(self):
        dns, resolve, proxy, reject = self.profile["rules"]
        for rules in ([proxy, dns], [resolve, proxy], [dns, {**proxy, "disabled": True}], [dns, reject], [dns, None]):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                update.patch_profile({**self.profile, "rules": rules})

    def test_invalid_output_cannot_replace_either_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            filenames = ("routing.json", "routing-original.json")
            for filename in filenames:
                (output / filename).write_bytes(b"last good profile")
            with self.assertRaises(ValueError):
                update.write_profiles(output, self.profile, {"invalid": float("nan")})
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
