"""Update a NAS config on stdin and write the candidate config to stdout."""
import json
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "clash/flclash-custom-profile.template.yaml"


def update(text):
    config = json.loads(TEMPLATE.read_text())
    rules = config["rules"]
    services = rules[rules.index("RULE-SET,apple-tvplus-domain,US-Auto"):rules.index("RULE-SET,cn-domain,DIRECT")]
    original = [
        "rules:", "  - GEOIP,private,DIRECT,no-resolve",
        "  - RULE-SET,personal-us,US-Auto", "  - RULE-SET,personal-jp,JP-Auto",
        "  - RULE-SET,personal-direct,DIRECT", "  - GEOSITE,cn,DIRECT",
        "  - GEOIP,CN,DIRECT,no-resolve", "  - MATCH,PROXY",
    ]
    routes = []
    reject = config["rule-providers"]["personal-shadowrocket-reject"]
    entries = ["  personal-shadowrocket-reject:"]
    entries.extend(f"    {key}: {value}" for key, value in reject.items())
    entries.append("    path: ./ruleset/personal-shadowrocket-reject.yaml")
    for rule in services:
        if rule.startswith("RULE-SET,personal-"):
            routes.append(original[4])
            continue
        kind, name, target, *flags = rule.split(",")
        if kind == "RULE-SET":
            provider = config["rule-providers"][name]
            entries.append(f"  {name}:")
            entries.extend(f"    {key}: {value}" for key, value in provider.items())
            entries.append(f"    path: ./ruleset/{name}.mrs")
        target = {"Proxy": "PROXY", "AI Platform": "JP-Auto"}.get(target, target)
        routes.append("  - " + ",".join([kind, name, target, *flags]))
    if "  - name: OneDrive" in text or any(
        line in text.splitlines() for line in entries if line.endswith(":")
    ):
        raise ValueError("NAS service groups or providers already exist")
    changes = [
        ("rule-providers:", ["rule-providers:", *entries]),
        ("\n".join(original), original[:2] + ["  - RULE-SET,personal-shadowrocket-reject,REJECT"] + original[2:4] + routes + original[5:]),
    ]
    for before, after in changes:
        marker = "\n" + before + "\n"
        if text.count(marker) != 1:
            raise ValueError(f"Unexpected NAS section: {before.splitlines()[0]}")
        text = text.replace(marker, "\n" + "\n".join(after) + "\n")
    return text


if __name__ == "__main__":
    sys.stdout.write(update(sys.stdin.read()))
