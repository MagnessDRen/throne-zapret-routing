import os
import json
import copy
import base64
import urllib.request
from pathlib import Path

SOURCE = os.environ["UPSTREAM_URL"]

# Download upstream profile
request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "Throne-Zapret-Updater"}
)

with urllib.request.urlopen(request, timeout=30) as response:
    raw = response.read().decode("utf-8-sig").strip()

# Decode Throne profile
if raw.startswith("throne://route/"):
    raw = raw.removeprefix("throne://route/")

if not raw.startswith("{"):
    raw += "=" * (-len(raw) % 4)
    raw = base64.urlsafe_b64decode(raw).decode("utf-8")

profile = json.loads(raw)

# Validate upstream profile
if profile.get("kind") != "throne-route-profile":
    raise ValueError("Invalid upstream profile")

if profile.get("v") != 1 or profile.get("raw"):
    raise ValueError("Unsupported profile format")

rules = profile.get("rules")

if not isinstance(rules, list) or not rules:
    raise ValueError("Upstream rules are missing")

if not all(isinstance(rule, dict) for rule in rules):
    raise ValueError("Invalid routing rules")

if profile.get("default_outbound") != "direct":
    raise ValueError("Upstream default outbound changed")

if not any(rule.get("outbound") == "proxy" for rule in rules):
    raise ValueError("Upstream proxy rules are missing")

# Preserve the original profile
original = copy.deepcopy(profile)

# Create the Zapret profile
zapret = copy.deepcopy(profile)

exceptions = [
    {
        "action": "route",
        "name": "YouTube via Zapret",
        "outbound": "direct",
        "rule_set": ["geosite-youtube"],
        "type": "custom"
    },
    {
        "action": "route",
        "name": "Discord via Zapret",
        "outbound": "direct",
        "rule_set": ["geosite-discord"],
        "type": "custom"
    },
    {
        "action": "route",
        "name": "TikTok via VPN",
        "outbound": "proxy",
        "rule_set": ["geosite-tiktok"],
        "type": "custom"
    }
]

# Keep leading DNS handling rules
position = 0

while position < len(rules):
    if rules[position].get("action") != "hijack-dns":
        break
    position += 1

zapret["rules"] = (
    rules[:position]
    + exceptions
    + rules[position:]
)

zapret["name"] = "Proxy Russia Blocked + Zapret"

# Save both profiles
def save_profile(filename, data):
    output = Path(filename)
    temporary = output.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )

    temporary.replace(output)
    print(f"Generated: {filename}")

save_profile("routing-original.json", original)
save_profile("routing.json", zapret)

print(f"Original rules: {len(original['rules'])}")
print(f"Zapret rules: {len(zapret['rules'])}")
print("Both profiles generated successfully.")
