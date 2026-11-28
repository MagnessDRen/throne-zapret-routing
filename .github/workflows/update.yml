import os
import json
import base64
import urllib.request
from pathlib import Path

SOURCE = os.environ["UPSTREAM_URL"]
OUTPUT = Path("routing.json")

# Download upstream profile
request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "Throne-Zapret-Updater"}
)

with urllib.request.urlopen(request, timeout=30) as response:
    raw = response.read().decode("utf-8-sig").strip()

# Support JSON and Throne share links
if raw.startswith("throne://route/"):
    raw = raw.removeprefix("throne://route/")

if not raw.startswith("{"):
    raw += "=" * (-len(raw) % 4)
    raw = base64.urlsafe_b64decode(raw).decode("utf-8")

profile = json.loads(raw)

# Validate upstream format
if profile.get("kind") != "throne-route-profile":
    raise ValueError("Invalid upstream profile")

if profile.get("v") != 1 or profile.get("raw"):
    raise ValueError("Unsupported profile format")

rules = profile.get("rules")

if not isinstance(rules, list) or not rules:
    raise ValueError("Upstream rules are missing")

if profile.get("default_outbound") != "direct":
    raise ValueError("Upstream default outbound changed")

if not any(
    isinstance(rule, dict)
    and rule.get("outbound") == "proxy"
    for rule in rules
):
    raise ValueError("Upstream proxy rules are missing")

# Zapret exceptions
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
    }
]

# Keep leading DNS handling rules
position = 0

while position < len(rules):
    if rules[position].get("action") != "hijack-dns":
        break
    position += 1

# Preserve all original rules
profile["rules"] = (
    rules[:position]
    + exceptions
    + rules[position:]
)

profile["name"] = "Proxy Russia Blocked + Zapret"

# Save validated configuration
temporary = OUTPUT.with_suffix(".tmp")

temporary.write_text(
    json.dumps(profile, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8"
)

temporary.replace(OUTPUT)

print("Profile generated successfully.")
print(f"Original rules: {len(rules)}")
print(f"Total rules: {len(profile['rules'])}")
