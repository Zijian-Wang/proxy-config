from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from test_ai_routing import match_domain, read, shadowrocket, yaml_rules

ROOT = Path(__file__).resolve().parents[1]


class FlClashProfileTests(unittest.TestCase):
    def test_muse_browser_hosts_and_app_rule(self) -> None:
        # Keep the template order. Only personal providers are available offline.
        providers = {
            name: yaml_rules(read("clash/rules/" + provider["url"].split("/")[-1]))
            if name.startswith("personal-") else []
            for name, provider in self.config["rule-providers"].items()
        }
        shadow = shadowrocket.extract_rule_section(read("shadowrocket.conf")).splitlines()
        self.assertIn("PROCESS-NAME,Muse,US", shadow)
        self.assertIn("PROCESS-NAME,Muse", providers["personal-shadowrocket-us"])
        for host in ("muse.ai", "www.muse.ai", "hatch.metaaivm.com", "facebook.com"):
            with self.subTest(host=host):
                self.assertEqual(match_domain(self.config["rules"], providers, host), "US-Auto")
                self.assertEqual(match_domain(shadow, {}, host), "US")
        for host in ("metaaivm.com", "other.metaaivm.com", "sub.hatch.metaaivm.com",
                     "hatch.metaaivm.com.invalid"):
            with self.subTest(host=host):
                self.assertEqual(match_domain(self.config["rules"], providers, host), "Proxy")
                self.assertEqual(match_domain(shadow, {}, host), "PROXY")

    def test_nvidia_driver_delivery(self) -> None:
        providers = {
            name: yaml_rules(read("clash/rules/" + provider["url"].split("/")[-1]))
            if name.startswith("personal-") else []
            for name, provider in self.config["rule-providers"].items()
        }
        for host in ("cn.download.nvidia.com", "international-gfe.download.nvidia.com",
                     "gfwsl.geforce.com", "www.hqdvdrup02.nvidia.com"):
            with self.subTest(host=host):
                self.assertEqual(match_domain(self.config["rules"], providers, host), "DIRECT")
        for host in ("api.nvidia.com", "www.geforce.com", "sub.gfwsl.geforce.com",
                     "download.nvidia.com.invalid"):
            with self.subTest(host=host):
                self.assertEqual(match_domain(self.config["rules"], providers, host), "Proxy")

    def setUp(self) -> None:
        self.config = json.loads((ROOT / "clash/flclash-custom-profile.template.yaml").read_text())

    def test_source_is_node_only_and_placeholder(self) -> None:
        providers = self.config["proxy-providers"]
        self.assertEqual(list(providers), ["Mielink"])
        self.assertEqual(providers["Mielink"]["url"], "https://example.invalid/mielink-subscription?clash=trojan")
        self.assertEqual(providers["Mielink"]["interval"], 86400)
        self.assertNotIn("proxies", self.config)
        self.assertNotIn("tun", self.config)
        self.assertNotIn("external-controller", self.config)

    def test_groups_default_and_filter(self) -> None:
        groups = {g["name"]: g for g in self.config["proxy-groups"]}
        self.assertEqual(list(groups), ["AI Platform", "Proxy", "US-Auto",
                                        "JP-Auto", "TW-Auto", "All-Auto"])
        self.assertEqual(len(self.config["proxy-groups"]), 6)
        self.assertEqual(groups["AI Platform"]["proxies"],
                         ["US-Auto", "JP-Auto", "TW-Auto"])
        self.assertEqual(groups["Proxy"]["proxies"],
                         ["All-Auto", "US-Auto", "JP-Auto", "TW-Auto"])
        self.assertEqual(groups["AI Platform"]["default-selected"], "US-Auto")
        self.assertEqual(groups["Proxy"]["default-selected"], "All-Auto")
        self.assertNotIn("OneDrive", groups)
        self.assertNotIn("JP-TW-US-Auto", json.dumps(self.config))
        for rule in self.config["rules"]:
            fields = rule.split(",")
            target = fields[1] if fields[0] == "MATCH" else fields[2]
            self.assertIn(target, {*groups, "DIRECT", "REJECT"})
        for group in groups.values():
            for choice in group.get("proxies", []):
                self.assertIn(choice, groups)
            if "default-selected" in group:
                self.assertIn(group["default-selected"], group["proxies"])
            self.assertEqual(group["empty-fallback"], "REJECT")
            if group["type"] == "url-test":
                self.assertEqual(group["use"], ["Mielink"])
        for name, good in [("US-Auto", "USA [1.0]"), ("JP-Auto", "日本 [1.0]"), ("TW-Auto", "台灣 [1.0]")]:
            group = groups[name]
            def allowed(node: str) -> bool:
                return bool(re.search(group["filter"], node)) and not bool(re.search(group["exclude-filter"], node))
            self.assertTrue(allowed(good))
            self.assertFalse(allowed(good.replace("1.0", "5.0")))
            self.assertFalse(allowed(good + " 香港"))

    def test_shared_providers_and_order(self) -> None:
        providers = self.config["rule-providers"]
        for name, path in [("personal-shadowrocket-reject", "shadowrocket-reject"), ("personal-ai-platform", "ai-platform"), ("personal-shadowrocket-us", "shadowrocket-us"), ("personal-shadowrocket-jp", "shadowrocket-jp"), ("personal-shadowrocket-direct", "shadowrocket-direct")]:
            self.assertEqual(providers[name]["url"], f"https://raw.githubusercontent.com/Zijian-Wang/proxy-config/refs/heads/main/clash/rules/{path}.yaml")
            self.assertTrue((ROOT / f"clash/rules/{path}.yaml").is_file())
        rules = self.config["rules"]
        self.assertEqual(len(rules), 40)
        self.assertLess(rules.index("RULE-SET,ad-domain,REJECT"), rules.index("RULE-SET,personal-shadowrocket-reject,REJECT"))
        self.assertLess(rules.index("RULE-SET,personal-shadowrocket-reject,REJECT"), rules.index("RULE-SET,personal-shadowrocket-us,US-Auto"))
        self.assertLess(rules.index("RULE-SET,personal-shadowrocket-us,US-Auto"), rules.index("RULE-SET,microsoft-domain,DIRECT"))
        self.assertLess(rules.index("IP-CIDR,192.168.0.0/16,DIRECT,no-resolve"), rules.index("RULE-SET,personal-ai-platform,AI Platform"))
        self.assertLess(rules.index("DOMAIN,r.openai.com,REJECT"), rules.index("RULE-SET,personal-ai-platform,AI Platform"))
        self.assertEqual(rules[-17:], [
            "RULE-SET,personal-ai-platform,AI Platform",
            "RULE-SET,personal-shadowrocket-us,US-Auto",
            "RULE-SET,personal-shadowrocket-jp,JP-Auto",
            "RULE-SET,apple-tvplus-domain,US-Auto",
            "RULE-SET,telegram-ip,Proxy,no-resolve",
            "RULE-SET,personal-shadowrocket-direct,DIRECT",
            "RULE-SET,apple-domain,DIRECT",
            "RULE-SET,category-game-platforms-download-domain,DIRECT",
            "RULE-SET,github-domain,Proxy",
            "RULE-SET,onedrive-domain,DIRECT",
            "DOMAIN-SUFFIX,copilot.microsoft.com,AI Platform",
            "DOMAIN-SUFFIX,copilot.com,AI Platform",
            "RULE-SET,microsoft-domain,DIRECT",
            "RULE-SET,telegram-domain,Proxy",
            "RULE-SET,cn-domain,DIRECT", "RULE-SET,cn-ip,DIRECT,no-resolve", "MATCH,Proxy",
        ])
        for rule in rules[-14:-3]:
            if rule.startswith("RULE-SET,personal-") or not rule.startswith("RULE-SET,"):
                continue
            name = rule.split(",")[1]
            ip = name.endswith("-ip")
            path = ("geoip/" if ip else "geosite/") + name.rsplit("-", 1)[0]
            self.assertEqual(providers[name]["format"], "mrs")
            self.assertEqual(providers[name]["behavior"], "ipcidr" if ip else "domain")
            self.assertEqual(providers[name]["url"], f"https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/{path}.mrs")


if __name__ == "__main__":
    unittest.main()
