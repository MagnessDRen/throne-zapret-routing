import base64
import http.client
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


ROUTE_LINK_PREFIX = "throne://route/"
RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}
CUSTOM_RULES = [
    {
        "action": "route",
        "name": "YouTube via Zapret",
        "outbound": "direct",
        "rule_set": ["geosite-youtube"],
        "type": "custom",
    },
    {
        "action": "route",
        "name": "Discord via Zapret",
        "outbound": "direct",
        "rule_set": ["geosite-discord"],
        "type": "custom",
    },
    {
        "action": "route",
        "name": "TikTok via VPN",
        "outbound": "proxy",
        "rule_set": ["geosite-tiktok"],
        "type": "custom",
    },
    {
        "action": "route",
        "name": "Marketplaces via VPN",
        "outbound": "proxy",
        "domain_suffix": ["ggsel.com", "ggsel.net", "plati.market", "plati.ru"],
        "type": "custom",
    },
]


def download_profile(source):
    request = urllib.request.Request(
        source, headers={"User-Agent": "Throne-Zapret-Updater"}
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in RETRYABLE_STATUS or attempt == 2:
                raise
            error.close()
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead):
            if attempt == 2:
                raise
        delay = 2 ** attempt
        print(f"Temporary upstream download failure. Retrying in {delay}s.", flush=True)
        time.sleep(delay)


def decode_profile(data):
    raw = data.decode("utf-8-sig").strip()
    if not raw.startswith("{"):
        payload = raw.removeprefix(ROUTE_LINK_PREFIX)
        payload += "=" * (-len(payload) % 4)
        raw = base64.b64decode(payload, altchars=b"-_", validate=True).decode("utf-8-sig")
    profile = json.loads(raw)
    if not isinstance(profile, dict) or profile.get("kind") != "throne-route-profile":
        raise ValueError("Invalid upstream profile kind")
    version = profile.get("v")
    if type(version) is not int or version != 1 or profile.get("raw"):
        raise ValueError("Unsupported profile format")
    return profile


def patch_profile(profile):
    if profile.get("default_outbound") != "direct":
        raise ValueError("Upstream default outbound changed")
    rules = profile.get("rules")
    if not isinstance(rules, list) or not rules or not all(isinstance(rule, dict) for rule in rules):
        raise ValueError("Invalid or missing upstream rules")

    first_proxy = None
    last_dns = None
    for index, rule in enumerate(rules):
        if rule.get("disabled"):
            continue
        action = rule.get("action", "route")
        if action == "hijack-dns":
            last_dns = index
        if first_proxy is None and action == "route" and rule.get("outbound") == "proxy":
            first_proxy = index

    if first_proxy is None:
        raise ValueError("Upstream proxy rules are missing")
    if last_dns is None or last_dns >= first_proxy:
        raise ValueError("Upstream DNS rules must precede the first proxy rule")

    return {
        **profile,
        "name": "Proxy Russia Blocked + Zapret",
        "rules": rules[:first_proxy] + CUSTOM_RULES + rules[first_proxy:],
    }


def write_profiles(directory, original, zapret):
    profiles = {"routing-original.json": original, "routing.json": zapret}
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        for filename, profile in profiles.items():
            content = json.dumps(profile, indent=2, ensure_ascii=False, allow_nan=False)
            (Path(staging) / filename).write_text(content + "\n", encoding="utf-8", newline="\n")

        for filename in profiles:
            (Path(staging) / filename).replace(directory / filename)


def main():
    original = decode_profile(download_profile(os.environ["UPSTREAM_URL"]))
    zapret = patch_profile(original)
    write_profiles(Path.cwd(), original, zapret)
    print(f"Generated both profiles ({len(original['rules'])} upstream rules).")


if __name__ == "__main__":
    main()
