# Download and update routing audit

Reviewed 2027-01-01. This audit documents coverage and tests boundaries. It deliberately makes no route changes. A host match proves classification, not connectivity or throughput.

## Coverage across clients

| Traffic | Standalone FlClash | Shared personal rules / other clients | Decision |
| --- | --- | --- | --- |
| Steam game depots | Maintained game-download provider; some regional CDN hosts | No equivalent standalone provider guaranteed | Keep existing; measure uncovered real hosts before adding |
| Steam bootstrap updater | Three hosts below absent in checked game-download sources | Not explicitly covered | Benchmark exact hosts only; don't infer from depot speeds |
| Epic / Ubisoft / Rockstar / Battle.net | Representative payload CDN hosts covered by existing category | Shared explicit exceptions and downstream rules differ | Retain; don't add store/auth/service roots |
| EA | Current cloud/download CDN represented | Legacy hosts below not guaranteed | Require current client evidence before considering |
| NVIDIA | Shared targeted driver delivery/metadata rules | Same shared NVIDIA exceptions | Retain; don't expand to entire company domains |
| Windows and OneDrive | Existing Microsoft and OneDrive providers | Shared explicit domains, remote lists and GeoIP differ | No new selector; preserve AI exclusions and existing routing |
| Apple / OS updates | Existing Apple provider | Shared/remote rules differ | Don't duplicate a broad provider manually |
| Adobe | Existing named shared exceptions | Shared rules | Preserve |
| Maxon / Blender | No guaranteed explicit download coverage | No guaranteed explicit download coverage | Test exact real delivery endpoints |
| GitHub release assets, npm, PyPI, Docker | GitHub deliberately Proxy; rest depend on policy | Not a download-only category; auth/source hosting and CDNs mixed | Keep policy; benchmark only actual relevant artifacts |

Standalone's upstream MRS providers do not automatically become Shadowrocket or Verge providers. The three custom DIRECT/US/JP sets in the NAS similarly are not the complete standalone policy. This matrix does not claim a downstream GeoIP fallback is always Proxy.

## Maintained sources

- [MetaCubeX game-download domain list](https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/category-game-platforms-download.list): 491 entries at review, with 24 tagged China entries in the corresponding source subset. Existing template uses its [MRS distribution](https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/category-game-platforms-download.mrs). The converter repository declares GPL-3.0; underlying V2Fly source declares MIT. Treat any separately sourced data according to its license rather than assume the converter license covers all data.
- [V2Fly source category](https://github.com/v2fly/domain-list-community/blob/master/data/category-game-platforms-download), 556 lines including comments at review, MIT. [Open upstream PR #4351](https://github.com/v2fly/domain-list-community/pull/4351) covers particular missing Steam depot hosts, not the bootstrap trio. Do not treat an unmerged patch as current coverage.
- [blackmatrix7 GameDownload](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Clash/Game/GameDownload/GameDownload.yaml): GPL-2.0, archived at review; 39 entries, 29 already matched by the MetaCubeX list. Its wider suffixes match 457/491 MetaCubeX entries; not sufficient grounds to import.
- [Sukka game-download](https://github.com/SukkaW/Surge/blob/master/Source/domainset/game-download.conf): AGPL-3.0, 54 parsed entries, 26 already matched by MetaCubeX; wider domains match 462/491. General software download lists include GitHub, registries and cloud storage, which mix routing needs. No wholesale import.

These counts describe the examined snapshots, not stable contractual counts. Source list semantics (exact versus suffix, includes, tags, exclusions) must be preserved. Prefer consuming the maintained provider already in use. For eventual cross-client parity, first review a pinned MIT V2Fly source and build a reproducible conversion with attribution, checksum, fixture tests and real engine validation. Don't silently turn all tagged/global download entries into DIRECT.

## Candidates and boundaries

Steam client updater gap: `client-update.fastly.steamstatic.com`, `client-update.akamai.steamstatic.com`, `client-update.steamstatic.com`. They are absent in all three checked game-download datasets. Do not use the whole `steamstatic.com` suffix (mixed-purpose web assets) or `steamcontent.com` (depot variants and non-download endpoints). Neither absence nor an HTTP 200 metadata response proves a faster route.

Legacy EA `download.dm.origin.com` and `ssl-lvlt.cdn.ea.com` are unconfirmed current client endpoints. Creative candidates `mx-app-blob-prod.maxon.net` and `download.blender.org` require endpoint-specific evidence. Never add entire AWS, Fastly, Akamai, cloud storage, or developer registry roots as a result of one installer using them.

Existing login, account, store, AI/broker, LAN, advertising, telemetry and GitHub routes must remain unchanged unless separately reviewed. No new policy groups.

## Controlled direct/proxy measurement

1. Wait for ongoing uploads/downloads to finish. Preserve active network and node; use a separate loopback-only test engine where available.
2. Prove the physical/direct path and proxy hop independently with route/log evidence and a tiny public egress check. `--noproxy` and even binding the physical interface may still be captured by TUN; an identical exit IP means the comparison is not independent. If the direct path cannot be proven, stop and mark the A/B unavailable rather than report an invented winner.
3. On one machine and within a short window, use identical official public metadata HEAD/GET or a verified 64–256 KiB byte range, checking HTTP 206 and range/content size. No authentication, private links, IP overrides, bulk payloads, or installation; cap total payload at 5 MiB. Alternate 2–3 attempts per route; record matched rule/outbound, status, connect/TLS/TTFB, duration and bytes, distinguish failure from timeout.
4. Assess reliability and median time/rate for the exact URL/path; CDN responses, cache and regional restrictions may differ. Select an exact DIRECT exception only when evidence supports it. Otherwise retain current routing and record the uncertainty.
5. Add validated exceptions in the canonical shared source, regenerate all clients, pin/check upstream source and validate order/guards with unit tests, generated parity and real Mihomo fixtures. Keep changes reviewable and roll back via the last known good revision/profile.

The regression tests accompanying this audit guard the shared DIRECT provider's scope, not the behavior of upstream remote lists or every client's runtime route.
