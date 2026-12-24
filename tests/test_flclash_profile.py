from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FlClashProfileTests(unittest.TestCase):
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
        self.assertEqual(len(groups), 7)
        self.assertEqual(groups["AI Platform"]["proxies"][0], "US-Auto")
        self.assertEqual(groups["AI Platform"]["default-selected"], "US-Auto")
        self.assertEqual(groups["Proxy"]["default-selected"], "All-Auto")
        for group in groups.values():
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
        for name, path in [("personal-ai-platform", "ai-platform"), ("personal-shadowrocket-us", "shadowrocket-us"), ("personal-shadowrocket-jp", "shadowrocket-jp"), ("personal-shadowrocket-direct", "shadowrocket-direct")]:
            self.assertEqual(providers[name]["url"], f"https://raw.githubusercontent.com/Zijian-Wang/proxy-config/refs/heads/main/clash/rules/{path}.yaml")
            self.assertTrue((ROOT / f"clash/rules/{path}.yaml").is_file())
        rules = self.config["rules"]
        self.assertEqual(len(rules), 29)
        self.assertLess(rules.index("IP-CIDR,192.168.0.0/16,DIRECT,no-resolve"), rules.index("RULE-SET,personal-ai-platform,AI Platform"))
        self.assertLess(rules.index("DOMAIN,r.openai.com,REJECT"), rules.index("RULE-SET,personal-ai-platform,AI Platform"))
        self.assertEqual(rules[-7:], ["RULE-SET,personal-ai-platform,AI Platform", "RULE-SET,personal-shadowrocket-us,US-Auto", "RULE-SET,personal-shadowrocket-jp,JP-Auto", "RULE-SET,personal-shadowrocket-direct,DIRECT", "RULE-SET,cn-domain,DIRECT", "RULE-SET,cn-ip,DIRECT,no-resolve", "MATCH,Proxy"])


if __name__ == "__main__":
    unittest.main()
