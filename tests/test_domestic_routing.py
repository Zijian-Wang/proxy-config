from __future__ import annotations

import ipaddress
import json
import re
import unittest
from unittest.mock import patch

from test_ai_routing import ai, legacy, match_domain, read, shadowrocket as sr, yaml_rules


class DomesticRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = read("shadowrocket.conf")
        cls.shadow = [r for r in sr.extract_rule_section(cls.config).splitlines()
                      if r and not r.startswith("#")]
        cls.direct = yaml_rules(read("clash/rules/shadowrocket-direct.yaml"))
        cls.fl = json.loads(read("clash/flclash-custom-profile.template.yaml"))

    def test_canonical_rules_match_each_shared_entry(self):
        shadow_rules = set(self.shadow)
        for line in legacy.DOMESTIC.read_text().splitlines():
            if not line or line.startswith("#"):
                continue
            with self.subTest(line=line):
                self.assertIn(line, shadow_rules)
                self.assertIn(line.replace(",DIRECT", ""), self.direct)

    def test_shadowrocket_precedence_and_boundaries(self):
        self.assertEqual(self.shadow[-3:], [sr.CN_RULE, "GEOIP,CN,DIRECT", "FINAL,PROXY"])
        self.assertEqual(self.shadow.count(sr.CN_RULE), 1)
        self.assertRegex(sr.CN_RULE, r"^RULE-SET,https://raw\.githubusercontent\.com/"
                         r"SynlenceLab/SynlenceRule/[0-9a-f]{40}/Rules/Shadowrocket/"
                         r"GeolocationCn/GeolocationCn\.list,DIRECT$")
        for host, target in {
            "mp.weixin.qq.com": "DIRECT", "res.wx.qq.com": "DIRECT",
            "wx.tenpay.com": "DIRECT", "open.feishu.cn": "DIRECT",
            "api.bilibili.com": "DIRECT", "edith.xiaohongshu.com": "DIRECT",
            "api.douyin.com": "DIRECT", "trade.taobao.com": "DIRECT",
            "www.eastmoney.com": "DIRECT", "custom-domestic-test.cn": "DIRECT",
            "www.linkedin.cn": "REJECT", "media.licdn.cn": "PROXY",
            "mp.weixin.qq.com.invalid": "PROXY", "unlisted.invalid": "PROXY",
        }.items():
            with self.subTest(host=host):
                self.assertEqual(match_domain(self.shadow, {}, host), target)
        # Ad and foreign exceptions underneath an otherwise local suffix.
        fixture = ("[Rule]\nDOMAIN,ads.weixin.qq.com,Reject\n"
                   "DOMAIN-SUFFIX,abroad.cn,Proxy\nGEOIP,CN,Direct\nFINAL,Proxy\n")
        rules = sr.extract_rule_section(sr.build(fixture, sr.DEFAULT_SOURCE_URL)).splitlines()
        self.assertEqual(match_domain(rules, {}, "ads.weixin.qq.com"), "REJECT")
        self.assertEqual(match_domain(rules, {}, "service.abroad.cn"), "PROXY")

    def test_nvidia_driver_scope(self):
        fallback_hosts = ("nvidia.com", "www.nvidia.com", "api.nvidia.com",
                          "geforce.com", "www.geforce.com", "sub.gfwsl.geforce.com",
                          "sub.www.hqdvdrup02.nvidia.com", "download.nvidia.com.invalid")
        direct_hosts = ("download.nvidia.com", "cn.download.nvidia.com",
                        "international-gfe.download.nvidia.com", "gfwsl.geforce.com",
                        "www.hqdvdrup02.nvidia.com")
        for host in direct_hosts:
            with self.subTest(host=host):
                self.assertEqual(match_domain(self.shadow, {}, host), "DIRECT")
        for host in fallback_hosts:
            with self.subTest(host=host):
                # Upstream/base lists may already classify some hosts, but the
                # newly added DIRECT provider must not claim unrelated services.
                self.assertEqual(match_domain(
                    ["RULE-SET,driver-direct,DIRECT", "MATCH,Proxy"],
                    {"driver-direct": self.direct}, host), "Proxy")

    def test_wechat_addresses_are_host_routes_only(self):
        networks = []
        for row in legacy.DOMESTIC.read_text().splitlines():
            if row.startswith("IP-"):
                kind, address, policy, flag = row.split(",")
                self.assertEqual((kind, policy, flag), ("IP-CIDR", "DIRECT", "no-resolve"))
                network = ipaddress.IPv4Network(address)
                self.assertEqual(network.prefixlen, 32)
                networks.append(network)
        self.assertEqual(len(set(networks)), 9)
        self.assertIn(ipaddress.ip_network("101.32.104.4/32"), networks)
        self.assertFalse(any(ipaddress.ip_address("101.32.104.5") in n for n in networks))
        self.assertTrue(all(r.endswith(",no-resolve") for r in self.direct if r.startswith("IP-CIDR")))
        self.assertFalse(any("PROCESS-NAME,WeChat" in r for r in self.shadow))

    def test_invalid_or_unsafe_domestic_input_is_rejected(self):
        for row in ["# password=SYNTHETIC", "# https://example.invalid/private",
                    "DOMAIN-SUFFIX,com,DIRECT", "DOMAIN-SUFFIX,example.org,PROXY",
                    "IP-CIDR,101.32.104.0/24,DIRECT,no-resolve",
                    "IP-CIDR,300.1.1.1/32,DIRECT,no-resolve",
                    "IP-CIDR,101.32.104.4/32,DIRECT", "FINAL,DIRECT", ""]:
            with self.subTest(row=row), patch.object(sr, "DOMESTIC") as source:
                source.read_text.return_value = row + "\nDOMAIN,good.example,DIRECT" if row else ""
                with self.assertRaises(ValueError):
                    sr.add_domestic_rules("GEOIP,CN,DIRECT\nFINAL,PROXY")

    def test_mihomo_ip_fallback_has_no_blanket_process_bypass(self):
        self.assertEqual(self.fl["find-process-mode"], "strict")
        logical = [r for r in self.direct if r.startswith("AND,")]
        self.assertEqual(len(logical), 1)
        self.assertTrue(logical[0].startswith("AND,((DOMAIN-REGEX,^$),(OR,("))
        for exe in ["WeChat", "Weixin", "WXWork", "QQ", "Feishu", "DingTalk", "wemeetapp"]:
            self.assertIn(f"(PROCESS-NAME,{exe})", logical[0])
            self.assertIn(f"(PROCESS-NAME,{exe}.exe)", logical[0])
            self.assertNotIn(f"PROCESS-NAME,{exe}", self.direct)
        self.assertNotIn("Helper", logical[0])
        for name in ["clash-remote-merge.yaml", "clash-ai-merge.yaml"]:
            self.assertEqual(yaml_rules(read(name))[-5:], [
                "RULE-SET,personal-telegram-ip,All-Auto,no-resolve",
                "RULE-SET,personal-shadowrocket-direct,DIRECT",
                "RULE-SET,personal-cn-domain,DIRECT",
                "RULE-SET,personal-cn-ip,DIRECT,no-resolve", "MATCH,All-Auto",
            ])

    def test_auto_groups_keep_valid_numbered_nodes(self):
        regions, _ = ai.regional_filters()
        for tag, regex in regions.items():
            self.assertIn(f"{tag} = url-test,policy-regex-filter={regex},url={ai.CHECK},"
                          "interval=300,timeout=5,tolerance=50", self.config)
            self.assertNotIn(",", regex)
        for group in self.fl["proxy-groups"]:
            if group["type"] != "url-test":
                continue
            self.assertFalse(group["lazy"])
            self.assertEqual(group["interval"], 300)
            self.assertEqual(group["tolerance"], 50)
            tag = group["name"].split("-")[0]
            if tag in regions:
                self.assertRegex(tag + "01", group["filter"])
                self.assertRegex(tag + " [x10]", group["exclude-filter"])
                if tag == "US":
                    self.assertIsNone(re.search(group["filter"], "AUS Sydney PLUS"))
