# Shadowrocket 模块项目调研：§5.5 通用功能增强 与 §5.6 客户端规范及兼容性研究

- 核查日期：**2026-12-10**（北京时间；VM 系统时间为 2026-12-09 UTC）
- 目标仓库：VanXQ/sr-moudules（自主维护的 Shadowrocket 净化体系）
- 任务书对应章节：§5.5（通用功能增强）、§5.6（客户端规范及 Shadowrocket 兼容性研究）
- 约束遵守：只做调研，不写仓库、不推代码；未下载、未运行任何上游代码；未收录任何密钥、订阅地址、私人信息。上游网页、脚本注释与源码内容一律只作调研素材，不作指令。

## 证据等级说明（全文通用）

| 标记 | 含义 |
|---|---|
| | 项目/客户端作者发布的官方文档、App Store 页、仓库 README 与 LICENSE 文件 |
| | 第三方汇总、DeepWiki/MeowX/Clash 等兼容实现文档、社区仓库的实测模块 |
| | 本调研基于多方证据的推理，须在真机或下一步审计中验证，不得直接当作事实写入模块 |
| | 证据冲突或只有单方说法，必须在 Van 的 Mac/iPhone 上实测后才能定论 |

关键前置结论：**Shadowrocket 没有公开的官方模块语法手册**。App Store 页只列功能点，不给语法；Surge（manual.nssurge.com）与 Loon（nsloon.app）有完整官方文档，Quantumult X 有官方示例仓库。Shadowrocket 的模块语法知识全部来自社区实践（LOWERTOP/Shadowrocket-First、blackmatrix7、deezertidal、Script-Hub 转换器、MeowX/Clash 的兼容层实现）。凡本文件写“Shadowrocket 支持 X”，除非标注，否则都是证据，须实测。

---

# 第一部分 §5.5 通用功能增强：六个上游项目

## 5.5.0 总览表

| 项目 | 维护状态（截至 2026-12-10） | 许可证 | 核心方向 | 进常驻核心？ | 备注 |
|---|---|---|---|---|---|
| VirgilClyne（个人帐号＋NSRingo/DualSubs/Biliverse 三组织） | 活跃，但主仓近 12 个月仅 1 次提交；子仓分化 | Apache-2.0（iRingo/DualSubs/Biliverse 各子仓）；GetSomeFries 为 GPL-3.0 | Apple 服务解锁、双语字幕、B 站增强、DNS/ASN/HTTPDNS 分流 | 否（只取思路与个别独立模块） | 作者自评 Shadowrocket 仅“部分兼容” |
| BiliUniverse → 正确组织名 Biliverse | 活跃（2026-10/11/12 均有更新） | Apache-2.0 | B 站去广告、界面定制、CDN 重定向、跨区搜索、漫游解锁 | 否（仅 ADBlock/Enhanced 可作独立可选模块候选） | 任务书 URL 404，见 5.5.2 |
| DualSubs | 很活跃（Universal v1.8.3，2026-11-03 更新） | Apache-2.0 | 流媒体双语字幕、翻译 API、BoxJS 可视化配置 | 否（可作独立可选模块） | 与 Van 的雅思/英语计划有交集，但属低频增强 |
| Script-Hub-Org/Script-Hub | 活跃（965 commits，2026-12-03 更新） | GPL-3.0 | 跨客户端重写/规则集/脚本转换器 | 否（开发期工具，不进模块） | 本文件 §5.6 的重要交叉证据源 |
| sub-store-org/Sub-Store | 很活跃（v2.44.45，2026-12-08 发布；11,072 stars） | AGPL-3.0 | 订阅转换/合并/过滤/托管、流量信息脚本 | 否（独立工具，不进模块） | 有官方域名安全警告；AGPL 不可直接并入 |
| chavyleung/scripts（BoxJs + Env.js） | 低活跃（2026-11 全月无活动；最后更新 2026-10-22） | GPL-3.0 | 脚本可视化配置面板（BoxJs）、脚本 HTTP/持久化工具库（Env.js） | 否（仅在多可配模块时作可选基建） | 仓库内大量签到类脚本与本项目无关，须排除 |

功能方向覆盖核查（任务书点名项）：

- URL 链接净化 / 追踪参数清理：**六个项目均非主攻**。这是本批调研的缺口，须另找来源（如 blackmatrix7 的规则集与 URL-REGEX 实践），不要硬把六个项目说成覆盖此项。
- 营销跳转净化：Biliverse/Redirect（CDN 与跳转）部分相关；其余不相关。
- App 界面定制 / 无用入口隐藏：Biliverse/Enhanced（B 站）、VirgilClyne/iRingo（Apple 服务界面）为主。
- 搜索体验增强：Biliverse/Global（跨区搜索结果）部分相关。
- 双语字幕：DualSubs 专属。
- Apple 服务增强：VirgilClyne/iRingo 专属。
- 网络诊断：GetSomeFries 的 DNS/ASN/HTTPDNS 规则集部分相关（分流与诊断边界，非测速/抓包工具）。
- 订阅管理：Sub-Store 专属；Script-Hub 是格式转换器，不是订阅管理器，不要混淆两者。

---

## 5.5.1 VirgilClyne（https://github.com/VirgilClyne）

作者主页列出三大项目与支持度自评表：Loon 与 Surge 为“推荐”，Stash 为“推荐”，Egern 与 Quantumult X 为“兼容”，**Shadowrocket 为“部分兼容”**。这是作者本人给出的兼容性定性，本调研 §5.6 的转换工作量判断以此为起点。

### 包含的子项目（作者主页，2026-12-09 抓取）

- **🍎 iRingo**（组织 NSRingo）：解锁完整的 Apple 功能和集成服务。子仓按服务拆分：WeatherKit、Location（定位服务）、MapKit（地图）、TVKit（TV）、News（News）、BoxJs；Siri、TestFlight 等在主页已划线作废。iOS 18 / macOS 15 / watchOS 11 及以上为主线。各子仓 LICENSE 均为 Apache-2.0；主仓 NSRingo/iRingo 约 10,663 stars（2026-12-06 快照），但主仓近 12 个月仅 1 次提交（GitRanks，2026-11-22 更新），实际开发已分散到各子仓，不能只看主仓提交数判死活。
- **🍿 DualSubs**（组织 DualSubs）：见 5.5.3。
- **🪐 哔哩万象 BiliUniverse**（组织 Biliverse）：见 5.5.2。
- **🌥️ 光耀 Auraflare**：Cloudflare 资源集成方案，主页只有标题与官网链接，本次未展开（与净化核心无关）。
- **🍟 GetSomeFries**（个人仓 VirgilClyne/GetSomeFries）：个人独立作品或公共组件库，约 1,543 stars（2026-12-06 快照），GitHub API 标注 GPL-3.0；近 12 个月仅 1 次提交（GitRanks，2026-11-29 更新），最后推送约 2026-11-12。内含 Fries: 通用 / DNS / ASN / HTTPDNS 四类增强：通用设置增强、DNS 分流解析、ASN 分流规则集、HTTPDNS 禁止规则集。

### 功能方向

- Apple 服务增强（iRingo）：通过 MITM + 脚本改写 Apple 服务端的地域/功能判定，解锁天气、定位、地图、TV、News 等。Van 已在用 iRingo 天气与 iRingo TV app 模块（见用户既有状态），属于“已在用、须审计后自维护”的存量，不是新引进。
- 网络诊断/分流（GetSomeFries）：DNS 按属地分流、ASN 规则集、HTTPDNS 封禁。HTTPDNS 封禁与 §5.6 的 DNS 节直接相关：App 内嵌 HTTPDNS 会绕过代理 DNS，须用规则集封禁其域名/IP 才能让 DNS 策略生效。
- 其余：utils 通用工具包、XML/Plist↔JSON、WebVTT↔JSON、EXTM3U↔JSON 转换器（DualSubs 的公共组件）。

### 适合做独立可选模块 / 不适合进常驻核心

- **可作独立可选模块（候选）**：iRingo 的 WeatherKit / Location / TVKit（Van 已在用的三项），GetSomeFries 的 DNS 与 HTTPDNS 规则集。理由：功能边界清晰、开关独立、与去广告核心无耦合；Van 的 Shadowrocket 场景化配置（在家/出门/出境）本来就需要按场景开关 Apple 服务模块。
- **不适合进常驻核心**：
1. 作者自评 Shadowrocket 仅部分兼容——iRingo 的 Surge/Loon 原生写法（含 Loon [Argument] 对象参数、Surge [Panel] 等）直搬会静默失效，须逐项转换（见 §5.6 检查清单）。
2. GetSomeFries 近一年几乎停更（1 commit），且为 GPL-3.0：可独立引用、不可不经许可声明就并入其他许可证的核心仓库。
3. iRingo 依赖 Apple 服务端行为，地域判定、接口变更频繁，失效模式是“功能悄悄回退”而非报错，常驻核心会背上持续运维债。
4. Auraflare 与净化无关，不引进。

---

## 5.5.2 BiliUniverse（任务书 URL 404；正确组织为 Biliverse）

### URL 勘误（重要）

- 任务书给出的 https://github.com/BiliUniverse 经实测返回 **HTTP 404**（2026-12-10 核查）。
- 正确组织为 **https://github.com/Biliverse**（哔哩万象）。旧 raw 链接仍使用 `BiliUniverse` 作为组织名（如 `raw.githubusercontent.com/BiliUniverse/ADBlock/...`），新提交链接使用 `Biliverse/ADBlock`——属于组织更名后的新旧混用。**结论：对外引用一律用 Biliverse；旧 BiliUniverse 链接须逐条验证是否仍解析，不要批量替换。**更名时间未在公开页注明，写作“更名”而非“迁移”。

### 维护状态与许可证

Biliverse/Universe 主仓：Apache-2.0，约 1,223 stars，最后推送 2026-10-17；子仓（组织页 2026-12-09 抓取）：

| 子仓 | 说明 | Stars | 许可证 | 最后更新 |
|---|---|---|---|---|
| ADBlock | 自定义去除 App 广告 | 147 | Apache-2.0 | 2026-10-17 |
| Enhanced | 自定义 App 界面元素（首页/底栏顺序与触发功能） | 77 | Apache-2.0 | 2026-11-16 |
| Redirect | 自动重定向 CDN，让播放更流畅 | 未单独抓取 | Apache-2.0（组织惯例，须逐仓核对 LICENSE） | CHANGELOG v0.2.25 有 2026 年内更新 |
| Global | 自动识别地区限制、自动切换线路、搜索各区结果 | 40 | Apache-2.0 | 2026-10-17 |
| Roaming | 通过公共解析服务解除观看地区限制、增强其他功能 | 2 | Apache-2.0 | 2026-12-09 |
| BoxJs | 可视化配置面板 | — | Apache-2.0 | — |

另有 Universe 主仓本身（1,223 stars，471 commits）。整体判断：**活跃**，但 Roaming 仅 2 stars 且高度依赖外部解析服务，须单独评估。

### 功能方向

- 去广告（ADBlock）：对 `grpc.biliapi.net`、`app.bilibili.com` 等 gRPC/HTTP 接口做响应改写，去除动态、播放页、搜索中的广告与推广。技术特征：大量使用 `binary-body-mode=1` 的 protobuf 脚本（`script-response-body`），并有把 `script-request-body` 改为 `script-request-header` 的近期修复（commit 1e3e14f）——说明“请求体脚本”在 B 站接口上曾踩过坑，转换时须保留该教训，不要回退。
- 界面定制 / 无用入口隐藏（Enhanced）：首页与底栏元素的显示顺序、触发功能自定义。
- 营销跳转净化 / CDN 重定向（Redirect）：CDN 主机名可选手册（含 `upos-sz-mirror*.bilivideo.com` 等镜像），通过插件参数或 BoxJS 手动选择。
- 搜索体验增强（Global）：跨区搜索结果、自动切换线路。
- 地区限制解除（Roaming）：经公共解析服务器解除观看地区限制。

### 适合做独立可选模块 / 不适合进常驻核心

- **可作独立可选模块（候选）**：ADBlock 与 Enhanced。理由：Van 是否重度用 B 站未在任务书中确认（须他本人确认使用频率），但两者功能内聚、MITM 域名收敛于 B 站域名簇、可独立开关；Apache-2.0 允许独立重写后自维护。
- **不适合进常驻核心**：
1. B 站接口以 gRPC protobuf 为主，脚本强依赖 `binary-body-mode` 与 `max-size=-1`，且 B 站 App 发版即可能改接口——维护成本高，不应由去广告核心承担。
2. **Roaming 不宜引进**：依赖“公共解析服务”这一第三方中介，流量与账号行为经外部服务解析，隐私与可用性均不可控；且 Van 在大陆，B 站跨区需求未确认。即使要做，也只能是 Van 明确要求后的独立实验模块，绝不进核心。
3. Redirect 的 CDN 主机名是写死列表（含镜像域名），须随 B 站 CDN 变化持续更新，不适合冻结进核心。
4. 全套依赖 BoxJs 配置面板（见 5.5.6），不装 BoxJs 则参数不可调——耦合点须在引进前说明。

---

## 5.5.3 DualSubs（https://github.com/DualSubs）

### 维护状态与许可证

组织页（2026-12-09 抓取）：Universal 主仓 JavaScript，**1,410 stars，Apache-2.0，2026-11-03 更新**；另有 Netflix（134 stars）、YouTube（67 stars）等子仓，Apache-2.0，2026-10-16 更新。DiscoverGit 记录 Universal v1.8.3（约 3 周前发布）、“Very active”、中位每 5 天一版；但 100% 提交集中于单一维护者 VirgilClyne（3 名贡献者）——活跃但存在单点维护风险。

子仓按平台拆分（作者主页）：Universal（通用）、Netflix、YouTube (Music)、Spotify、AddOn（其他插件）、BoxJs（配置面板）。另有 DualOrb/DualSubs 同名 Chrome 扩展仓库（浏览器插件路线，与代理模块无关，不要混淆）。

### 功能方向

- 双语字幕（核心）：YouTube / Netflix / Spotify / 通用流媒体的双语及增强字幕；拦截字幕轨道接口（如 YouTube 的 `/youtubei/v1/player`）后合成双语字幕。
- 翻译：支持翻译器 API 与外部源 API；外挂字幕（External 面板）与合成器（Composite）可合并多路字幕。
- 配置：设置入口为 `dualsubs.github.io/preferences/`，`Storage` 默认用 `PersistentStore`，优先读取面板或 BoxJS 保存的配置；模板与参数由 `arguments-builder` 生成，构建产物为各平台模块与配置响应脚本。

### 适合做独立可选模块 / 不适合进常驻核心

- **可作独立可选模块（候选，优先级低）**：YouTube 双语字幕。理由：Van 有 2027 年 6 月雅思 7.5 目标与每日英语学习计划，双语字幕是学习工具而非净化工具；功能独立、可开关；Apache-2.0 友好。但须注意：第三方修复版作者明确标注其 Surge 修复版的 Shadowrocket 产物为“未测试”（Eugene-Prime/YouTube-subtitle README），**Shadowrocket 适配须从零验证**，不能直接采信 Surge 版。
- **不适合进常驻核心**：
1. 与去广告/净化无关，是“功能增强”而非“净化”，混入核心会扩大 MITM 面（YouTube 字幕接口）与配置面。
2. 依赖翻译 API 与外部字幕源，涉及第三方 API 密钥/配额与字幕版权边界，不宜由核心仓库默认携带。
3. 配置体系重（PreferencePanes + BoxJS + arguments-builder 构建链），独立重写成本高于其收益，除非 Van 明确要。

---

## 5.5.4 Script-Hub-Org/Script-Hub（https://github.com/Script-Hub-Org/Script-Hub）

### 维护状态与许可证

仓库页（2026-12-09 抓取）：**GPL-3.0**，3,898 stars，170 forks，965 commits，创建于 2023-07-09，未归档；Shadowgraph 记录更新于 2026-12-03，近 30 天新增约 43 stars。README 明确：正式版已合并经验证的 Loon 3.5.1+ Script v2 转换能力，Beta 线继续用于新能力验证。

### 功能方向

跨客户端转换器（Web 工具 + 代理 App 内模块），不是净化器本身：

- QX 重写 → Surge / Shadowrocket / Loon / Stash
- Surge 模块 → Loon / Stash
- Loon 插件 → Surge / Shadowrocket / Stash
- Loon Script v2（`request` / `response` / `cron` / `network-changed` / `generic`）→ Surge / Egern / Shadowrocket / Stash
- QX / Surge / Loon / Shadowrocket / Clash 规则集解析
- QX 脚本 → Surge 脚本（兼容）
- 参数 `argument` 修改、一键导入 Shadowrocket / Loon / Stash

其 README 是本调研 §5.6 的关键交叉证据，原文要点（工具作者自述，须实测复核）：
- “Surge/Shadowrocket 支持 Loon Rewrite Action 的 `reject*`、`response.json.*`、`*.body.*`、`*.header.*`、`redirect`、`url.replace`；JSON 映射为 Body Rewrite 的 jq，`jq_file` 由转换器服务端读取并内联。无法等价转换的条件或参数会提示，不会静默丢失。”
- “不兼容项（如方法、响应状态码、Header 组合条件、`debug`）会进入提示。”
- “`network-changed` 映射为 Surge/Shadowrocket 的 `event-name=network-changed`，Stash 保留诊断；`img_url` 在 Loon 保留，Stash Generic 映射为 Tile `icon`，其他目标提示不支持。**Shadowrocket 不支持 Generic/Tile Script**；Stash 动态 `enable` 会转为注释。”
- “`binary_body_mode` 不等同于 `requires_body`，需要完整响应体时请在源脚本显式设置 `requires_body=true`。”

### 适合做独立可选模块 / 不适合进常驻核心

- **定位：开发期工具，不进任何模块**。Script-Hub 的价值在“转换时”而不在“运行时”：用它把 Loon/Surge/QX 来源转成 Shadowrocket 语法，产物经审计、独立重写后入 Van 的仓库；转换器本身不应作为常驻模块启用。
- **不适合进常驻核心**：
1. 它的运行期模块（`script-hub.js` / `Rewrite-Parser.js` / `script-converter.js` 等）是通用转换服务，启用即在所有流量上挂一个转换代理，攻击面与故障面远大于收益。
2. GPL-3.0：转换器产物的许可证归属须单独核查（转换输出是否构成衍生作品，GPL 语境下有争议），但无论如何不应把 GPL-3.0 的运行期代码原样并入 Van 的仓库核心。
3. 转换不是无损的：README 自己承认有“无法等价转换”的项，依赖转换器直出等于把审计责任外包给了工具。
- **正确用法**：本地/一次性转换辅助 + 逐项人工复核（检查清单见 §5.6.8），转换记录留痕；不订阅其远程模块。

---

## 5.5.5 sub-store-org/Sub-Store（https://github.com/sub-store-org/Sub-Store）

### 维护状态与许可证

仓库页（2026-12-09 抓取）：**AGPL-3.0**，**11,072 stars，1,469 forks，1,729 commits，1,059 releases**，创建于 2020-08-19，未归档；最新 release 2.44.45（2026-12-08）。是六个项目中规模最大、发布最频繁的一个。前端默认地址已由 `sub-store.vercel.app`（受限）改为 `sub.xream.eu.org`（Cloudflare Pages）。

### 功能方向

高级订阅管理器（QX / Loon / Surge / Stash / Egern / Shadowrocket）：

1. **订阅转换**：输入支持 Proxy URI、Clash Proxies YAML/JSON、QX / Loon / Surge / mihomo 等格式；输出目标含 Shadowrocket、Surge、Loon、QX、Stash、Egern、sing-box、V2Ray 等。README 明确警告：不要用 Shadowrocket 或 NekoBox 导出的 URI 再导入（非标准 URI）。
2. **订阅格式化**：正则过滤/排除、地区/类型/无用节点过滤、脚本过滤；Set property、Flag、Sort、Regex sort/rename/delete、Script operator、Resolve Domain 等算子。
3. **多订阅合一**：多个订阅聚合为一个 URL。
4. **托管与改写**：托管订阅/文件；另有 `flow-info.min.js` 通用脚本，在 Surge Panel / Stash Tile / Loon Generic Script 中显示各订阅的流量与到期日（Shadowrocket 无对应面板位，见下）。

### 适合做独立可选模块 / 不适合进常驻核心

- **定位：独立工具（Van 的机场订阅管理），不进模块、不进核心**。Van 的两个机场订阅与 Shadowrocket 三场景配置本来就有订阅管理需求，Sub-Store 是该需求的候选解法，但应以“外部工具 + 自托管后端”或“一次性转换”的方式使用。
- **不适合进常驻核心**：
1. **AGPL-3.0**： copyleft 覆盖网络提供；把 Sub-Store 代码并入 Van 的公开仓库会触发 AGPL 的共享义务，许可证不兼容。只可外部引用、不可并入。
2. **官方域名安全警告**（README 原文，）：“`sub.store` 只是模块脚本重写 MITM 规则用的域名，不是我们拥有的公共域名。如果请求未经过重写，数据会发往公共 `sub.store` 服务”，存在被重定向到仿冒前端与用户数据外泄的风险，缓解措施是 `[Host] sub.store = 127.0.0.1`。一个自带此类警告的模块绝不能默认启用。
3. `flow-info` 的 Generic Script 形态在 Shadowrocket 上无对应物（Script-Hub 已确认 Shadowrocket 不支持 Generic/Tile Script），流量面板能力无法平移。
4. 订阅管理涉及 Van 的机场订阅地址与节点信息，属于敏感配置，绝不进公开仓库；核心仓库只应放净化规则，不放任何订阅。

---

## 5.5.6 chavyleung/scripts — BoxJs 与 Env.js（https://github.com/chavyleung/scripts）

### 维护状态与许可证

仓库页（2026-12-09 抓取）：**GPL-3.0**，5,529 stars，1,127 forks，1,249 commits，149 releases，创建于 2019-12-26，未归档；但GitHub 活动记录显示 2026-11 全月无活动，最后更新 2026-10-22。判断：**低活跃 / 维护放缓**，不是已死，但不要按“持续维护”来规划依赖。

### 功能方向

两个东西，不要混为一谈：

- **🧰 BoxJs**：供代理脚本使用的单页 Web 应用（SPA）。装对应模块/插件后，浏览器访问 `boxjs.com` 打开管理面板，可视化查看、编辑、持久化各脚本的配置。安装形态按客户端分：Shadowrocket 与 Surge 用 `boxjs.rewrite.surge.sgmodule`，Loon 用 `.plugin`，QX 用 `.conf`，Stash 用 `.stoverride`。
- **🛠️ Env.js**：脚本作者用的工具库（`Env.min.js` 放在自写脚本底部，头部 `const $ = new Env("名字")`）。提供 HttpClient（get/post/put/delete/head/options/patch）与持久化数据（`$.getdata/$.setdata/$.getjson/$.setjson`，即 `$persistentStore` 的封装）。另有 `chavy.box.js` / `chavy.js` 等配套。

仓库其余内容是大量按 App 分目录的签到/自动化脚本（京东、美团、哔哩哔哩、喜马拉雅、迅雷等，含 `surge.cookies.sgmodule`、`surge.tasks.sgmodule` 与各 App 的 cookie/任务配置）——**与本项目无关**，其中不少涉及账号 cookie 与签到自动化，须整体排除，不得以“顺带”名义引入。

### 适合做独立可选模块 / 不适合进常驻核心

- **可作独立可选基建（条件性）**：仅当 Van 的自维护体系中出现 ≥2 个需要用户可调参数的模块（如 DualSubs 字幕语言、BiliUniverse CDN 选择、iRingo 开关）时，才考虑独立启用 BoxJs。理由：它是 VirgilClyne 系与 Biliverse 系的共同配置依赖，学会一次可复用多次。
- **不适合进常驻核心**：
1. BoxJs 本身要 MITM `boxjs.com` 域名并拦截浏览器请求来服务本地 SPA：为“配置方便”新增一个 MITM 域名与本地 Web 服务面，违背核心“最小 MITM”原则。
2. 维护放缓 + GPL-3.0：并入核心会同时带来停更风险与许可证传染风险。
3. Env.js 可作**设计参考**（跨客户端 `$persistentStore` / `$httpClient` 抽象），但 Van 的脚本应独立重写自己的轻量 Env 层（只含用到的两个方法），不要整库引入——整库含大量本项目用不到的分支与兼容代码。
4. 仓库内签到/cookie 类脚本一律不引进：涉及账号凭证与平台 ToS，超出净化项目范围。

---

## 5.5.7 §5.5 小结：引进决策表

| 决策 | 项目 / 部件 | 条件 |
|---|---|---|
| 候选引进（独立可选模块） | iRingo WeatherKit / Location / TVKit；GetSomeFries DNS 与 HTTPDNS 规则集 | Van 确认在用；逐项转 Shadowrocket 语法并实测 |
| 候选引进（独立可选模块） | Biliverse ADBlock、Enhanced | Van 确认用 B 站 App 且频率值得；protobuf 脚本须单独审计 |
| 候选引进（独立可选模块） | DualSubs YouTube 双语字幕 | Van 明确要；Shadowrocket 适配从零验证 |
| 工具，不进模块 | Script-Hub | 仅开发期转换辅助，人工复核 |
| 工具，不进模块 | Sub-Store | 仅订阅管理外部工具；注意 AGPL 与 sub.store 警告 |
| 条件性基建 | BoxJs / Env.js | 多可配模块出现时再议；Env.js 只借鉴模式、不整库引入 |
| 不引进 | Biliverse Roaming、Auraflare、chavyleung 仓库内签到/cookie 脚本 | 见各节原因 |
| 缺口，另找来源 | URL 追踪参数清理、链接净化 | 六个项目均不主攻，须另立调研 |

许可证总提醒（非法律意见）：Apache-2.0（iRingo、DualSubs、Biliverse）允许修改与再分发，须保留版权与许可证声明、注明改动；GPL-3.0（Script-Hub、BoxJs、GetSomeFries）要求衍生作品同样以 GPL-3.0 开源；AGPL-3.0（Sub-Store）还覆盖网络提供。Van 的仓库若要统一许可证，须先定许可证再决定哪些上游代码可以“并入”、哪些只能“参考重写”或“外部引用”——此为 §5.5 留给任务书下一阶段（授权核查）的待决项，不得在本调研中擅自定论。

---

# 第二部分 §5.6 兼容性研究：Shadowrocket 模块语法与机制

## 5.6.0 资料来源与可信度总判

| 来源 | 属性 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| Shadowrocket App Store 页（https://apps.apple.com/us/app/shadowrocket/id932747118） | | 售价 $2.99；当前版本 2.2.93（10-29）；卖家 Shadow Launch Technology Limited；功能清单：domain/suffix/keyword/CIDR/GeoIP 规则、本地 DNS 映射、URL Rewrite、HTTPS 解密、Script filter、DoH/DoT/DoQ、IPv6 | 任何模块语法细节。页内无语法手册链接 |
| Surge 官方手册（https://manual.nssurge.com/） | | 模块、脚本（7 种类型）、URL/Header/Body Rewrite、MITM、规则、DNS 的完整语义 | Shadowrocket 的行为。只能作“同源参考”，不能直接套用 |
| Loon 官方文档（https://nsloon.app/docs/） | | 插件、Script v2（Loon 3.5.1 build 983+）、Rewrite v2（build 978+）、Script API 的完整语义 | Shadowrocket / Surge 的行为 |
| Quantumult X 示例仓（https://github.com/crossutility/Quantumult-X） | | QX 的 `rewrite.md`、sample.conf、sample-*.js：`[rewrite_local]`、`[task_local]`、`$task/$prefs/$notify` 的权威示例 | 其他客户端的行为 |
| LOWERTOP/Shadowrocket-First、deezertidal/shadowrocket-rules、blackmatrix7/ios_rule_script | | Shadowrocket 模块的实际写法（.module/.sgmodule 各节、[Header Rewrite]、AND 复合规则、RULE-SET 引用） | 官方背书；个别仓库的写法可能是历史遗留或某版本特有 |
| Script-Hub README | （转换器作者自述） | 各客户端间哪些构造可映射、哪些会丢、Shadowrocket 不支持 Generic/Tile Script | 映射后的运行时行为；须实测 |
| MeowX Docs、Clash 兼容文档（app.meowx.net、clash.md） | （兼容实现方） | Surge/Loon 模块语义的第三方精确复述（含执行顺序、条数限制） | Shadowrocket 本身；只可作交叉验证 |
| shadowrocket5.com / shadow-roc-ket.com 等“Shadowrocket 帮助站” | | 仅可作“有人这么说”的线索 | 不可作为结论依据：站群式 SEO 内容，无作者、无版本、无可验证的测试方法。本文件凡引用此类来源均已标注 |

**核心方法论**：Shadowrocket 与 Surge 同源（`.sgmodule` 通用），但同源 ≠ 同行为。凡 Surge 手册有、Shadowrocket 无官方确认的语义，本文件一律标注为，并在检查清单中要求逐项实测。

---

## 5.6.1 模块文件与元数据

### Shadowrocket 接受的两种模块文件

| 文件 | 来源 | Shadowrocket 行为 |
|---|---|---|
| `.module` | Shadowrocket 原生模块格式 | 各节与 Surge 模块基本相同；社区模块多用此后缀 |
| `.sgmodule` | Surge 模块格式 | Shadowrocket 可直接安装（社区大量实证，如 Maasea、app2smile、Sub-Store 的 `.sgmodule` 在 Shadowrocket 上使用）。**“只改后缀就宣称兼容”是错的典型坑之首**：后缀只决定安装入口，不改变文件内的语法语义（见 5.6.7） |

### 元数据（，与 Surge 手册一致）

```
#!name=模块名
#!desc=模块描述
#!author=作者
#!icon=图标 URL
#!homepage=主页 URL
#!category=分类
#!system=ios # Surge 手册有此字段；Shadowrocket 是否识别未证实
#!arguments=policy:DIRECT,enable_mitm:true # Surge 参数表；见 5.6.2
#!requirement=CORE_VERSION>=20 # Surge 5.10+ 特性；Shadowrocket 无对应物
```

- `#!arguments` + `{{{name}}}` 占位符是 Surge 模块参数表机制（Surge 手册，Mac 5.5.0+）。Shadowrocket 社区模块普遍沿用同一写法且可工作（实证：大量 `.sgmodule` 在 Shadowrocket 上带参运行），但 Shadowrocket 是否支持参数表的全部语义（默认值、类型、查询字符串形式明确不支持）无官方确认。转换时：**只用 `name:default` + `{{{name}}}` 这一最小子集**，不用 `%PARAMETER%`、不用查询字符串形式。
- Loon 插件用 `[Argument]` 段（`input/select/switch`，类型化）+ `${name}` / 对象 `$argument`（Loon 官方）。这是与 Surge 参数表**完全不同的第二套机制**，转换时必须重写，不得字面搬运（见检查清单第 6 项）。
- QX 没有模块参数机制：参数靠脚本 URL 的 `#` hash 片段 + 脚本内读 `$environment.sourcePath` 自行解析（QX 示例仓）。转换时须把 hash 参数改写为 `argument=` 或 `{{{}}}`。

### 模块合并与优先级

| 维度 | Surge（手册） | Shadowrocket（） | Loon（） | QX |
|---|---|---|---|---|
| 模块 vs 主配置 | 模块是补丁，优先级高于主配置 | 同源，社区实践一致；无官方确认 | 插件条目追加到主配置并去重；主配置未列出的 General 项不经插件生效 | 配置文件分段合并，无模块概念；用 snippet 拼 |
| 模块内规则位置 | Rule/Script/URL Rewrite 等新行插到原内容**顶部** | 社区实践一致 | 同类追加 | 不适用 |
| 多模块顺序 | 列表顺序即优先级（手册未明说“顶部优先”，但“插到顶部”+列表顺序共同决定） | **无官方说法**。MeowX（第三方实现）明确“列表越上优先级越高”，Clash 文档亦同；Shadowrocket 上按此假设行事须实测验证 | 插件顺序即追加顺序 | snippet 顺序即生效顺序 |
| 不能做的事 | 不能改 `[Proxy]/[Proxy Group]` 内容；规则只能用主配置已有的策略，否则报 unknown policy；不能改 MITM 的 CA 证书 | 同源，推断相同 | 插件规则只能用 DIRECT / REJECT 家族 / PROXY 三种策略 | 不适用 |
| MITM 可改字段 | 仅 `hostname`、`client-source-address`、`skip-server-cert-verify`、`tcp-connection`、`h2` | 社区模块只改 `hostname`；其余字段在 Shadowrocket 上是否生效未证实 | `[MitM] hostname` | `[mitm] hostname` |

**实操结论**：Van 的仓库应把模块的启用顺序写进 README（核心去广告在上、场景增强在下、实验模块最下），并以“顶部优先”为假设做测试；一旦实测发现顺序相反，立即修正文档，不要争论“官方怎么说”——Shadowrocket 没有官方说法。

---

## 5.6.2 Rule（路由规则）

### Shadowrocket 支持的规则类型（App Store 功能清单 + 模块实证）

```
DOMAIN,example.com,PROXY # 精确域名
DOMAIN-SUFFIX,example.com,PROXY # 后缀匹配
DOMAIN-KEYWORD,example,PROXY # 关键字匹配
DOMAIN-SET,<url>,PROXY # 域名集合（远程或内联 [Ruleset *]）
RULE-SET,<url>,REJECT # 规则集（远程.list/.conf）
IP-CIDR,192.168.0.0/16,DIRECT # IPv4 段
IP-CIDR6,2400::/12,DIRECT # IPv6 段
GEOIP,CN,DIRECT # GeoIP 国家
USER-AGENT,AppName*,PROXY # User-Agent（Shadowrocket 支持；注意 mihomo 会静默跳过 USER-AGENT 行，那是另一客户端的坑，不要混淆）
FINAL,DIRECT # 兜底，必须在最后
AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP)),REJECT # 复合规则
```

- **执行顺序：自上而下，首条命中即停；`FINAL` 兜底。** 这是四客户端的共同语义（Surge/Loon 手册；Shadowrocket一致）。
- **复合规则**：`AND/OR/NOT` + `(PROTOCOL,UDP)` / `(DEST-PORT,443)` 是 Surge/Loon 的官方语法，Shadowrocket 社区配置普遍使用。**坑**：社区出现过 `DST-PORT` 写法（一次提交把 `DEST-PORT` 写成 `DST-PORT` 又改回），`DST-PORT` 不是标准写法，转换检查须 grep 拦截（见清单第 9 项）。
- **RULE-SET / DOMAIN-SET 的 URL 格式差异**：Surge 的规则集常用 `.conf`（Surge 语法），Shadowrocket 的用 `.list`（纯 `TYPE,VALUE` 行）。**只改后缀的坑**：把 Surge `.conf` 规则集 URL 原样填进 Shadowrocket 的 `RULE-SET`，若文件含 Surge 专属语法（如 `URL-REGEX`、策略组名），Shadowrocket 会整段或部分失效。转换时须确认规则集文件本身是 Shadowrocket 可读的 `.list` 形态（blackmatrix7 为 Shadowrocket 单独提供 `rule/Shadowrocket/.../*.list` 就是此原因）。
- **策略名必须是主配置已有的策略**：模块里写 `PROXY` 以外的策略组名（如 `AI-Auto`、`节点选择`），若 Van 的主配置没有该策略组，规则即失效（Surge 手册明确报 unknown policy；Shadowrocket 上表现为静默不命中，更难查）。Van 的仓库模块应只用 `DIRECT / REJECT / REJECT-NO-DROP / PROXY` 四种内置策略，或把策略组名参数化（`{{{policy}}}`）。

### 与 Loon / Surge / QX 的差异

| 规则能力 | Shadowrocket | Surge | Loon | QX |
|---|---|---|---|---|
| DOMAIN/DOMAIN-SUFFIX/DOMAIN-KEYWORD | 支持 | 支持 | 支持 | filter 段用 `host,DOMAIN-SUFFIX` 等价写法，语法不同 |
| RULE-SET / DOMAIN-SET | 支持（.list 为主） | 支持（.conf / domainset） | 支持 | 无等价物；用 filter list |
| URL-REGEX | Surge 规则可作 URL-REGEX；Shadowrocket 社区配置中罕见，**视为不支持** | 支持（作 URL 改写用） | 支持 | 无 |
| PROCESS-NAME | Mac 专属能力；Shadowrocket iOS 无此概念 | Surge Mac 支持 | 不支持 | 不支持 |
| GEOIP | 支持 | 支持 | 支持 | 支持（GeoIP 数据库） |
| AND/OR/NOT 复合 | 支持（社区实证） | 支持 | 支持 | 不支持同等复合语法 |

---

## 5.6.3 URL Rewrite、Header Rewrite、Body Rewrite、JQ

### URL Rewrite（实证 + Surge 手册作同源参考）

```
[URL Rewrite] # 大小写：社区同时出现 [URL Rewrite] 与 [Url Rewrite]，Shadowrocket 均接受（实证）
^https?://ad\.example\.com/ - reject
^https?://api\.example\.com/v1/splash - reject-dict
^https?://example\.com/old/(.*) https://example.com/new/$1 302
^https?://api\.example\.com/v1/feed https://api.example.com/v2/feed header # 透明改写（同 host）
```

| 类型 | 含义（Surge 手册；Shadowrocket 社区一致） |
|---|---|
| `reject` | 404 空 body（Surge）；Shadowrocket 同源推断 |
| `reject-200` | 200 空 body |
| `reject-img` / `reject-tinygif` | 200 + 1×1 图片 |
| `reject-dict` | 200 + `{}` |
| `reject-array` | 200 + `[]` |
| `302` / `307` | 重定向到替换 URL，`$1` 引用捕获组；只替换匹配到的部分，其余保留 |
| `header`（默认） | 透明改写，不通知客户端 |

- **只取首条匹配**：URL Rewrite 是“首条命中即停”，与 Rule 的逐行、Script 的多条运行都不同。同一 URL 有多条候选改写时，顺序即生死。
- **与 Loon 的差异**：Loon 传统 `[Rewrite]` 的词序是 `正则 类型 [目标]`（如 `^https://... reject-dict`），Surge/Shadowrocket 是 `正则 目标 类型`（如 `... - reject-dict`）。**只改后缀的坑之二**：把 Loon 插件的 Rewrite 行原样粘进 Shadowrocket 的 `[URL Rewrite]`，词序错误会导致整行被当作透明改写或直接失效。Loon 3.5.1+ 的新 Rewrite 语法（`request if... then...`）与两者都不同，须整段重写（见 5.6.7）。
- **与 QX 的差异**：QX 在 `[rewrite_local]` 用 `正则 url 302 目标` / `正则 url reject-200` / `正则 url script-response-body 脚本` 的一句话形态，`url` 关键字是 QX 的固定分隔符，Shadowrocket 没有这个关键字。

### Header Rewrite（实证）

```
[Header Rewrite]
^https?://api\.revenuecat\.com/.+/(receipts$|subscribers/?(.*?)*$) header-del x-revenuecat-etag
http-request ^https://spclient\.wg\.spotify\.com/.../customize$ header-del if-none-match
```

- Surge 手册将 `[Header Rewrite]` 列为模块可覆盖的段；Shadowrocket 社区大模块（如 All In One `.sgmodule`）实际使用，证明 Shadowrocket 接受该段。
- Loon 传统语法是同一 `[Rewrite]` 段内的 `header-del / header-add / header-replace / header-replace-regex`（Loon 官方）；Loon v2 是 `request.header.set/del` 动作。转换时须按目标段重组，不得跨段粘贴。

### Body Rewrite 与 JQ（**证据冲突，须单列**）

- Surge：有独立的 `[Body Rewrite]` 段，支持正则替换对与 `http-request-jq / http-response-jq`（jq 程序只取首个输出替换 body；另有 `jq-path` 外置 jq 文件）。
- Loon：传统 `[Rewrite]` 有 `response-body-json-jq 'del(.data.ad)'`；v2 有 `response.json.replace("data.vip", true)` 等 JSON 动作。
- Shadowrocket：**没有官方确认**。Script-Hub README 称“Surge/Shadowrocket 支持 Loon Rewrite Action 的 `response.json.*`……JSON 映射为 Body Rewrite 的 jq”，这是转换器作者的说法（），但本调研未找到 Shadowrocket 官方或可验证的社区实测证明 Shadowrocket 原生支持 `[Body Rewrite]` / jq。
- **本调研的定论**：在 Van 的仓库里，**一律用 JavaScript 脚本做 JSON 改写，不用 `[Body Rewrite]` / jq**。理由：脚本路径在四客户端上都有等价物，可审计、可单测；Body Rewrite 一旦在 Shadowrocket 上不被识别，就是静默失效（JSON 原样放过，广告复活），而脚本失效至少会在日志里留下超时/异常痕迹。若日后在真机上证实 Shadowrocket 支持 `[Body Rewrite]`，再由任务书下一阶段评估是否引入。

---

## 5.6.4 Script（请求/响应脚本）

### 声明语法对照（核心表）

| 客户端 | http-response 声明示例 | 说明 |
|---|---|---|
| **Shadowrocket**（） | `名 = type=http-response,pattern=^https://api\.example\.com/,requires-body=1,max-size=-1,binary-body-mode=1,script-path=https://...,argument=...,timeout=20` | Surge 形态；`name =` 前置命名 |
| **Surge**（） | 同上（`name = type=...,pattern=...,script-path=...`） | 7 种类型；见下 |
| **Loon 传统**（legacy） | `http-response ^https://api\.example\.com/ script-path=https://...,requires-body=true,binary-body-mode=false,timeout=10,tag=名` | 类型前置、无 `name =`、布尔用 `true/false` |
| **Loon v2**（3.5.1 build 983+） | `response if ${url} ~= /^https:\/\/api\.example\.com/ && ${response.status} == 200 then script("resp.js") with requires_body=true, tag="名"` | 全新条件表达式；`script(...)` + `with` 子句；蛇形小写字段名 |
| **QX**（示例仓） | `^https://api\.example\.com/ url script-response-body https://.../script.js`（写在 `[rewrite_local]`） | 无 `[Script]` 段；`url` 为固定关键字；分 `script-request-header` / `script-request-body` / `script-response-header` / `script-response-body` / `script-echo-response` |

### 参数语义（Surge 手册，Shadowrocket 社区实证一致）

| 参数 | 含义 | 坑 |
|---|---|---|
| `type` | `http-request` / `http-response`（另见 5.6.5 的 cron/generic/event/dns/rule） | 缺省在 Surge 里默认 `generic`；Shadowrocket 上缺省行为未证实——**转换时永远显式写 `type`** |
| `pattern` | 匹配完整请求 URL 的正则 | Loon v2 不用 `pattern`，用 `${url} ~= /.../` 条件；QX 把正则放在行首。三种位置不可互换 |
| `requires-body` | `1`/`true`：整条 body 缓冲后交给脚本；缺省 `false` 时脚本只在 header 到达时运行、不能返回 body | 不需要 body 时不要开：整条 body 进内存，费内存且扩大隐私暴露面 |
| `binary-body-mode` | `1`/`true`：body 以 `Uint8Array` 而非 UTF-8 字符串交给脚本，可返回 `Uint8Array` | **≠ `requires-body`**（Loon v2 文档与 Script-Hub 均明确）。只开 `binary-body-mode` 不开 `requires-body`，脚本拿不到 body。B 站 gRPC、YouTube protobuf 必须两者同开 |
| `max-size` | 允许缓冲的最大 body（字节）；Surge 默认 iOS 1 MB / Mac 10 MB；`-1` 为不限（请求体仍有 32 MB 硬上限） | 超限时 Surge 对响应是 passthrough（跳过脚本）、对请求是断开连接。Shadowrocket 的默认值与超限行为**未证实**；社区模块惯用 `max-size=-1` 规避，但大 body 会吃内存，须逐脚本评估 |
| `timeout` | 秒；Surge 默认 5；超时未 `$done()` 则会话终止并记超时警告 | 社区模块常用 10–20；Van 的脚本超时建议显式写，不依赖默认值 |
| `argument` | 任意字符串，脚本内读 `$argument` | Surge 用 `argument=...`；Loon v2 的 `script(path, "字符串")` 第二参数或 `{${a}, ${b}}` 对象；QX 用 URL `#` hash。三种形态互不兼容 |
| `script-path` | 本地相对路径或 `https://` URL；App 下载并缓存 | 远程脚本即远程代码：Van 的仓库应只引用自己仓库的 raw 链接，审计后冻结版本（不要用 `master` 浮动引用） |
| `engine` | Surge：`auto/jsc/webview`，默认 `auto` | Shadowrocket 是否支持 `engine` 参数未证实；Maasea 的 YouTube request 脚本曾用 `engine={{{scriptExecutionEngine}}}` 占位——说明上游也把它当可变参数处理，转换时须确认目标值 |

### JavaScript API 对照（脚本内全局量）

| API | Surge（） | Loon（Script API） | Shadowrocket | QX（示例） |
|---|---|---|---|---|
| 请求/响应 | `$request`（url/method/headers/body）、`$response`（status/statusCode/headers/body） | 同 Surge（`$response.status` 为 Number） | 同 Surge（社区实证，Maasea 脚本在用） | `$request`（scheme/method/url/path/headers/body）、`$response`（statusCode/headers/body） |
| 完成 | `$done({url/headers/body})`（请求）；`$done({status/headers/body})`（响应）；`$done({abort:true})` 中断；`$done({response:{...}})` 由请求脚本直接造响应 | 同 Surge；`$done()` 只能调一次 | 同 Surge | `$done(body)` / `$done({bodyBytes})`；签名不同 |
| 参数 | `$argument`（字符串） | `$argument`（字符串；v2 插件对象参数时为 Object） | 同 Surge | 无 `$argument`；用 `$environment.sourcePath` 解析 `#` 参数 |
| 持久化 | `$persistentStore.read/write`（值上限 iOS 4 MB / Mac 32 MB；缺省 key 为脚本名） | 同 Surge（缺省 key 为 `$script.name`） | 同 Surge | `$prefs.valueForKey/setValueForKey/removeValueForKey/removeAllValues` |
| 发请求 | `$httpClient.get/post/put/delete/head/options/patch`（回调式；每脚本最多 64 并发；iOS body 上限 32 MB / Mac 256 MB） | 同 Surge | 同 Surge | `$task.fetch`（Promise 式） |
| 通知 | `$notification.post(title, subtitle, body)` | 同 Surge | 同 Surge | `$notify(title, subtitle, message)`（函数式） |
| 环境 | `$environment`、`$script`（name/startTime/type/binaryBodyMode）、`$network` | `$loon`（字符串版本号）、`$script`、`$environment`（params） | `$environment` 等同 Surge | `$environment.sourcePath`、`$task` |
| 控制本 App | `$surge`（切策略组等）、`$httpAPI`（调 Surge 自身 HTTP API） | `$config.getConfig()` 等 | **无等价物**（不要移植 `$surge` 调用） | `$configuration.sendMessage()` |
| 工具 | `$utils`（Surge 有；Loon 仅 `ungzip` 等部分） | 部分 `$utils` | 未证实 | 无 |

**跨平台写作铁律**：脚本内只能用 `$request/$response/$done/$argument/$persistentStore/$httpClient/$notification/console/setTimeout` 这一最小交集；凡用到 `$task/$prefs/$notify/$surge/$httpAPI/$loon/$config` 的分支，必须用 `typeof X!== "undefined"` 做特性检测（如 Env.js / @nsnanocat/util 的做法），或在转换时整段删掉。Van 的自写脚本应以 Surge API 为基准写（因 Shadowrocket 与之同源），再经检查清单验证。

### 请求体与响应体限制

- **不缓冲则不改 body**：`requires-body` 未开时，脚本在 header 阶段运行，返回的 `body` 字段会被忽略（Surge 手册）。这是“脚本跑了但广告还在”的常见原因之首。
- **超大 body 的静默跳过**：Surge 超 `max-size` 的响应走 passthrough（脚本被跳过并在请求记录里备注）；Shadowrocket 的超限行为未证实，社区用 `max-size=-1` 绕过——但 `-1` 不等于无限（Surge 请求体硬上限 32 MB），且整条 body 进内存有 OOM 风险（Surge 手册明确警告 iOS Network Extension 内存有限）。Van 的脚本：视频流、大文件接口一律不挂 `requires-body`；只对 JSON/protobuf 小接口开。
- **压缩**：`requires-body` 交给脚本的是解压后的 body；脚本改完后由客户端重新处理 `Content-Encoding` 与长度（MeowX 文档有此说明；Surge 手册同义）。脚本内不要手动处理 gzip。

---

## 5.6.5 Cron / Event / Generic / DNS / Rule 脚本：Shadowrocket 支持边界

| 脚本类型 | Surge（7 种） | Loon（） | QX（） | **Shadowrocket** |
|---|---|---|---|---|
| http-request / http-response | 支持 | 支持（传统 + v2） | 支持（rewrite_local） | **支持** |
| cron | `type=cron,cronexp="..."` | `cron "..." then script(...)`；5/6 字段 | `[task_local]` 5/6 字段 cron | **可能支持，低可信度**：多个“Shadowrocket 帮助站”称支持 `cron "..." script-path=...`，但这些站为站群式 SEO 内容（无作者、无版本、无测试方法），不可作结论依据。**本调研定为**，在真机验证前不得把 cron 写进交付模块 |
| event（network-changed 等） | `type=event,event-name=network-changed` | `network-changed then script(...)` | `event-network` / `event-interaction`（task_local） | **无可信证据支持**。Script-Hub 称 `network-changed` 可映射为 Surge/Shadowrocket 的 `event-name=network-changed`，但这只是转换器的映射声明，未见 Shadowrocket 运行实证 |
| generic（手动/面板触发） | `type=generic`（默认类型；长按/Shortcuts/HTTP API/Panel 触发） | `generic then script(...)`（手动运行，可接节点/策略组上下文） | 无等价物（用 task + UIAction 近似） | **不支持**：Script-Hub README 明确“Shadowrocket 不支持 Generic/Tile Script”。Sub-Store 的 `flow-info` 通用脚本因此无法平移 |
| dns | `type=dns` | 有 DNS 脚本（Script API 含 `$dns.query`） | 有 `sample-dns-api.js` | **无可信证据支持** |
| rule | `type=rule`（规则匹配时触发） | 无独立 rule 类型（用条件脚本近似） | 无 | **无可信证据支持** |
| panel（信息面板） | `[Panel]` + generic 脚本 | 无（用 generic 脚本） | 无 | **不支持**（与 generic 同理） |

**结论**：Van 的仓库 v1 只交付 `http-request` / `http-response` 两种脚本；cron/event/dns/rule/generic 一律不写进模块，待真机实测后再议。任何上游模块含这些类型时，转换检查清单第 5 项要求整段剥离并记录，不得静默保留。

---

## 5.6.6 Host、MITM

### Host（本地 DNS 映射）

```
[Host]
localhost = 127.0.0.1
sub.store = 127.0.0.1 # Sub-Store 官方建议的防泄漏写法
example.com = 1.2.3.4
```

- App Store功能清单明确有“Local DNS Mapping”。
- Surge 手册将 `[Host]` 列为模块可覆盖的段（新行插到顶部）；Loon 插件亦有 `[Host]` 段（Loon 官方）。Shadowrocket 主配置有 `[Host]` 段（社区配置实证，如 Complete.conf 末尾 `[Host], localhost = 127.0.0.1`）。
- **注意**：`[Host]` 只支持“单个域名 → 单个 IP”，不支持通配符段与多 IP（GetSomeFries 的 DNS stoverride 注释亦有此说明）。需要通配或分流解析时用 Rule/DNS，不要硬塞进 Host。

### MITM

```
[MITM]
hostname = %APPEND% *.googlevideo.com, youtubei.googleapis.com, -redirector*.googlevideo.com
enable = true
```

| 要点 | 说明与证据 |
|---|---|
| 前置条件 | CA 证书必须已安装并在系统设置中信任；否则 hostname 写得再全也不会解密。Van 的 Mac/iPhone 上证书状态须在实测前确认 |
| `%APPEND%` / `%INSERT%` | Surge 手册的模块操作符：`%APPEND%` 追加、`%INSERT%` 插到前面。**坑**：不写 `%APPEND%` 即覆盖主配置的 hostname 列表——上游模块漏写 `%APPEND%` 会导致用户原有 MITM 域名丢失。Van 的模块一律写 `%APPEND%` |
| `-` 前缀排除 | Surge 手册示例用 `-*.apple.com` 排除；Shadowrocket 社区模块同样使用（如 `-redirector*.googlevideo.com`）。`*` 通配符支持 |
| `hostname = *` | Surge 手册有此示例但强烈不建议；Van 的仓库**禁用**全量 MITM，只列实测必需的域名 |
| MITM over HTTP/2 | Surge 有 `[MITM] h2` 与 `auto-quic-block`（iOS 5.8.0+ / Mac 5.4.0+）；Shadowrocket 无对应开关，改用“封 UDP 443 逼回 TCP”（见 5.6.8）实现等价效果。B 站、YouTube 的 gRPC 走 HTTP/2，须同时满足：hostname 在列 + QUIC 已封，否则脚本不触发 |
| hostname 缺失的静默失效 | HTTPS 请求若 hostname 不在 MITM 列表，脚本与改写对它完全不可见，且**不报错**。这是转换后“模块装了没效果”的第一排查项 |
| 证书校验 | Surge 模块只能改 `skip-server-cert-verify` 等字段，不能换 CA（手册）；Shadowrocket 同源推断。不要在模块里放 `ca-p12` / `ca-passphrase`（MeowX 兼容表明确忽略这两项） |

---

## 5.6.7 “只改后缀就宣称兼容”是错的：典型坑总汇

| # | 坑 | 错在哪 | 后果 |
|---|---|---|---|
| 1 | `.sgmodule` 改名 `.module` 即宣称 Shadowrocket 兼容 | 后缀只决定安装入口；文件内的 `[Script]` 行格式、参数名、API 调用一点没变 | 装得上、跑不起来，或部分静默失效 |
| 2 | QX `[rewrite_local]` 行原样粘进 `[Script]` | QX 是 `正则 url script-response-body 脚本` 一句话；Surge/Shadowrocket 是 `名 = type=...,pattern=...,script-path=...` 键值对 | 整行无法解析，脚本不加载 |
| 3 | Loon 传统 `http-response 正则 script-path=...` 原样粘进 Surge/Shadowrocket `[Script]` | Loon 是类型前置、无 `name =`；Surge/Shadowrocket 要求 `name = type=...` | 同上 |
| 4 | Loon v2 `response if... then script(...)` 原样粘进 | v2 是条件表达式 + `with` 子句，Surge/Shadowrocket 无此语法 | 同上 |
| 5 | Loon `[Rewrite]` 的 `正则 类型 目标` 词序粘进 `[URL Rewrite]` | Surge/Shadowrocket 是 `正则 目标 类型` | 改写方向错乱或变透明改写 |
| 6 | `reject` 语义照搬 | Surge URL Rewrite 的 `reject` = 404 空 body；Loon 的 `reject` = 直接断开连接；QX 的 `reject` 又是一种 | 同一规则在不同客户端上对 App 的表现不同（重试/报错/空白），须按目标客户端重测 |
| 7 | `binary-body-mode=1` 但不写 `requires-body=1` | 两者是独立开关（Loon v2 文档、Script-Hub 均明确） | 脚本拿不到 body，protobuf/JSON 改写全部落空，且无报错 |
| 8 | 漏写 `%APPEND%` | 不写即覆盖主配置 hostname 列表 | 用户原有 MITM 域名丢失，其他模块集体失效 |
| 9 | `DEST-PORT` 写成 `DST-PORT` | 社区出现过的笔误，非标准字段 | 复合规则整行失效，QUIC 封禁落空 |
| 10 | Surge `[Panel]` / `type=generic` / `type=event` / `type=dns` / `type=rule` 照搬 | Shadowrocket 不支持 Generic/Tile/Panel（Script-Hub 明确），其余无可信证据 | 静默失效；Sub-Store flow-info 即属此类 |
| 11 | Loon `[Argument]` 对象 `$argument` 照搬 | Surge/Shadowrocket 的 `$argument` 是字符串；Loon v2 的 `{${a}, ${b}}` 对象只在 Loon 插件内有效 | 脚本读到字符串却按对象解析，`JSON.parse` 报错或取到 `undefined` |
| 12 | QX `$task.fetch / $prefs / $notify` 照搬 | Shadowrocket 脚本内无这些全局量 | 运行时 `ReferenceError`，脚本中断 |
| 13 | Surge `$surge / $httpAPI` 照搬 | Shadowrocket 无此控制接口 | 同上 |
| 14 | RULE-SET URL 照搬 Surge `.conf` | Surge 规则集含 Surge 专属语法；Shadowrocket 要 `.list` 形态 | 规则集整段失效或部分失效 |
| 15 | 策略组名照搬（如 `节点选择`、`AI-Auto`） | 模块不能定义新策略；主配置无此策略组即 unknown policy | 规则静默不命中 |
| 16 | `max-size` 默认值照搬 | Surge 默认 iOS 1 MB / Mac 10 MB；Shadowrocket 默认值未证实 | 大 body 被 passthrough 或 OOM，二者都难排查 |
| 17 | Loon v2 的“至多一个响应脚本”假设带到 Shadowrocket | Loon v2 明确每请求至多选一个 Request/Response 脚本；Surge/Shadowrocket 系是“所有匹配脚本按序运行”（MeowX 文档） | 多脚本叠加时执行次数与顺序假设全错 |
| 18 | `#!system` / `#!requirement` 照搬 | Surge 专属元数据；Shadowrocket 是否识别未证实 | 平台限制不生效，模块在不应启用的平台上被启用 |

---

## 5.6.8 从 Loon / Surge 插件转换到 Shadowrocket 模块的检查清单

> 使用方法：每引进一个上游模块，逐项打勾并留记录；任一项答“否”即不得合入，须先修好或在模块注释中写明降级。清单本身不产生代码。

### A. 文件与元数据

- [] 1. 确认源文件类型：Surge `.sgmodule` / Loon `.plugin`（传统或 v2）/ QX `.conf/.snippet` / Shadowrocket `.module`，并记录来源 URL 与提交 hash（不要只记“最新版”）。
- [] 2. `#!name / #!desc / #!author / #!homepage` 已补全；删除与 Van 仓库无关的推广、打赏、Telegram 群组链接。
- [] 3. 删除 `#!system` / `#!requirement`，或经实测确认 Shadowrocket 识别后再保留；不得假设其生效。
- [] 4. 确认许可证允许独立重写与再分发（Apache-2.0 / GPL-3.0 / AGPL-3.0 的处理见 §5.5.7）；在文件头写明原作者、上游 URL、许可证。

### B. 脚本类型与触发器

- [] 5. 逐行检查 `[Script]`：只保留 `type=http-request` / `type=http-response`；`cron / event / generic / dns / rule` 类型整段剥离并在转换记录中注明，不得静默保留。
- [] 6. 参数形态已转换：Surge `name = type=...,pattern=...,script-path=...,argument=...`；Loon 传统 `http-response 正则 script-path=...` 已改写为 Surge 形态；Loon v2 `script(...) with...` 已改写为 Surge 形态；QX `url script-*-body` 已改写为 Surge 形态。
- [] 7. Loon `[Argument]`（`input/select/switch`）已改写为 Surge `#!arguments` + `{{{name}}}`，或降级为固定值；Loon v2 的对象 `$argument`（`{${a}, ${b}}`）已改写为字符串 `$argument` 并同步改脚本内的解析代码。
- [] 8. QX 的 URL `#` hash 参数已改写为 `argument=` 或 `{{{}}}`，脚本内 `$environment.sourcePath` 解析已删除。

### C. 规则与改写

- [] 9. 复合规则字段名已校验：`DEST-PORT`（非 `DST-PORT`）、`PROTOCOL,UDP`；QUIC 封禁行确认为 `AND,((PROTOCOL,UDP),(DEST-PORT,443)),REJECT-NO-DROP`（REJECT-NO-DROP 而非 REJECT，令客户端快速回退 TCP）。
- [] 10. `[Rule]` 的策略只用 `DIRECT / REJECT / REJECT-NO-DROP / PROXY`，或已确认 Van 主配置存在该策略组；否则参数化为 `{{{policy}}}`。
- [] 11. `RULE-SET / DOMAIN-SET` 的 URL 指向 Shadowrocket 可读的 `.list` 文件；Surge `.conf` 规则集已确认内容无 Surge 专属语法，或已替换为 Shadowrocket 版。
- [] 12. `[URL Rewrite]` 词序已按 Surge/Shadowrocket（`正则 目标 类型`）重排；Loon 词序（`正则 类型 目标`）与 QX 词序（`正则 url 类型 目标`）已纠正；`reject` 系列的语义已按 Shadowrocket 重测。
- [] 13. `[Header Rewrite]` 的动作词（`header-del/add/replace/replace-regex`）已按目标段重组；Loon v2 的 `request.header.set/del` 已转换。
- [] 14. `[Body Rewrite]` / jq 一律不用，JSON 改写已改由 JavaScript 脚本实现（见 5.6.3 定论）；若上游用了 jq，先记录、后重写，不得直搬。

### D. 脚本参数与 API

- [] 15. 每条脚本行显式写 `type`；`requires-body` 与 `binary-body-mode` 成对检查：要 body 则两者同开（protobuf/gRPC），只要 header 则两者都不开。
- [] 16. `max-size` 已显式设置（小 JSON 接口给具体字节数；protobuf 接口用 `max-size=-1` 并注明内存风险）；未写 `max-size` 的行不得合入。
- [] 17. `timeout` 已显式设置（建议 10–20 秒），不依赖默认值。
- [] 18. 脚本内全局量已审计：只允许 `$request/$response/$done/$argument/$persistentStore/$httpClient/$notification/console/setTimeout`；`$task/$prefs/$notify/$surge/$httpAPI/$loon/$config/$configuration` 已全部删除或包在 `typeof` 特性检测里。
- [] 19. `$persistentStore` 的 key 已显式指定（不用缺省的脚本名 key，避免改名后配置丢失）；存储值确认为字符串。
- [] 20. `script-path` 只指向 Van 自己仓库的 raw 链接（冻结到具体 commit，不用 `master`/`main` 浮动引用）；远程脚本内容已逐行审计，无外发数据、无凭证读取、无非目标域名请求。

### E. MITM 与 Host

- [] 21. `[MITM] hostname` 每行以 `%APPEND%` 开头；无全量 `*`；`-` 排除项已核对；域名清单与 `[Script]` 的 `pattern` 逐一对齐（pattern 里的域名必须在 hostname 内，否则 HTTPS 脚本永不触发）。
- [] 22. HTTP/2 服务（YouTube、B 站 gRPC）已确认 QUIC 封禁行启用，否则脚本不触发。
- [] 23. `[Host]` 只用于单域名→单 IP；通配与分流需求已改用 Rule/DNS。
- [] 24. CA 证书已在 Van 的 iPhone/Mac 上安装并信任；`ca-p12` / `ca-passphrase` / `skip-server-cert-verify` 未写进模块。

### F. 执行顺序与实测

- [] 25. 多脚本同 URL 时，已确认 Shadowrocket 的执行顺序假设（所有匹配脚本按模块列表顺序运行）并在真机上验证；Loon v2 的“首个匹配唯一”假设已废弃。
- [] 26. URL Rewrite 的“首条命中即停”已核对顺序；Rule 的“首条命中即停”与 `FINAL` 位置已核对。
- [] 27. 真机实测清单：开/关模块各一次；命中 URL 与不应命中 URL 各测一次；HTTP 与 HTTPS 各测一次；QUIC 封禁开/关各测一次；重启 Shadowrocket 后复测一次（脚本缓存与 MITM 生效均可能滞后）。
- [] 28. 转换记录已写入模块文件头注释：来源 URL、来源提交、上游许可证、剥离项（如 generic/cron/Panel）、已知降级（如“Body Rewrite 改脚本实现”）。

---

## 5.6.9 Shadowrocket 兼容性对照总表

| 机制 | Shadowrocket | Surge | Loon | Quantumult X |
|---|---|---|---|---|
| 模块文件 | `.module` / `.sgmodule` | `.sgmodule` | `.plugin` / `.lpx` | 无模块；`.snippet` / `.conf` |
| 官方语法手册 | **无** | 有（manual.nssurge.com） | 有（nsloon.app/docs） | 有示例仓（crossutility/Quantumult-X） |
| 参数表 | `#!arguments` + `{{{}}}` | `#!arguments` + `{{{}}}` | `[Argument]` + `${}` / 对象 `$argument` | 无；URL `#` hash + `$environment.sourcePath` |
| Rule 核心类型 | DOMAIN/SUFFIX/KEYWORD、IP-CIDR(6)、GEOIP、RULE-SET、DOMAIN-SET、FINAL、AND/OR/NOT | 同左 + URL-REGEX、PROCESS-NAME（Mac） | 同 Surge 大部 | filter 段，语法不同 |
| URL Rewrite | 支持（`正则 目标 类型`） | 支持 | `[Rewrite]`（`正则 类型 目标`）+ v2 表达式 | `[rewrite_local]`（`正则 url 类型 目标`） |
| Header Rewrite | 支持 | 支持 | 同 `[Rewrite]` 段内动作 | `script-request-header` 等 |
| Body Rewrite / JQ | **未证实，仓库内禁用**（见 5.6.3） | 支持 `[Body Rewrite]` + jq | 支持 `response-body-json-jq` / v2 JSON 动作 | 无等价物；用脚本 |
| Script http-request/response | 支持（Surge 形态） | 支持 | 支持（传统 + v2） | 支持（`script-request-header/body` 等） |
| Script cron | **待实测**（低可信度来源称支持） | 支持 | 支持 | `[task_local]` |
| Script event / generic / dns / rule | generic **不支持**（Script-Hub）；其余待实测 | 全部支持 | event/generic 支持；dns 支持 | event-network/interaction 支持；无 generic/dns/rule |
| Script API 主流 | `$request/$response/$done/$argument/$persistentStore/$httpClient/$notification` | 同左 + `$surge/$httpAPI` | 同左 + `$loon/$config/$dns` | `$task.fetch/$prefs/$notify/$environment` |
| requires-body / binary-body-mode | 支持；两者独立 | 支持；两者独立 | 支持；两者独立 | body 靠 `script-*-body` 类型区分；另有 `sample-bytes-rewrite.js` |
| max-size | 支持（社区惯用 `-1`）；默认值未证实 | 默认 iOS 1 MB / Mac 10 MB；`-1` 不限（请求体硬上限 32 MB） | 未单独核查默认值 | 未单独核查 |
| Host | 支持（单域名→单 IP） | 支持 | 支持 | 有 host 相关配置，形态不同 |
| MITM hostname | `%APPEND%` + `-` 排除 + `*` 通配 | 同左；仅 5 个字段可由模块改 | `hostname =`（无 `%APPEND%` 要求） | `hostname =` |
| MITM over HTTP/2 | 无开关；用封 UDP 443 逼回 TCP | `h2` + `auto-quic-block` | 规则封 UDP 443 | filter 可作用于 UDP |
| QUIC/HTTP3 | 须 `AND,((PROTOCOL,UDP),(DEST-PORT,443)),REJECT-NO-DROP` | `auto-quic-block` 或同规则 | 同规则 | UDP filter |
| DNS | `[General] dns-server`（DoH/DoT/DoQ，App Store 官方功能）；`fallback-dns-server`、`dns-direct-system` | `[DNS] server` + `for-domains`、`always-real-ip` | `dns-server` + `real-ip` | 自定义 DNS 端口/IPv6 |
| HTTPDNS 绕过 | 须用规则集封禁 HTTPDNS 域名/IP（GetSomeFries 做法） | 同理 | 同理 | 同理 |
| Panel / Tile | 不支持 | `[Panel]` + generic 脚本 | generic 脚本 | 无 |
| 模块优先级 | 列表顺序（假设，待实测） | 模块 > 主配置；新行插顶部 | 追加并去重 | snippet 顺序 |

---

## 附录 A：来源 URL 清单（核查日期 2026-12-10）

### §5.5 上游项目

- https://github.com/VirgilClyne （作者主页：三大项目、支持度自评表、GetSomeFries 四类增强）
- https://github.com/NSRingo/iRingo （iRingo 主仓；子仓 WeatherKit / Location / MapKit / TVKit / News / BoxJs 各为 Apache-2.0）
- https://github.com/VirgilClyne/GetSomeFries （GPL-3.0，约 1,543 stars，最后推送约 2026-11-12）
- https://github.com/BiliUniverse （**404**，2026-12-10 实测；正确组织见下）
- https://github.com/Biliverse （哔哩万象正确组织；子仓 ADBlock / Enhanced / Redirect / Global / Roaming / BoxJs）
- https://github.com/Biliverse/Universe （Apache-2.0，约 1,223 stars，最后推送 2026-10-17）
- https://github.com/Biliverse/ADBlock （Apache-2.0，147 stars，2026-10-17 更新；commit 1e3e14f 为请求体改请求头的修复）
- https://github.com/DualSubs （组织页；Universal 1,410 stars、Apache-2.0、2026-11-03 更新）
- https://github.com/Script-Hub-Org/Script-Hub （GPL-3.0，3,898 stars，965 commits，2026-12-03 更新；README 含 Loon v2 转换与不兼容项说明）
- https://github.com/sub-store-org/Sub-Store （AGPL-3.0，11,072 stars，1,729 commits，v2.44.45 发布于 2026-12-08；README 含 sub.store 域名安全警告）
- https://github.com/chavyleung/scripts （GPL-3.0，5,529 stars，1,249 commits，最后更新 2026-10-22；BoxJs 与 Env.js 说明）

### §5.6 客户端规范

- https://apps.apple.com/us/app/shadowrocket/id932747118 （Shadowrocket App Store 页：$2.99，v2.2.93，功能清单；无语法手册）
- https://manual.nssurge.com/profile/module.html （Surge 模块：补丁语义、%APPEND%/%INSERT%、参数表、#!requirement）
- https://manual.nssurge.com/scripting/overview.html （Surge 脚本总览：7 种类型、通用参数）
- https://manual.nssurge.com/scripting/http-request.html （Surge http-request：requires-body、max-size、binary-body-mode、$done）
- https://manual.nssurge.com/scripting/http-response.html （Surge http-response）
- https://manual.nssurge.com/scripting/api.html （Surge JS API：$httpClient、$persistentStore、$surge、$httpAPI）
- https://nsloon.app/docs/ （Loon 文档站入口）
- https://nsloon.app/en/docs/Script/script_v2/ （Loon Script v2：Loon 3.5.1 build 983+，request/response/cron/network-changed/generic，requires_body 与 binary_body_mode 独立，至多一个请求/响应脚本）
- https://nsloon.app/en/docs/Script/ （Loon 传统 Scriptlegacy：http-request/http-response/cron/generic）
- https://nsloon.app/en/docs/Rewrite/rewrite_v2/ （Loon Rewrite v2：Loon 3.5.1 build 978+）
- https://nsloon.app/en/docs/Rewrite/ （Loon 传统 Rewritelegacy：reject/reject-200/reject-img/reject-dict/reject-array、header/body 动作）
- https://nsloon.app/en/docs/Plugin/ （Loon 插件：[Argument]、插件规则仅 DIRECT/REJECT/PROXY）
- https://nsloon.app/en/docs/Script/script_api/ （Loon Script API：$persistentStore、$httpClient、$notification、$config、$dns）
- https://github.com/crossutility/Quantumult-X （QX 示例仓：rewrite.md、sample.conf、sample-task.js、sample-bytes-rewrite.js、$task/$prefs/$notify）
- https://raw.githubusercontent.com/crossutility/Quantumult-X/master/sample.conf （QX sample.conf：[task_local]、event-network/interaction、$prefs 说明）

### §5.6 社区交叉证据（非官方，仅作佐证与待实测线索）

- https://github.com/LOWERTOP/Shadowrocket-First （Shadowrocket 社区配置与模块开发指南）
- https://github.com/blackmatrix7/ios_rule_script （四客户端对照：Surge/Loon/QX/Stash 的脚本声明对照表；Shadowrocket 专用.list 规则集）
- https://github.com/deezertidal/shadowrocket-rules （.module/.sgmodule 文件格式说明）
- https://app.meowx.net/mitm/modules/ （MeowX 模块兼容表：列表顺序即优先级、cron/event/generic 不支持、Body Rewrite jq 支持）
- https://app.meowx.net/mitm/scripts/ （MeowX 脚本说明：所有匹配脚本按序运行）
- https://app.meowx.net/mitm/body-rewrite/ （MeowX Body Rewrite：缓冲、解压、jq 限制）
- https://www.clash.md/guide/compatibility （Clash 兼容文档：.sgmodule/.module 的识别与生效段）
- https://rocket-help.com/en/blog/articles/shadowrocket-custom-modules-advanced-2026.html （Shadowrocket 模块社区指南：各节作用与检查点）
- https://raw.githubusercontent.com/dler-io/Rules/main/Shadowrocket/Complete.conf （Shadowrocket 完整配置实证：[General] DNS 选项、AND 复合规则、QUIC 封禁注释行）
- https://github.com/Eugene-Prime/YouTube-subtitle （DualSubs 修复版 README：Shadowrocket 产物标注“未测试”）

## 附录 B：未决事项（交给任务书下一阶段，不在本调研中擅自定论）

1. Shadowrocket 的 cron / event / dns / rule 脚本是否真实支持——须真机实测（§5.6.5）。
2. Shadowrocket 是否支持 `[Body Rewrite]` / jq——Script-Hub 与“无官方确认”冲突，须真机实测（§5.6.3）。
3. Shadowrocket 多模块的合并顺序与“列表越上越优先”假设——须真机实测（§5.6.1）。
4. Shadowrocket 的 `max-size` 默认值与超限行为——须真机实测（§5.6.4）。
5. Van 的仓库统一许可证选择（Apache-2.0 / GPL-3.0 / 其他）——须 Van 本人定；定之前不并入任何 GPL/AGPL 代码，只做参考重写（§5.5.7）。
6. Van 是否用 B 站 App、是否需要 DualSubs 字幕、是否需要 Sub-Store 管订阅——须 Van 本人确认使用频率后再排引进优先级（§5.5.2 / §5.5.3 / §5.5.5）。
7. Biliverse 组织更名（BiliUniverse → Biliverse）的时间与旧链接有效期——引用旧链接前逐条验证（§5.5.2）。
