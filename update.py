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
BYPASS_UPSTREAM_URL = "https://raw.githubusercontent.com/throneproj/routeprofiles/profile/Bypass_Russia"
RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}
ANTIGRAVITY_RULE = {
    "action": "route",
    "name": "Antigravity via VPN",
    "outbound": "proxy",
    "process_name": ["Antigravity.exe", "language_server.exe", "language_server_windows_x64.exe", "agy.exe"],
    "type": "custom",
}
GOOGLE_RULES = [
    {
        "action": "route",
        "name": "Google APIs and Antigravity via VPN",
        "outbound": "proxy",
        "domain_suffix": [
            "google", "google.com", "google.ru", "googleapis.com", "googleusercontent.com",
            "gstatic.com", "googleapis.cn", "google.dev", "googlecloud.com", "gvt1.com",
            "googlevideo.com", "youtube.com", "youtu.be", "ytimg.com",
        ],
        "type": "custom",
    },
    {
        "action": "route",
        "name": "Google domains and IPs via VPN",
        "outbound": "proxy",
        "rule_set": ["geosite-google", "geoip-google"],
        "type": "custom",
    },
]
ZAPRET_RULES = [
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
        "name": "Discord voice servers via Zapret",
        "outbound": "direct",
        "ip_cidr": ["66.22.192.0/18", "138.128.140.240/28"],
        "type": "custom",
    },
]
TELEGRAM_RULE = {
    "action": "route",
    "name": "Telegram via VPN",
    "outbound": "proxy",
    "rule_set": ["geoip-telegram", "geosite-telegram"],
    "type": "custom",
}
TIKTOK_RULE = {
    "action": "route",
    "name": "TikTok via VPN",
    "outbound": "proxy",
    "rule_set": ["geosite-tiktok"],
    "type": "custom",
}
MARKETPLACES_RULE = {
    "action": "route",
    "name": "Marketplaces via VPN",
    "outbound": "proxy",
    "domain_suffix": ["ggsel.com", "ggsel.net", "plati.io", "plati.market", "plati.ru"],
    "type": "custom",
}
STREAMING_RULE = {
    "action": "route",
    "name": "Spotify and Netflix via VPN",
    "outbound": "proxy",
    "rule_set": ["geosite-spotify", "geosite-netflix"],
    "type": "custom",
}
SHARED_PROXY_RULES = [*GOOGLE_RULES, TELEGRAM_RULE, TIKTOK_RULE, MARKETPLACES_RULE, STREAMING_RULE]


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


def patch_profile(profile, name, default_outbound, custom_rules):
    if profile.get("default_outbound") != default_outbound:
        raise ValueError(f"{name}: upstream default outbound changed")
    rules = profile.get("rules")
    if not isinstance(rules, list) or not rules or not all(isinstance(rule, dict) for rule in rules):
        raise ValueError("Invalid or missing upstream rules")

    competing_outbound = {"direct": "proxy", "proxy": "direct"}[default_outbound]
    first_public = None
    last_dns = -1
    last_local = -1
    has_competing_route = False
    for index, rule in enumerate(rules):
        if rule.get("disabled"):
            continue
        action = rule.get("action", "route")
        outbound = rule.get("outbound")
        if action == "hijack-dns":
            last_dns = index
        elif action == "route" and outbound == "direct" and rule.get("ip_is_private") is True and not rule.get("invert"):
            last_local = index
        elif action in {"route", "reject", "bypass"}:
            if first_public is None:
                first_public = index
            if action == "route" and outbound == competing_outbound:
                has_competing_route = True

    if not has_competing_route:
        raise ValueError(f"{name}: upstream public {competing_outbound} rules are missing")
    # Throne prepends sniff and DNS hijacking when it builds a non-raw
    # profile. Older upstream exports may also have an explicit DNS rule.
    if last_dns >= first_public:
        raise ValueError(f"{name}: upstream DNS rules must precede public routing rules")
    if last_local >= first_public:
        raise ValueError(f"{name}: upstream local network rules must precede public routing rules")

    return {
        **profile,
        "name": name,
        "rules": rules[:first_public] + [ANTIGRAVITY_RULE] + custom_rules + rules[first_public:],
    }


def write_profiles(directory, profiles):
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        for filename, profile in profiles.items():
            content = json.dumps(profile, indent=2, ensure_ascii=False, allow_nan=False)
            (Path(staging) / filename).write_text(content + "\n", encoding="utf-8", newline="\n")

        for filename in profiles:
            (Path(staging) / filename).replace(directory / filename)


def main():
    blocked = decode_profile(download_profile(os.environ["UPSTREAM_URL"]))
    bypass = decode_profile(download_profile(
        os.environ.get("BYPASS_UPSTREAM_URL", BYPASS_UPSTREAM_URL)
    ))
    profiles = {
        "routing-original.json": patch_profile(
            blocked, blocked["name"], "direct", SHARED_PROXY_RULES,
        ),
        "routing.json": patch_profile(
            blocked, "Proxy Russia Blocked +Zapret", "direct",
            [*ZAPRET_RULES, *SHARED_PROXY_RULES],
        ),
        "bypass-russia-original.json": patch_profile(
            bypass, bypass["name"], "proxy", SHARED_PROXY_RULES,
        ),
        "bypass-russia.json": patch_profile(
            bypass, "Bypass Russia +Zapret", "proxy",
            [*ZAPRET_RULES, *SHARED_PROXY_RULES],
        ),
    }
    write_profiles(Path.cwd(), profiles)
    print(f"Generated {len(profiles)} profiles.")


if __name__ == "__main__":
    main()
