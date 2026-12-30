#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ipaddress
import re
import sys
import time
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import build_ai_routing as ai
from build_clash_rule_providers import DOMESTIC


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_URL = "https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_cnip_ad.conf"
CUSTOM_RULES = ROOT / "source" / "shadowrocket-custom-rules.list"
OUTPUT = ROOT / "shadowrocket.conf"
BASE_MARKER = "# Base: Johnshall domestic/foreign split + ad blocking.\n"

# Pin the reviewed domain layer. Do not import a whole external configuration.
CN_RULE = (
    "RULE-SET,https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/"
    "f56b64c47a88e256eb7fa1c95bc1d6c0efa478b4/Rules/Shadowrocket/"
    "GeolocationCn/GeolocationCn.list,DIRECT"
)
BEGIN_DOMESTIC = "# Begin shared domestic routes\n"
END_DOMESTIC = "# End shared domestic routes\n"

HEADER = r"""[General]
bypass-system = true
skip-proxy = 192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12, localhost, *.local, captive.apple.com
tun-excluded-routes = 10.0.0.0/8, 127.0.0.0/8, 169.254.0.0/16, 172.16.0.0/12, 192.168.0.0/16, 224.0.0.0/4
dns-server = system
fallback-dns-server = system
ipv6 = false
prefer-ipv6 = false
private-ip-answer = true

[Proxy]
# Keep your airport/server subscription in Shadowrocket separately.
# Do not publish tokenized node definitions here unless this repo is private.

[Proxy Group]
# Region groups over nodes imported from your Shadowrocket subscription.
# Exclude "特殊" / "限速" nodes and nodes with a [rate] multiplier of 5.0 or more from every group.
# No commas inside the regex (e.g. {2,}): Shadowrocket splits group parameters on commas.
"""

FOOTER = """[Host]
localhost = 127.0.0.1

[URL Rewrite]

[Script]

[MITM]
hostname =
"""


def fetch_url(url: str, attempts: int = 4) -> str:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            request = Request(url, headers={"User-Agent": "proxy-config-updater/1.0"})
            with urlopen(request, timeout=60) as response:
                chunks = []
                while True:
                    chunk = response.read(1024 * 64)
                    if not chunk:
                        break
                    chunks.append(chunk)
            text = b"".join(chunks).decode("utf-8")
            if "[Rule]" not in text or "[MITM]" not in text or not re.search(r"^FINAL,", text, re.M):
                raise RuntimeError("upstream content looked incomplete")
            return text
        except (OSError, URLError, UnicodeDecodeError, IncompleteRead, RuntimeError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(attempt * 2)
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


def extract_rule_section(config_text: str) -> str:
    if "[Rule]" not in config_text:
        raise ValueError("upstream config has no [Rule] section")
    rule_text = config_text.split("[Rule]", 1)[1]
    return re.split(r"\n\[(?:Host|URL Rewrite|Script|MITM)\]", rule_text, maxsplit=1)[0]


def normalize_rule_line(line: str) -> str:
    line = line.rstrip()
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return line

    line = re.sub(r"\s+#.*$", "", line).rstrip()
    mappings = {
        "Proxy": "PROXY",
        "proxy": "PROXY",
        "AUTO": "PROXY",
        "Reject": "REJECT",
        "reject": "REJECT",
        "Direct": "DIRECT",
        "direct": "DIRECT",
    }
    fields = line.split(",")
    policy_index = 1 if fields[0] == "FINAL" else 2
    if len(fields) > policy_index:
        policy = fields[policy_index]
        fields[policy_index] = mappings.get(policy, policy)
    return ",".join(fields)


def normalize_rule_section(rule_text: str) -> str:
    lines = [normalize_rule_line(line) for line in rule_text.strip().splitlines()]
    return "\n".join(lines).strip()


def ai_groups() -> str:
    regions, _ = ai.regional_filters()
    groups = [
        f"{name} = url-test,policy-regex-filter={regions[name]},url={ai.CHECK},"
        "interval=300,timeout=5,tolerance=50"
        for name in (ai.US, ai.JP, ai.TW)
    ]
    return "\n".join(groups) + (
        "\n\n"
        "# PROXY uses the server selected on Shadowrocket's home screen.\n"
        f"{ai.SELECTOR} = select,PROXY,US,JP,TW,select=0,policy-select-name=PROXY"
    )


def custom_rules_with_ai(custom: str, upstream: str) -> str:
    entries = ai.route_entries()
    entry_set = set(entries)
    custom = custom.replace(
        "# X (Twitter) and its short-link/static domains use the Japan group.",
        "# X (Twitter) and its short-link/static domains use AI Platform.",
    ).replace(
        "# Other AI tools (Grok, Perplexity, Poe, Copilot, Cursor, etc.) prefer Japan.\n"
        "# OpenAI also uses Japan in legacy Clash profiles.",
        "# AI tools use AI Platform.",
    )
    custom_lines = custom.splitlines()
    routed = set()
    for index, line in enumerate(custom_lines):
        line, _, shadowrocket_policy = line.partition(" # shadowrocket=")
        rule, _, policy = line.rpartition(",")
        if policy in {ai.JP, ai.US} and rule in entry_set:
            routed.add(rule)
            shadowrocket_policy = ai.SELECTOR
        if shadowrocket_policy:
            custom_lines[index] = f"{rule},{shadowrocket_policy}"

    added = [entry for entry in entries if entry not in routed]
    suffixes = [entry.split(",", 1)[1] for entry in added]
    # Preserve existing narrower upstream exceptions, including r.openai.com.
    exceptions = []
    for line in upstream.splitlines():
        parts = line.split(",")
        if len(parts) == 3 and parts[0] in {"DOMAIN", "DOMAIN-SUFFIX"}:
            if any(parts[1].endswith("." + suffix) for suffix in suffixes):
                exceptions.append(line)
    new_rules = ["# OpenAI / ChatGPT. Keep existing narrower upstream exceptions first."]
    return "\n".join(custom_lines + [""] + new_rules + exceptions + [
        f"{entry},{ai.SELECTOR}" for entry in added
    ])


def validate_public_rules(rules: str, source_url: str) -> None:
    """Only routing rules and public source URLs can enter the generated config."""
    source = urlsplit(source_url)
    if (
        source.scheme not in {"http", "https"} or not source.hostname
        or source.username is not None or source.password is not None
        or source.query or source.fragment or any(c.isspace() for c in source_url)
    ):
        raise ValueError("Expected a public rule source URL without credentials, query or fragment")
    urls = set(re.findall(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s,]+", rules))
    if urls - {source_url, ai.CHECK} or re.search(
        r"(?i)\b(?:token|password|secret|subscription|auth[-_]?key|api[-_]?key|private[-_]?key)\s*=",
        rules,
    ):
        raise ValueError("Unexpected URL or credential-like field in the Shadowrocket rules")
    rule_pattern = re.compile(
        r"(?:DOMAIN(?:-SUFFIX|-KEYWORD)?|IP-CIDR6?|GEOIP|PROCESS-NAME),"
        rf"[A-Za-z0-9_.*:/-]+,(?:DIRECT|JP|PROXY|REJECT|TAILSCALE|US|{ai.SELECTOR})"
        r"(?:,no-resolve)?"
    )
    active = [line for line in rules.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not active or active[-1] != "FINAL,PROXY":
        raise ValueError("Expected to end the rules with FINAL,PROXY")
    if any(not rule_pattern.fullmatch(line) for line in active[:-1]):
        raise ValueError("Unexpected syntax in a public Shadowrocket rule")


def snapshot_upstream(rendered: str) -> str:
    """Recover the upstream rules for offline builds and reproducibility checks."""
    _, base = rendered.split(f"{BASE_MARKER}# Source: {DEFAULT_SOURCE_URL}\n", 1)
    before, marker, rest = base.partition(BEGIN_DOMESTIC)
    if marker:
        base = before + rest.split(END_DOMESTIC, 1)[1]
    return "[Rule]\n" + base


def add_domestic_rules(rules: str) -> str:
    # Leave the upstream reject list and explicit overseas routes in front of
    # broader domestic suffixes. Only this generator may insert the remote URL.
    local = DOMESTIC.read_text(encoding="utf-8").strip()
    validate_public_rules(local + "\nFINAL,PROXY", DEFAULT_SOURCE_URL)
    seen = set()
    for line in local.splitlines():
        if not line or line.startswith("#"):
            continue
        if line in seen:
            raise ValueError("Duplicate domestic route")
        seen.add(line)
        if re.fullmatch(r"DOMAIN(?:-SUFFIX)?,[a-z0-9]+(?:[.-][a-z0-9]+)+,DIRECT", line):
            continue
        if re.fullmatch(r"IP-CIDR,[0-9.]+/32,DIRECT,no-resolve", line):
            ipaddress.IPv4Network(line.split(",")[1])
            continue
        raise ValueError("Invalid domestic route")
    if not seen:
        raise ValueError("Empty domestic route list")
    section = (
        BEGIN_DOMESTIC + local + "\n\n"
        "# Domestic names before the GeoIP lookup. Specific exceptions stay above.\n"
        "DOMAIN-SUFFIX,cn,DIRECT\n" + CN_RULE + "\n" + END_DOMESTIC
    )
    pos = rules.rfind("\nGEOIP,CN,DIRECT\n")
    if pos == -1:
        pos = rules.rindex("\nFINAL,PROXY")
    return rules[:pos + 1] + section + rules[pos + 1:]


def build(upstream_text: str, source_url: str) -> str:
    upstream_rules = normalize_rule_section(extract_rule_section(upstream_text))
    custom_rules = custom_rules_with_ai(CUSTOM_RULES.read_text(encoding="utf-8").strip(), upstream_rules)
    public_rules = (
        f"{custom_rules}\n\n{BASE_MARKER}# Source: {source_url}\n{upstream_rules}"
    )
    validate_public_rules(public_rules, source_url)
    public_rules = add_domestic_rules(public_rules)
    return (
        HEADER.rstrip()
        + "\n\n" + ai_groups()
        + "\n\n[Rule]\n" + public_rules
        + "\n\n" + FOOTER
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-url", default=DEFAULT_SOURCE_URL)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--source-file", type=Path)
    inputs.add_argument("--offline", action="store_true", help="Reuse the upstream part of shadowrocket.conf")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    if args.offline:
        upstream_text = snapshot_upstream(OUTPUT.read_text(encoding="utf-8"))
        source_label = DEFAULT_SOURCE_URL
    elif args.source_file:
        upstream_text = args.source_file.read_text(encoding="utf-8")
        source_label = args.source_url
    else:
        upstream_text = fetch_url(args.source_url)
        source_label = args.source_url

    rendered = build(upstream_text, source_label)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output} ({len(rendered.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
