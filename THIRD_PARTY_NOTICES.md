# Third-Party Notices

本仓库自有代码使用 MIT + No Capture License（`MITNC-1.1`，`SPDX-License-Identifier: LicenseRef-MITNC-1.1`，Source-Available，详见 `LICENSE`）。本文件逐项保留所参考、收录或改写的上游资源的许可证与来源信息。上游许可证各归各；本仓库的 `MITNC-1.1` 许可证明确排除 `scripts/third-party/**`，不覆盖任何第三方上游授权（MIT / Apache-2.0 等上游保留其原许可证）。镜像文件完整性与上游元数据由 `scripts/third-party/THIRD_PARTY.lock` 与 `tools/verify_third_party_lock.py` 强制校验。

**执行口径（Van 2026-12-10 10:59 定版）**：GPL/AGPL 许可证的代码一律不并入本仓库，重写代替。标注“仅参考、不得原样并入”的条目只作为需求、差集对照或方法论参考，不得将其代码、规则列表原样并入生产模块。完整溯源表见 `docs/archive/audit-v1/Sources.json`（40 条，含每项的原始作者、原始仓库、原始文件路径、上游 Commit SHA、文件 SHA256、许可证、改动说明与已知限制）。

## 已并入（许可证与 MIT 仓库兼容）

### Maasea/sgmodule — Apache License 2.0
- 来源：https://github.com/Maasea/sgmodule（HEAD `65075cdb388fc5e3094afd7e7314c67b243f3525`，2026-07-19 后无更新）
- 涉及：`sources/YouTube.Enhance.sgmodule`、`sources/YouTubeAd.sgmodule`、`sources/youtube.request.js`、`sources/youtube.response.js` 及 `scripts/` 下同名副本
- 注意：`youtube.request.js` 在 initplayback 命中缓存时把请求重定向到作者的 Cloudflare Worker（`init-stream.maasea.workers.dev`）；移植时必须去掉，改为空响应回退 `v1/player` 的 no-worker 路线。`youtube.response.js` 为 132 KB 压缩 bundle，尚未逐行审计。YouTube 音乐后台播放机制上无解，已冻结、不动相关代码。

### Reukix/ukix — MIT License
- 来源：https://github.com/Reukix/ukix；fork `VanXQ/ukix` 已核实存在（HEAD `4e11acfe2c2c6a7920580eeaecd358d7765067f1`，含 LICENSE）
- 涉及：`sources/ukix-*.sgmodule`、`sources/ukix-*.js` 及 `scripts/` 下同名副本
- 注意：`ukix-xiaohongshu.js` 头部引用 `RuCu6/Loon` 的脚本地址，该仓库于 2026-12-10 核查返回 404（不可达），引用链无法验证，记 unverified。

### dmulle12/surge — MIT License
- 来源：https://github.com/dmulle12/surge（HEAD `9dbacc3ecd75d1a4501cbc462cfed40edf03d346`）；LICENSE 文件已实读：MIT License, Copyright (c) 2026 dmulle12（2026-12-10 核实）
- 涉及：`sources/douyin-adblock.js`、`sources/douyin-adblock.sgmodule` 及 `scripts/douyin-adblock.js`

### NSRingo/WeatherKit (v4.1.0) — Apache License 2.0
- 来源：https://github.com/NSRingo/WeatherKit（Release `v4.1.0`，tag commit `715bad47070f29f4164158ec119e983056441d54`，作者 VirgilClyne / NSRingo）
- 许可证：Apache License 2.0（与本仓库兼容，保留上游署名与版本溯源）
- 涉及：`Van-WeatherKit.sgmodule`、`scripts/third-party/weatherkit/LICENSE`、`scripts/third-party/weatherkit/v4.1.0/request.bundle.js`、`scripts/third-party/weatherkit/v4.1.0/response.bundle.js`
- 逐字节校验（2026-12-31 镜像自上游 Release `v4.1.0`，零改动）：
  - `request.bundle.js`：`437,691 bytes`，SHA256 `264b6a65b8eb5f3ff45c4de4d1b1e13884cb9178bbe4bad6e5a3d00505fa043f`
  - `response.bundle.js`：`446,999 bytes`，SHA256 `c4fba1badf4f13773a3b9794005bc1b3e34a170348c6e39b9ea157cd7f04d8c2`
- 改动说明：镜像脚本本体未做任何修改；`Van-WeatherKit.sgmodule` 仅移除 Surge 专有语法、合并 `/api/v[23]/weather/` 响应规则以减少 1 条常驻正则、补齐 `max-size`/`timeout` 上限、设置 `Storage="database"` 并将 5 条 `script-path` 改指本仓库 `dev/v2-rebuild` 镜像路径。

### 备用流媒体模块（`modules/`）与本地镜像静态资产
- 状态：以下 4 个模块均为 **按需启用备用模块**，外部脚本均钉死确定 Release 版本号（并移除 Surge 专有指令与广域 `s3.amazonaws.com` MITM、补齐 `timeout`/`max-size` 上限）；原 `BiliBili-Purify` 的 3 个浮动 GitHub Pages 静态资源已审计并镜像至本仓 `scripts/third-party/biliverse/settings/`：
  - **授权风险与分发边界标注（2026-12-31 事实核验）**：经逐文件核查上游 `Biliverse/Biliverse.github.io@51b4c0d931b55472808c1140af64d7da70dd1443` 全树 81 个文件与提交历史，该仓无独立 `LICENSE`、`package.json` 无 `license` 字段、源码与文档均无 SPDX 头；**仅 `Biliverse/.github` 仓含 Apache-2.0 `LICENSE`，同组织下其他仓库许可并不统一（例如存在 CC BY-NC 4.0 仓库），故 `Biliverse.github.io@51b4c0d931b5` 尚缺直接仓内许可证明，暂停扩大分发**（同目录 `scripts/third-party/biliverse/LICENSE` 与 `NOTICE` 完整留档）。
  - `bridge.mjs`（Apache-2.0 组织级推断，Biliverse，`6,715 bytes`，SHA256 `83134692a70806ae146ec4007038412c1b2ba07c5831becee9a0186edf2f3e01`）
  - `home.json`（Apache-2.0 组织级推断，Biliverse，`2,077 bytes`，SHA256 `ebc6828c5c96e630f381b6bb63d533f08c16285ae4335b3eb2f0bd0e1d7b2ed8`）
  - `theme.css`（Apache-2.0 组织级推断，Biliverse，`1,584 bytes`，SHA256 `373b08e83a4727826a35df50ff889c95088783cc4a9d299f57c47d40be8a575f`）
- **Biliverse/ADBlock + Enhanced**（Apache-2.0）：`modules/BiliBili-Purify.srmodule`，钉死 `ADBlock v0.7.5` + `Enhanced v0.6.4` + `NSNanoCat/PreferencePanes v1.3.3`
- **Biliverse/Global**（Apache-2.0，https://github.com/Biliverse/Global ）：`modules/BiliBili-Global.srmodule`，钉死 `v0.9.3`（3 条外部脚本）
- **DualSubs/Netflix**（Apache-2.0，https://github.com/DualSubs/Netflix ）：`modules/DualSubs-Netflix.srmodule`，钉死 `v0.6.1` + `DualSubs/Universal` 钉死 `v1.8.4` + `NSNanoCat/PreferencePanes` 钉死 `v1.3.3`
- **DualSubs/Universal**（Apache-2.0，https://github.com/DualSubs/Universal ）：`modules/DualSubs-Universal.srmodule`，钉死 `v1.8.4` + `NSNanoCat/PreferencePanes` 钉死 `v1.3.3`

### zmqcherish/proxy-script — 无许可证
- 来源：https://github.com/zmqcherish/proxy-script（HEAD `1d9f51bc9a0077d81998bb503ee6158ca83faa73`）；仓库根目录无 LICENSE 文件（2026-12-10 核实）
- 涉及：`sources/weibo_launch.js`、`sources/weibo_main.js` 及 `scripts/` 下同名副本
- 注意：无许可证即无明确复用授权。长期保留须取得作者授权或重写；在此之前仅作过渡收录。
- 分叉（M1 整改，2026-12-10，Van 15:13 批准）：`sources/weibo_main.js` 的 Env 类已由本项目改写——删除原 chavy 模板的全部出站能力（`runScript` / `getScript` / `get` / `post` / `send` 及 Node 分支），仅保留热路径实际使用的 `log` / `done` / `getdata` / `setdata` 及其依赖；`sources/weibo_launch.js` 未动。分叉后 `weibo_main.js` 与上游不再同步，详见 `Audit/m1m2-remediation.md`。

## 仅参考、不得原样并入

### iab0x00/ProxyRules — 无许可证，作者明文禁止转载
- 来源：https://github.com/iab0x00/ProxyRules（HEAD `b35fe21e5e916c9895baab2311e5b65e9d38a96f`）
- 涉及：`sources/DiDiClean.sgmodule`（经可莉转载）
- 作者声明仅供个人学习研究、禁止以任何形式转载分享。只能参考思路、独立重写；且该文件含一条 kelee.one 外部 JS 依赖（Map Local 引用滴滴小桔充电页脚本），kelee.one 对外网返回 Cloudflare 拦截、无法拉取托管，须二选一处理（取得源码托管进自有仓库，或删除该条 Map Local）。

### LOWERTOP/Shadowrocket-First — 无许可证
- 来源：https://github.com/LOWERTOP/Shadowrocket-First（HEAD `ca7ad4c0874fb60c93e009f213f0c2969e90d5f7`）；该仓为 README 索引仓，模块实体不在仓内，原始文件路径未核实
- 涉及：`sources/CtripAdBlock.sgmodule`、`sources/Xiangwan-Xiaohongshu.sgmodule`
- 复用授权不明；长期保留须取得授权或重写。

### blackmatrix7/ios_rule_script — GNU General Public License v2.0
- 来源：https://github.com/blackmatrix7/ios_rule_script（HEAD `0b6897dc17e0c513d25449c935a9694818e32f0c`）；上游已归档停更（最后推送 2026-10-27）
- 涉及：`sources/adlite.module`、`sources/weiboad.module`、`reference/adultramax.module`、`reference/AdvertisingLite.list`、`reference/BlockHttpDNS.list`
- GPL-2.0 与 MIT 路线不兼容。仅作差集对照与缺口补齐的参考来源（54 条缺口已补入 `Van-ADBlock.sgmodule` 的是筛选后的域名本身，文件本身不并入）。

### TG-Twilight/AWAvenue-Ads-Rule — GNU General Public License v3.0
- 来源：https://github.com/TG-Twilight/AWAvenue-Ads-Rule（HEAD `b70d71b65b83e0c152641bb6bb4dcf5375e286b7`）
- 涉及：`reference/AWAvenue.list`
- 仅作差集对照与缺口补齐的参考来源（148 条缺口已补入 `Van-ADBlock.sgmodule`），文件本身不并入。phase4（2026-12-10）：v2 B 节 328 行经本列表交叉验证（anti-AD 同时包含），仅作对照、不并入原文。

### fmz200/wool_scripts — GNU General Public License v3.0
- 来源：https://github.com/fmz200/wool_scripts（HEAD `3e778e676b8850862f4dd6501f0931e2ab3dc5b5`）
- 仅方法论参考（开屏专项筛选方法、以 App 为单位逐项筛选）；不全量并入，不订阅动态模块。

### osuphi/shadowrocket-startup-ads — GNU General Public License v3.0
- 来源：https://github.com/osuphi/shadowrocket-startup-ads（HEAD `85ce016b6ad54663018efe1b54b7bd66c93808ca`）；fmz200 开屏子集的派生仓库
- 仅方法论参考；不并入。

### akiralereal/shadowrocket-toolkit — GNU General Public License v3.0
- 来源：https://github.com/akiralereal/shadowrocket-toolkit（HEAD `f45de28fe932249503bf4d50a285884bc643ca94`）
- 仅打包方法参考（本地镜像 + SHA-256 台账 + QUIC 规则 + URL Rewrite 兜底，无 Worker 依赖）；无代码并入。

## 仅作需求参考（无代码、规则并入）

### 可莉插件中心（luestr/ProxyResource，hub.kelee.one）
- 网站 https://hub.kelee.one/，仓库 https://github.com/luestr/ProxyResource
- 仓库 CC BY-NC-SA 4.0 只覆盖配置模板；插件本体（`.lpx` + kelee.one 托管的 97 个 JS + 6 个 JQ）不受其覆盖；hub 首页明文禁止爬取本站内容、二次修改及公开分发，另有“Loon 专用，不建议其他工具转换”与“禁止在中国境内平台公开传播或售卖”。
- 结论：只记需求、全部自研。不复制、转换、转载任何 `.lpx` 与 kelee.one 脚本，不订阅或远程引用 hub 地址。

### Biliverse/ADBlock — Apache License 2.0
- 来源：https://github.com/Biliverse/ADBlock（HEAD `b0051916843f269d4b377aaf177f0d9e7b12e393`）
- 仅取接口清单与 MITM 主机名表作核查清单，独立重写。Workers 版把几乎全部 Bilibili API 流量（含鉴权头）重定向到第三方，不可原样采用。

### privacy-protection-tools/anti-AD — MIT License
- 来源：https://github.com/privacy-protection-tools/anti-AD（HEAD `593d3d7ac36a5c386b24d4f3b88ca0598dc25b52`）；文件 `anti-ad-surge.txt`（头部 `#VER=20261208140942`，102,453 条，全 DOMAIN-SUFFIX；SHA256 `263423a0abded3380c5abb0942021e6e065dc48d48b302081888c6765b2604b4`；git blob SHA `974cccffa50332bf38ade696dbb239f78d4d2709`；获取日期 2026-12-10）
- phase4（2026-12-10）已并入 614 行：经 `reference/base-ad-domains-v2.txt` B 节（anti-AD × AWAvenue 交叉验证，328 行）与 C 节（anti-AD 仅有，287 行，减去与 worker 2 的 DOMAIN 决定冲突的 `DOMAIN-SUFFIX,ads.google.com` 1 行）进入 `Van-ADBlock.sgmodule` [Rule]。MIT 许可证允许并入；原始列表文件本身未存入仓库（仅记录 SHA256 与 commit，见 `Audit/Sources.json`）。
- 注意：anti-AD 的 easylist 把 `ads.google.com` 列为例外（广告主后台入口）；本项目仍按底本配置口径以最窄 `DOMAIN,ads.google.com,REJECT` 拦截（见 `Audit/Reports/phase4-report-2026-12-10.md`），是否继续拦截待 Van 定。

### Sub-Store — GNU Affero General Public License v3.0
- 仅作外部工具使用，不可并入本仓库。

### Script-Hub — GNU General Public License v3.0
- 仅开发期转换器使用，不进模块。

### VirgilClyne 相关 — MIT / Apache-2.0
- VirgilClyne/Cloudflare 为 MIT；已引用的代码发布仓（`NSRingo/WeatherKit`、`Biliverse/ADBlock`、`Biliverse/Enhanced`、`Biliverse/Global`、`DualSubs/Netflix`、`DualSubs/Universal`、`NSNanoCat/PreferencePanes`）为 Apache-2.0（注意：`Biliverse` 组织内各仓许可并不统一，例如 `Biliverse/bilibili-API-collect-backup` 为 CC BY-NC 4.0，且 `Biliverse/Biliverse.github.io@51b4c0d931b5` 无直接仓内许可证明，见上方「备用流媒体模块」与 `scripts/third-party/biliverse/NOTICE`）。其中 `NSRingo/WeatherKit v4.1.0` 已镜像并入本仓库（见上方「已并入」）；其余 `modules/` 下 4 个备用模块仅保留改名封装与钉版外链（当前未启用），未镜像脚本本体。

### RuCu6/Loon — 许可证未知，仓库不可达
- `ukix-xiaohongshu.js` 头部引用的来源；2026-12-10 核查返回 404（可能已删除/改名/设为私有），引用链无法验证。待 Van 决定该引用链的处理。
