# Proxy Config

- [`clash/verge-subscription-overlay.js`](clash/verge-subscription-overlay.js)
  is the recommended Clash Verge Rev enhancement on Windows. It adds personal
  exceptions to the subscription's own rules.
- `shadowrocket.conf`: generated Shadowrocket config.

Shadowrocket uses your custom rules first, then a domestic/foreign split with
ad blocking from Johnshall's `sr_cnip_ad.conf`.

## Domestic routing and connections without a hostname

Both generators read [the shared domestic list](source/domestic-direct.list).
It covers chat, meeting apps, document sharing, media, payments, travel, market
data, banks, telecom, design tools and developer services. The nine WeChat
IPv4 hosts are the overlap of [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/Wechat.list)
and [RuleGo](https://github.com/ConnersHua/RuleGo/blob/master/Surge/Ruleset/Extra/WeChat.list)
in December 2026. They are community observations. Each `/32` applies to any
app connecting to that address. Recheck ownership before expanding the list.
`no-resolve` keeps these IP checks from requesting DNS just to match a rule.

- **Shadowrocket** keeps personal exceptions and the explicit proxy and ad
  rules from [Johnshall](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever).
  Its allowlist variants send unlisted destinations through the proxy. The
  banlist variants default to direct. This profile keeps the `sr_cnip_ad`
  split and inserts the shared list, `.cn`, and a pinned
  [GeolocationCn list](https://github.com/SynlenceLab/SynlenceRule/blob/f56b64c47a88e256eb7fa1c95bc1d6c0efa478b4/Rules/Shadowrocket/GeolocationCn/GeolocationCn.list)
  before `GEOIP,CN,DIRECT` and `FINAL,PROXY`. The external list contains
  8,177 domain entries and three URL expressions. The client downloads it
  separately. Check its resource status after updating the config. To update
  the pin, review the new list and update its checksum in the workflow.
  The local list and GeoIP remain in the config. Earlier upstream IP rules may
  still request DNS. System DNS, LAN routes and the home-screen selection stay
  unchanged. The three automatic region groups use a 300-second test interval.
- **FlClash** checks advertising and personal exceptions before the general
  domestic lists. A special rule in the DIRECT provider requires an empty
  hostname and an exact chat or meeting process name. The process check needs
  a desktop core with process lookup enabled. A known hostname, including one
  learned by sniffing, still follows the domain rules. Telegram IPs take priority.
  The profile and the full Verge Merge variants check MetaCubeX China domains
  and China IPs before the existing proxy fallback. Subscription overlays
  keep their original provider and fallback logic.
- **Unknown numeric IPs** on iOS or a router cannot reliably be attributed
  to an application. The address rules and GeoIP still apply. A missing
  hostname alone never grants direct access to all apps.

### NVIDIA driver delivery

The personal DIRECT provider routes `download.nvidia.com` (including the
China and international driver CDNs), and the exact observed metadata/update
hosts `gfwsl.geforce.com` and `www.hqdvdrup02.nvidia.com` directly. Other NVIDIA
domains, telemetry, and game traffic retain existing policies. This avoids a
generic foreign classification sending driver delivery via overseas nodes;
it does not prove that proxy routing caused either the application download
error or game crash. Package HEAD requests had already returned HTTP 200 via
the proxy.

For a Windows FlClash client, refresh the personal DIRECT resource in the
custom **Proxy Config** profile, select that profile in Rule mode (not the
Mielink node-source profile), and check new requests for the three matchers
show DIRECT. Test the signed driver download separately from the app update.
If direct routing fails, revert the profile or rule set; do not disable
security software or change other routes. No driver installation is implied.

### Verifying a change

Refresh the Shadowrocket **configuration** and select Config routing. In
FlClash refresh the personal DIRECT resource, then reimport the private
profile for the updated rule order, process mode and health checks. Leave
Mielink as the only node source. Check **new** connections after reopening
WeChat. Compare message delivery, image loading and a voice call on the same
Wi-Fi and cellular connections. Check the matched rule, destination, process
and outbound. Keep tokens, full subscription URLs and account data private.
A DIRECT match with continuing delays needs a separate DNS/network check.

Run `python3 scripts/benchmark_suffix_rules.py` for a reproducible Python
domain-suffix model using the inline domain suffixes. In one run with 1,000
hits and 1,000 misses, increasing the index from 1,000 to 61,762 suffixes
changed median lookup time from 375 to 470 ns, build time from 0.48 to
49.34 ms and traced allocations from 0.30 to 18.77 MiB. This measures a
reversed-label trie only. It excludes network, DNS, regular expressions,
GeoIP, external downloads and client-specific optimizations. Shadowrocket
[development notes](https://t.me/s/ShadowrocketNews?before=1224) mention a
domain rule trie. Actual import time, memory pressure, latency and battery
use require measurements on a device.

PR checks rebuild the config offline, verify the pinned remote source, parse
the FlClash template with fixture providers, and exercise real Mihomo
routing on loopback with synthetic processes. To repeat the core check on
Linux, run `python3 scripts/check_mihomo.py /path/to/mihomo`.

## Routing Notes

- Apple TV-specific hosts use US nodes. Shared iTunes hosts, including
  play, fpinit and upp, use DIRECT alongside Music, Podcasts, artwork and push.
- FlClash and the NAS candidate use MetaCubeX MRS lists from the same paths
  as Mielink. Apple TV precedes Apple. Game downloads use DIRECT. GitHub
  uses the existing proxy, OneDrive uses fixed DIRECT routing without an extra selector,
  and Copilot keeps its AI route before Microsoft goes DIRECT. Telegram
  domains and literal IPs use the existing proxy before China rules.
- LinkedIn international hosts and assets use US-Auto (Shadowrocket retains
  PROXY), ahead of broad Microsoft/China rules. linkedin.cn is rejected;
  the prior ad and analytics exceptions are also rejected. licdn.cn is
  proxied rather than blocked so the international site can load assets.
  New REJECT provider and OneDrive group removal require reimporting the
  client profile; existing NAS remains untouched until separately validated.
- Refresh the personal providers after publishing and reimport the FlClash
  template with the private source configured. Refreshing nodes alone leaves
  the routing rules unchanged. Old personal US rules still proxy Music.
- For the NAS, run `python3 scripts/nas_service_rules.py < config.yaml > candidate.yaml`
  on a private local copy outside the repo. The candidate contains credentials.
  It maps Proxy to PROXY and Copilot to JP-Auto. Back up and validate before
  switching. A restart interrupts LAN DNS and requires confirmation.
- In Clash Verge, broker/account domains (except Fidelity) use `US-Auto`.
  The Clash App script routes those domains to `Personal-US`.
- In Shadowrocket, broker/account domains (except Fidelity) use its separate `US` `url-test`
  group. Shadowrocket node definitions are never copied into Clash.
- Broker coverage includes Interactive Brokers, thinkorswim/Schwab, Robinhood,
  E*TRADE, Webull, tastytrade, TradeStation, and Alpaca. Rules use
  domain suffixes for broker-owned web, login, and API subdomains.
  Fidelity (`fidelity.com`) uses `DIRECT` in both clients.
- Microsoft Teams meeting signaling, media, and view-only streams use `DIRECT`
  in both clients. The rules cover the Teams Worldwide endpoint sets 11 and 12
  and Microsoft's commercial-cloud streaming domains. See [Teams endpoints](https://learn.microsoft.com/en-us/microsoft-365/enterprise/urls-and-ip-address-ranges?view=o365-worldwide#microsoft-teams)
  and [Teams proxy guidance](https://learn.microsoft.com/en-us/microsoftteams/proxy-servers-for-skype-for-business-online#recommendation-for-teams-events-optimized-for-large-audiences-and-teams-view-only-meetings).
- In Shadowrocket, Google sign-in, APIs, static resources, YouTube, Gemini,
  AI Studio, Vertex AI, and NotebookLM use `AI Platform`, along with ChatGPT,
  Claude, other listed AI tools, and X/Grok.
- Clash AI profiles send the same Google sign-in, API, static, YouTube and
  AI domains through the same selector as ChatGPT, Claude and X/Grok, so a
  selector change moves the whole Google flow together. The generator reuses
  the explicit AI Platform annotations in the shared rule source. Legacy
  profiles and the NAS continue to use their fixed US rules.
  The Windows overlay uses the subscription’s existing AI selector
  and puts `US-Auto` first without changing other groups or the fallback.
  An existing saved choice can be changed under Proxies. Bare legacy
  compatibility profiles keep their original AI/X partition.
- Meta products (Muse/Meta AI, Facebook, Instagram, WhatsApp, Messenger,
  Threads, Quest) use the shared `US` policy. The macOS Muse app also gets a
  `PROCESS-NAME,Muse` fallback, so endpoints outside the listed domains still
  take the US route when no earlier rule wins. Browsers also match the exact
  observed host `hatch.metaaivm.com` alongside the `muse.ai` suffix. Other
  `metaaivm.com` hosts keep their prior routing. This aligns the region,
  without pinning an IP or proving why a ZIP transfer stalled. See the
  [Muse comparison plan](#muse-comparison-plan).
- DeepSeek (official site/web app, platform, API, API docs, CDN, downloads,
  status) and the DeepSeek Harness desktop app (API, login, update feed, and
  telemetry on `deepseeksvc.com`) use `DIRECT` in both clients.
- Legacy personal regional policies use the named automatic (`url-test`) groups.
  The Windows overlay uses the subscription's own group types and choices.
- Logitech Options+ domains use `DIRECT`; Clash also has process-name fallbacks
  for the Options+ app, agent, updater, and Electron helpers.
- Hugging Face China mirror (`hf-mirror.com`) uses `DIRECT`.

## FlClash standalone Custom Profile (Windows / macOS)

FlClash **v0.9.7** supports a native Custom Profile that takes nodes from a
separate URL subscription without using that subscription's rule list or proxy
groups. The recommended setup is two profiles: **Proxy Config** (active,
custom) and **Mielink** (node source). This leaves the original Shadowrocket,
NAS and Verge configurations unchanged.

1. Copy [`clash/flclash-custom-profile.template.yaml`](clash/flclash-custom-profile.template.yaml)
   to a private local temporary file. It uses JSON syntax, which is valid YAML.
   Replace the `example.invalid` URL in `proxy-providers.Mielink.url` with your
   existing **standard Clash-Trojan** subscription (`?clash=trojan` in Mielink's
   current URL format). Do not use a proprietary `?node=flclash` feed. Do not
   commit, share or log that URL or your generated private file.
2. In FlClash **Profiles → Add → Custom → Import → File**, choose the private
   file. Name the custom profile **Proxy Config** and keep the imported URL
   source named **Mielink**. Native import creates both the node source and the
   17 independent rule resources. Delete the temporary private file after
   import. Select Proxy Config; do not select the Mielink profile to route traffic.
3. Check Mielink's automatic refresh interval (24 hours) and refresh it once.
   Verify Proxy Config shows six groups and 40 routing rules. Its rules
   do not change when the source nodes refresh. The five personal rule-provider
   URLs reference this repository's generated rule sets; update those resources
   through FlClash's normal resource sync. Check update settings after import.
   Shared custom domains still come from `source/*.list`, not from this template.
4. Verify the selected **AI Platform → US-Auto**, group filters and `REJECT`
   fallback. AI Platform offers US-Auto, JP-Auto and TW-Auto only.
   The normal route falls back to the `Proxy` selector. LAN/Tailscale
   domain and IP rules are first, followed by explicit reject/direct exceptions,
   the personal AI/US/JP/DIRECT rule sets, China rule sets, and `MATCH,Proxy`.
   DNS, TUN, system proxy and listeners remain controlled by the app; the
   template does not switch them on or expose a controller.
5. Before replacing any running client, test on loopback with FlClash's system
   proxy/TUN/LAN-sharing switches off. Check actual recent-request outbound
   selection and TLS-valid anonymous endpoints for Gemini/OpenAI/Schwab (US),
   DeepSeek/ToDesk/Eagle/Fidelity (DIRECT), China (DIRECT), and `r.openai.com`
   (REJECT). Test a disposable excluded-node group: it must choose REJECT and
   never DIRECT. Restore the custom profile after that test. Check live LAN and
   remote access before enabling any system-wide routing; never run two TUNs.

**Migrating an existing seven-group standalone profile:** The combined
`JP-TW-US-Auto` group and its AI Platform selector choice have been removed.
Refreshing rule providers cannot change group structure. Before replacing
the active profile, keep a private recoverable export/backup of the old
custom profile and existing Mielink node source; note the current selector
choices. Reimport the updated template using the existing private Mielink
URL, then verify six groups, 40 rules, AI Platform → US-Auto (or the same
previously chosen individual region), and Proxy's existing selection.
If the combined choice was previously selected, select US-Auto explicitly.
Verify actual routes before switching the running client and retain the old
profile for rollback. Keep subscription files private; preserve all app-level
network settings. Compatibility Verge/Clash App profiles are unchanged.

Earlier validation of the 29-rule template on FlClash 0.9.7: Windows imported 67 nodes, seven groups, 29 rules,
with tested US and DIRECT routes; macOS imported the same counts, refreshed
Mielink, and a disposable zero-matching-node URL-test fixture selected REJECT.
With Shadowrocket active and FlClash isolated on loopback, macOS direct LAN
requests remained reachable through the existing OS route, but FlClash's
explicit HTTP proxy returned 502 even while correctly selecting the DIRECT IP
rule. The private-route bypass setting was enabled; standalone FlClash TUN
LAN/Tailscale parity was **not** verified. Keep the current working VPN rather
than assume the isolated test proves a safe full-system replacement.

To roll back, stop FlClash's proxy/TUN and re-enable the previous client. Do
not remove an active client or its credentials before testing and keeping a
recoverable backup.

## Clash Verge Rev on Windows

Use the original subscription and install the
[`verge-subscription-overlay.js`](clash/verge-subscription-overlay.js) script.
It keeps the subscription's groups, rule providers, and fallback such as
`MATCH`. It inserts the personal rules after recognized LAN and ad-blocking
rules. Only unprotected rules with an identical matcher and options are
replaced. All other subscription rules keep their relative order.

1. Test on a local copy of the subscription first. Keep a verified US-only
   `US-Auto` group if the subscription lacks it, for example from the repository
   Groups enhancement. Back up any current
   enhancements and remove the old personal snippets from **Global Extend
   Config** and the profile's **Extend Config** (Merge). In **Edit Proxy
   Groups**, remove the old personal `prepend` / `append` entries. Also clear
   the old personal Rules enhancement, if installed. Do this for either legacy
   Merge/Groups pair and keep each profile's original subscription.
2. Open **Profiles → Global Extend Script** (订阅 → 全局扩展脚本), paste the
   contents of the generated JavaScript file, and save. This applies to every
   profile on that Windows client. To limit the change to one test profile,
   paste the script into that profile's **Extend Script** instead. Use one
   script slot and remove any previous personal override from the other slot.
3. Reactivate the profile and open **View Runtime Config**. Check the
   subscription groups, `cn_domain`, `cn_ip`, and the original `MATCH`.
   In the global Script card's **Script Console**, check for warnings about
   missing groups or broad rules ahead of LAN/ad rules.
4. On Windows with TUN on, verify new connections for
   `filecdn.minimax.chat` → `DIRECT`, Gemini and ChatGPT → `🤖 AI平台`,
   a non-Fidelity broker → `US-Auto`, and Fidelity → `DIRECT`.
   Confirm the AI group's effective selection is **US-Auto** in **Proxies**
   and check a new connection.
   Confirm the approved US exit and existing LAN/ad routing before switching
   your regular profile.

If `🤖 AI平台` is missing, AI entries use the subscription's own routing except
where an explicit parent rule applies, such as the fixed US Google route.
If `US-Auto` is missing, the script inserts `REJECT` for the fixed broker
domains and skips other personal US rules. Without `JP-Auto`, the personal JP
rules use subscription routing. These checks use exact group names and do
not create groups. The script warns when it detects a broad rule before a
recognized LAN/ad rule. Earlier rules can still win in that layout. Review
the first match, including the broker routes, before relying on the overlay.

To roll back, restore the backed-up script or use the default script that
returns `config`, then reactivate the profile. Restore the old Merge/Groups
only if returning to that compatibility setup.

### Compatibility Merge and Groups

For the legacy full-routing setup, install these two enhancements together:

1. **Merge** (`clash-remote-merge.yaml`) replaces the subscription's entire
   `rules` list while keeping its nodes and groups. It checks personal and Telegram IP
   exceptions, then domestic domains and IPs before `MATCH,All-Auto`.
2. **Groups** (`clash-remote-groups.yaml`) adds `US-Auto`, `JP-Auto`, and
   `All-Auto` as `url-test` groups. `All-Auto` measures the subscription's
   nodes across all regions and is also used to download the rule sets.
   The region groups filter node names and exclude 特殊/限速 and ≥5x nodes.

Leave the subscription's **Rules** and **Script** enhancements empty for this
setup and remove the Windows overlay from the global Script slot if installed.
The optional `clash-remote-override.yaml` is for keeping
the subscription's routing as a fallback. To use it, keep only the
`rule-providers` section of the Merge, install the Groups file, and put the
optional file in **Rules**.

### Policy mapping

Shadowrocket and Clash keep separate nodes and policy groups. The shared custom
rules map only the routing intent:

| Shadowrocket policy | Clash Verge policy |
| --- | --- |
| `US` | `US-Auto` |
| `JP` | `JP-Auto` |
| `DIRECT` | `DIRECT` |

### Auto-updating rules

Mihomo refreshes the configured remote rule sets under `clash/rules/` every day.
Edit `source/domestic-direct.list` for domestic services,
`source/shadowrocket-custom-rules.list` for other shared rules or
`source/clash-extra-rules.list` for Clash-only rules. The GitHub workflow
runs `scripts/build_clash_rule_providers.py` and `scripts/build_ai_routing.py`.
To update the Windows overlay, paste the regenerated script and reactivate the
profile. For compatibility Merge or Groups changes, refresh those enhancements.

The provider generator skips `TAILSCALE`, Shadowrocket's built-in module.

## Clash App on Mac, iPhone, and iPad

Keep the existing node subscription and its original rule scheme. Under the
profile's **Override Script**, import and select:

```text
https://raw.githubusercontent.com/Zijian-Wang/proxy-config/refs/heads/main/clash/personal-override.js
```

The same script can be used as a Clash Verge Script enhancement. It preserves
subscription nodes and base routing, adds `Personal-US`, `Personal-JP`, and
`Personal-TW` region groups, and prepends the shared REJECT/US/JP/DIRECT rule providers.
There are currently no personal Taiwan domain rules. Existing connections are
not forcibly interrupted on auto selection. Region membership depends on
subscription node names.

Update the script in the App to receive script changes; rule providers refresh
daily. Back up **All data** to iCloud after selecting the script so the phone
can restore both the profile and its referenced script. Process rules apply on
macOS; iOS uses the corresponding domain/IP rules. Shadowrocket's authenticated
Tailscale module is not transferred by this script.

## Shadowrocket

General proxy rules and `FINAL,PROXY` use the node selected on Shadowrocket's
home screen. Set Global Routing to Config to apply the routing rules.

After this repo is pushed to GitHub, the workflow generates:

```text
assets/shadowrocket-qr.png
```

Scan that QR code in Shadowrocket to add the config directly.

![Shadowrocket QR](assets/shadowrocket-qr.png)

If you want to generate the QR manually:

```bash
python3 scripts/update_qr.py --url "https://raw.githubusercontent.com/OWNER/REPO/refs/heads/main/shadowrocket.conf"
```

To rebuild manually:

```bash
python3 scripts/build_shadowrocket.py
```

To edit your personal Shadowrocket overrides, change:

```text
source/shadowrocket-custom-rules.list
```

The GitHub Action runs weekly and when routing sources or generators change
on `main`. It regenerates the same `shadowrocket.conf`, including `AI Platform`,
and commits changes to that file, its QR code, and the legacy Clash providers.
The config URL and QR destination do not change.

## AI Platform

| Client | Files | Existing fallback |
| --- | --- | --- |
| Clash Verge Rev on Windows | Subscription overlay with `🤖 AI平台` | Original subscription fallback |
| Clash Verge Rev compatibility setup | Opt-in: `clash-ai-merge.yaml` and `clash-ai-groups.yaml` | `MATCH,All-Auto` |
| Clash App | Opt-in: `clash/personal-ai-override.js` with the subscription's original rule scheme | Subscription rules and fallback |
| Shadowrocket | [`shadowrocket.conf`](shadowrocket.conf), existing URL and QR | `FINAL,PROXY` |

`AI Platform` defaults to the US in the Clash compatibility profiles and to
`PROXY` in Shadowrocket. The Windows overlay uses the subscription's existing
selector and its current selection.

| Client | Japan | Three-region auto or selected node | Taiwan | United States |
| --- | --- | --- | --- | --- |
| Clash Verge Rev compatibility setup | `JP-Auto` | `JP-TW-US-Auto` | `TW-Auto` | `US-Auto` |
| Clash App | `Personal-JP` | `Personal-JP-TW-US-Auto` | `Personal-TW` | `Personal-US` |
| Shadowrocket | `JP` | `PROXY` (home screen selection) | `TW` | `US` |

The new Clash auto groups use node names to match Japan, Taiwan, and US,
excluding recognized mixed-region names, special and rate-limited nodes, and
high-multiplier nodes. Verge's all-region `All-Auto` is unchanged.

Clash checks the AI provider for Gemini, OpenAI/ChatGPT, Grok/xAI, and X
before the shared US and JP rules.
In both Clash profiles, the shared region groups specify `REJECT` for zero
eligible nodes.

- **Clash App** — Select the AI override script if you use the legacy script.
  If you already use the AI script, update it and reapply the profile to load
  the new provider order. The provider itself refreshes daily.
  [AI override script](https://raw.githubusercontent.com/Zijian-Wang/proxy-config/refs/heads/main/clash/personal-ai-override.js)
- **Clash Verge Rev compatibility setup** — Use the AI Merge and Groups together
  for the legacy full-routing profile.
- **Shadowrocket** — Refresh the existing remote config. See the rollout notes
  below.

### Mihomo requirement and rollout check

For Mihomo, use **v1.19.27 or later**. That release added customizable
`empty-fallback`. Earlier Mihomo versions used `COMPATIBLE` for an empty group,
which dials directly like `DIRECT`.
[Mihomo v1.19.27 release notes](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.27)
[Legacy direct adapter](https://github.com/MetaCubeX/mihomo/blob/v1.19.26/adapter/outbound/direct.go#L89-L99)

Before adopting these files, verify fallback behavior with the actual core
build selected on **each device**, including embedded forks. Use an isolated
synthetic fixture with zero matching nodes after filtering. Confirm that
each of the shared groups in the table above resolves to `REJECT` when
empty in Clash. Select the US option in `AI Platform` and check Gemini and an
OpenAI endpoint. Check a non-Fidelity broker through `US-Auto` (Verge) or
`Personal-US` (Clash App) with zero eligible US nodes. The core must reject
these routes without dialing directly or selecting another region.
Keep the current profile on any device where this behavior cannot be verified.

A successful configuration parse checks acceptance only. It does not verify
the selected outbound or a rejected connection. A group with eligible members
that all fail their health checks is a separate case from a zero-match group.

The reference Mac Verge installation selects its bundled Mihomo v1.19.33.
Earlier offline parser checks with that version passed. The updated tests
check the generated policy and rule selection with synthetic fixtures. The
per-device rejection check is still required.

### Shadowrocket rollout and rollback

The existing [`shadowrocket.conf`](shadowrocket.conf) URL and QR code now carry
`AI Platform`. A client that automatically refreshes this config may pick up
the routing change without a new import. No node subscription change is needed.

The config contains public routing rules and groups, not servers, login
details, subscription links, or authenticated modules. The narrower
`r.openai.com` rejection and broker routes (including Fidelity `DIRECT`) still
apply. After refreshing, check the saved `AI Platform` selection. Choose
`PROXY` to route Google and AI traffic through the home screen node.

**Not validated on iOS.** Shadowrocket now uses the normal groups without an
explicit `REJECT` member. Its behavior when no node name matches is not verified;
do not assume it fails closed. To roll back the published change, revert the
rollout commit and refresh the same URL.

Build and test the Clash files locally with Python 3.10 or later and Node.js
18 or later.

```sh
python3 scripts/build_shadowrocket.py --offline
python3 scripts/build_clash_rule_providers.py
python3 scripts/build_ai_routing.py
python3 -m unittest discover -s tests -v
node --test tests/verge-subscription-overlay.test.cjs
```

The legacy opt-in Clash files reference the AI provider on `main`. The
Windows overlay bundles its personal rules in the script.

## Muse comparison plan

FlClash checks guards (including ad and LAN rules) and AI Platform before
the shared US provider, which precedes the Proxy fallback. A matching Muse
process can already take the US route there even without a hostname. A
browser needs a visible matching host. Shadowrocket uses US, the Clash
merge profiles and Windows overlay use US-Auto, and personal JS overrides
use Personal-US. The overlay preserves native guards. Consumers of the
shared provider, including NAS configurations, can pick up the change on
refresh after merge. Embedded rules require a refreshed profile or script.

Keep the existing US group for now. Changing Proxy or AI Platform would
couple Muse to unrelated choices and could change its current region.
Automatic tests may move new connections between nodes mid-session.
If independent region selection or pinning is needed, trial a local selector
for the Muse process and both host rules together, after guards and before
the shared US rule. Offer regional groups and individual nodes. A fixed
node still may use multiple public IPs.

Only after explicit approval, use isolated copies with local rule snapshots
and save the original profile and selections first. Keep the client, network,
node pool and authorized test object constant.

1. Alternate baseline and candidate in fresh sessions, twice each per client.
   Within each session start at the page and initiate a fresh transfer.
   Check browser and app separately. Correlate timestamps, process, host,
   matched rule, full group chain and final node for page, redirects and
   transfer at start, retries and end. Check whether the baseline actually
   splits. If nodes drift, repeat with one fixed US node for Muse only.
2. Prefer destination-side source IP and country observations for each host
   if available. Otherwise compare an approved IP echo through each actual
   node before and after. This is a proxy measurement only. Record equality
   and country, never raw IPs or request details. Mark unknowns explicitly.
3. Inspect status per hop (including 200, 206, 403 and 429), range continuity,
   time to first byte, bytes per elapsed second and completion. Compare final
   size to the expected total, test ZIP CRC and compare a trusted checksum
   if available. Keep only sanitized metrics locally. Never export HAR,
   credentials, signed links or samples.
4. Stop on unexpected routes, unrelated changes, auth errors, throttling,
   stalls or corrupt output. Restore the saved profile, providers and choices
   after testing, reconnect test sessions and verify baseline matches. If
   consistent exits still fail, investigate expiry, range handling and CDN
   performance before expanding coverage. A single success cannot prove cause.
