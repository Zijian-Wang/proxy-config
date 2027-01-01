from __future__ import annotations

import json
import unittest

from test_ai_routing import match_domain, read, yaml_rules


class DownloadRoutingBoundariesTests(unittest.TestCase):
    def test_shared_download_exceptions_do_not_claim_mixed_purpose_domains(self):
        direct = yaml_rules(read("clash/rules/shadowrocket-direct.yaml"))
        rules = ["RULE-SET,shared-direct,DIRECT", "MATCH,Proxy"]
        providers = {"shared-direct": direct}
        for host in (
            "store.steampowered.com", "steamcommunity.com", "avatars.steamstatic.com",
            "live.steamcontent.com", "client-update.fastly.steamstatic.com",
            "client-update.akamai.steamstatic.com", "client-update.steamstatic.com",
            "accounts.ea.com", "account.ubisoft.com", "signin.rockstargames.com",
            "account.battle.net", "account.microsoft.com", "account.apple.com",
            "github.com", "release-assets.githubusercontent.com", "pypi.org",
            "registry.npmjs.org", "registry-1.docker.io", "huggingface.co",
            "api.nvidia.com",
        ):
            with self.subTest(host=host):
                self.assertEqual(match_domain(rules, providers, host), "Proxy")

    def test_maintained_download_provider_does_not_supersede_personal_policy(self):
        config = json.loads(read("clash/flclash-custom-profile.template.yaml"))
        rules = config["rules"]
        game = "RULE-SET,category-game-platforms-download-domain,DIRECT"
        provider = config["rule-providers"]["category-game-platforms-download-domain"]
        self.assertEqual(provider["behavior"], "domain")
        self.assertEqual(provider["format"], "mrs")
        self.assertEqual(
            provider["url"],
            "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/"
            "category-game-platforms-download.mrs",
        )
        for guard in (
            "RULE-SET,personal-shadowrocket-reject,REJECT",
            "RULE-SET,personal-ai-platform,AI Platform",
            "RULE-SET,personal-shadowrocket-us,US-Auto",
            "RULE-SET,personal-shadowrocket-jp,JP-Auto",
            "RULE-SET,personal-shadowrocket-direct,DIRECT",
        ):
            with self.subTest(guard=guard):
                self.assertLess(rules.index(guard), rules.index(game))
        self.assertIn("RULE-SET,github-domain,Proxy", rules)
        self.assertEqual(rules[-1], "MATCH,Proxy")
        self.assertEqual(len(config["proxy-groups"]), 6)


if __name__ == "__main__":
    unittest.main()
