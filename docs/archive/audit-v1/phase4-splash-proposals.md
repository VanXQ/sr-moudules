# Phase 4 开屏专项筛选提案

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第四阶段第 2 项（只出方案与输入文件，不改生成物）
- 方法论：osuphi 筛选方法论（research/adrules.md §5.2–6：只收精确开屏端点、保护正常请求、覆盖清单、测试验证）；源为 fmz200/wool_scripts（Sources.json 所 pin commit `3e778e676b8850862f4dd6501f0931e2ab3dc5b5`）与 osuphi/StartupAds（pin commit `85ce016b6ad54663018efe1b54b7bd66c93808ca`）。
- 许可证口径：fmz200 与 osuphi 均为 GPL-3.0，**规则文本不得原样并入 MIT 仓库**。本文是提案清单：P5 实施时须以 App 可观测流量独立验证端点后，用自有表述写入；其中仅有的 2 条 Rule 提案（微博）是主机名＋短模式的事实性内容，仍须抓包验证后采纳，不直接复制 GPL 文件文本。
- 核心结论先行：**11 个 App 中，fmz200/osuphi 的开屏规则在当前模块中已基本全覆盖，仅微博 2 条 Rule 为净新增提案**。其余 App 均为「已覆盖 0 新增」或「源库本身无规则」。这不是筛选漏做——当前模块的开屏规则本就大量源自 adultramax 对 fmz200 的吸收，差集复核证实了这一点。

## 0. 源库快照

| 源 | pin commit | 规模 | 开屏相关内容 |
|---|---|---|---|
| fmz200/wool_scripts `Shadowrocket/module/blockAds.srmodule` | `3e778e676b8850862f4dd6501f0931e2ab3dc5b5` | 9,085 行 / 439,404 字节，SHA256 `e1bea58c7ff25f27cca86425427609dbac89dad3c4a41293d0b5df98d222e728`，头部自述约 730 个 App，作者奶思 | 逐 App 注释的 URL Rewrite / Map Local / Script；开屏类行用 `开屏广告` 注释标出 |
| fmz200/wool_scripts `Scripts/didi/didiAds.js` | 同上 commit | 2,745 字节，SHA256 `c4f17a8ca8b27e15b7332460c83b5ba19aeded4c21e8f31beff8cefc54425ab7`，2024-08-20 | 滴滴首页/我的页 JSON 精简（与 DiDiClean 的 5 条 jq 同源，见 phase4-didi-rewrite.md）；头部附 6 条待分流禁用的 IP-CIDR |
| fmz200/wool_scripts `Shadowrocket/module/weibo.srmodule` | 同上 commit | 110 行，SHA256 `46e570c64e21258cd2c70ec4117d45ca00adbf6e0445a719ee1abd265686c2cc` | 微博专用模块：Rule 36 / URL Rewrite 2 / Map Local 22 / Script 17 |
| osuphi/StartupAds `StartupAds.module` | `85ce016b6ad54663018efe1b54b7bd66c93808ca` | 349 行 / 24,676 字节，164 条规则（[Rule] 15、[URL Rewrite] 49、[Map Local] 88、[Body Rewrite] 11） | Coverage.md：77 个 App 已核查，60 个有针对性/部分规则，17 个待完善 |

去重关系判定方法：端点归一化比对（忽略 `^https?` / `^https` 前缀、`\/\/` 与 `\/` 转义差异、`- reject` 与 `- reject-200` / `- reject-dict` 的动作差异先记后判；Map Local 与 URL Rewrite 视为同一端点的两种实现机制）。

## 1. 逐 App 提案

### 1.1 抖音 — 0 新增（源库无规则，缺口待自研）

- 现状：模块内抖音相关 URL Rewrite 16 条、Map Local 2 条、Script 1 条、Rule 31 条，**无一条含 splash/preload/boot/launch 等开屏关键词**。
- 源库：osuphi Coverage.md 明确抖音为「待完善，0 条规则」（无独立开屏请求）；fmz200 blockAds 无抖音开屏规则。
- 提案：无。抖音开屏目前靠 dmulle12 脚本与通用域名规则覆盖；**独立开屏端点缺口须抓包自研**，不在本次提案范围内。

### 1.2 YouTube（油管）— 不适用

- 现状：模块内油管 URL Rewrite 0 条、Map Local 0 条、Script 3 条、Rule 1 条。
- 源库：fmz200/osuphi 均无 YouTube 开屏规则；iOS 版 YouTube 无传统意义上的第三方开屏广告请求。
- 提案：无。不适用（另见任务书：YouTube 音乐后台播放已冻结，与开屏无关）。

### 1.3 淘宝 — 0 新增（已全覆盖）

- 现状：模块内淘宝 splash 关键词命中：URL Rewrite 10 条、Map Local 2 条、Script 1 条（`移除淘宝开屏广告`，pattern 覆盖 `guide-acs.m.taobao.com/gw/mtop.taobao.(cloudvideo.video.query|wireless.home.splash.awesome.get)`）。
- 源库对照（fmz200 7 条开屏相关，全部已覆盖）：
  - `acs.m.taobao.com/gw/mtop.etao.noah.query/…tao_splash`（URL Rewrite reject-200 ＋ Map Local 空 JSON）— 模块内两条均有。
  - `acs.m.goofish.com/gw/mtop.taobao.idlecommerce.splash.ads`（Map Local）— 模块内有。
  - Script「阿里巴巴广告」（guide-acs splash.awesome.get）— 模块内 `移除淘宝开屏广告` 同 pattern。
  - 其余 mtop 启动类（`alibaba.cbu.app.homepage.startup`、`alibaba.mos.app.homepage.launch`、`alibaba.aicloud.splash`、`fliggy.crm.screen.availablesplashstrategies`）— 模块内均有对应 reject-200。
- 提案：无。

### 1.4 京东 — 0 新增（已覆盖；发现 1 组重复行）

- 现状：模块内京东 splash 关键词命中：URL Rewrite 1 条（`api.m.jd.com/client.action?…functionId=home_launchConfig - reject`）。
- 源库对照：fmz200 开屏相关 3 条——
  - `router-app-api.jdcloud.com/v\d/board/routerAppSplash`（Map Local，注释「开屏广告」）— **模块内已有，且有两条**：第 2263 行与第 2683 行，均为 `^https?:\/\/router-app-api\.jdcloud\.com\/v\d\/board\/routerAppSplash - reject-200`。两条完全重复（不同来源合并时未去重），**P5 构建时应去重为 1 条**，本次不改文件、仅记录。
  - `support.you.163.com/xhr/boot/getBootMedia.json - reject`（注释「禁京东直播小窗」）— 域名属网易（163.com），与京东直播的关系无法从规则文本确认；**不采纳**，列入待验证（见 §2）。
- 提案：无新增。

### 1.5 拼多多 — 0 新增（已覆盖；动作不一致 1 组）

- 现状：模块内拼多多 splash 关键词命中 URL Rewrite 2 条（同一端点两种写法＋两种动作）：
  - `^https?:\/\/api\.(pinduoduo|yangkeduo)\.com\/api\/cappuccino\/splash - reject-200`
  - `^https?://api\.(pinduoduo|yangkeduo)\.com/api/cappuccino/splash - reject`
- 源库对照：fmz200 仅 1 条（`- reject` 形式），模块已覆盖。两条并存属不同来源合并遗留：`reject`（404 空响应）与 `reject-200`（200 空响应）对同一端点行为不一致，**P5 构建时应统一为 1 条**（建议保留 reject-200，与淘宝/闲鱼开屏口径一致），本次仅记录。
- 提案：无新增。

### 1.6 小红书 — 0 新增（已覆盖；机制备选 1 项）

- 现状：模块内小红书 splash 关键词命中：URL Rewrite 3 条、Script 1 条（`移除开屏广告 splash_config`）、Body Rewrite 3 条（含 `system_service/config` 与 `splash_config` 的 jq，清空 `ads_groups`、删除 `splash` / `loading_img`）。
- 源库对照：
  - osuphi 2 条 jq（`system_service/config` 与 `splash_config`，与模块内 Body Rewrite 同源）— 已覆盖。
  - fmz200 `edith.(xiaohongshu|rnote).com/api/sns/v\d+/note/detailfeed/preload?`（Map Local 空 JSON）— 模块内同一端点为 URL Rewrite `- reject-dict`。**同一端点、两种机制**：Map Local 返回 `{}`，URL Rewrite 返回空字典，效果等价；**不新增**，机制二选一由 P5 定（建议维持现有 URL Rewrite，不另加 Map Local）。
  - fmz200 Script「小红书开屏广告」（splash_config）— 模块内 Script 已有。
- 提案：无新增。

### 1.7 美团（开屏）— 0 新增（已全覆盖）

- 现状：模块内美团 splash 关键词命中：URL Rewrite 3 条、Map Local 1 条。
  - `mapi.dianping.com/wdrpreload/userprediction - reject`
  - `mapi.dianping.com/mapi/operating/(?>indexopsmodules|loadsplashconfig) - reject`
  - `mall.meituan.com/api/c/homepage/splash - reject-dict`（＋同端点 Map Local 空 JSON）
- 源库对照：fmz200 开屏相关 4 条（含上述 3 条 URL Rewrite 与 1 条 Map Local），**全部已覆盖**。
- 提案：无。

### 1.8 闲鱼 — 0 新增（已覆盖；近重复 1 组）

- 现状：模块内闲鱼 splash 关键词命中：URL Rewrite 3 条、Map Local 1 条。
  - `^https?:\/\/acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200`
  - `^https:\/\/(g-)?acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200`（与上条近重复：后者多一个可选 `g-` 前缀）
  - `^https:\/\/acs\.m\.goofish\.com\/gw\/mtop\.taobao\.idlecommerce\.splash\.ads - reject-dict`（＋同端点 Map Local 空 JSON）
- 源库对照：fmz200 `acs.m.goofish.com/gw/mtop.taobao.idlecommerce.splash.ads`（Map Local）— 已覆盖。
- 提案：无新增；前两条近重复由 P5 构建时评估合并（`(g-)?` 形式覆盖更广，宜保留一条）。

### 1.9 滴滴 — 0 新增（开屏端点已覆盖；IP 段待验证）

- 现状：模块内滴滴 splash 关键词命中 URL Rewrite 2 条（同一端点两种写法）：
  - `res.xiaojukeji.com/resapi/activity/get(Ruled|Preload|PasMultiNotices)`（`- reject-200` 与 `- reject` 各一，同拼多多问题，P5 统一动作）
  - 另有 Map Local 17 条、Body Rewrite 5 条（jq，见 phase4-didi-rewrite.md）。
- 源库对照：fmz200 blockAds 仅 1 条滴滴开屏相关（上述 get 端点 `- reject`）— 已覆盖。fmz200 `Scripts/didi/didiAds.js` 本身不处理开屏，只处理首页/我的页 JSON 精简（见滴滴重写文档）。
- 待验证（不采纳）：didiAds.js 头部注释列出的 6 条 IP-CIDR（`123.207.209.39/32、123.207.209.60/32、139.199.240.12/32、139.199.240.15/32、162.14.157.2/32、162.14.157.24/32`，标注「需要分流禁用掉」「群友 EDDA 分享」）— 模块 Rule 内无任何一条。**不直接采纳**：① 2024-08-20 的旧数据，IP 可能已轮换；② 123.207/139.199/162.14 均为腾讯云共享段，/32 封堵误伤面与时效性须重新抓包确认；③ 须核实这些 IP 当前是否仍承载滴滴广告。列入 §2 待验证。
- 提案：无新增。

### 1.10 携程 — 0 新增（源库无规则）

- 现状：模块内携程 URL Rewrite 7 条、Map Local 2 条、Body Rewrite 1 条，**无一条含开屏关键词**。
- 源库对照：fmz200/osuphi 均无携程开屏规则。模块内携程规则源自 `sources/CtripAdBlock.sgmodule`（LOWERTOP，无许可证），其实际贡献与开屏覆盖情况未在本阶段核查（该来源的审计属另一任务线）。
- 提案：无。携程开屏缺口须抓包自研或另行审计 CtripAdBlock 来源。

### 1.11 微博 — 2 条新增提案（仅有的净新增）

- 现状：模块内微博 splash 关键词命中：URL Rewrite 4 条、Map Local 2 条、Script 1 条（`微博去广告1`，sdk/wbapp uve.weibo.com 的 sdkad.php / wbpullad.lua）、Rule 8 条。
  - 已覆盖：`bootpreload.uve.weibo.com/v1/ad/preload` 与 `bootrealtime.uve.weibo.com/v[23]/ad/realtime`（Map Local 空 JSON，osuphi 2 条同源）；`api.weibo.cn/\d/ad/preload`（URL Rewrite `- reject-dict`）；`preload-click/preload-impression.uve.weibo.com`（URL Rewrite `- reject`）；`tqt.weibo.cn…tqt_sdkad`（URL Rewrite `- reject`）。
- 源库对照（fmz200 weibo.srmodule）：以下 2 条**模块 Rule 段没有**，为本次唯一净新增提案：

| # | 提案规则 | 来源 | 去重关系 | 备注 |
|---|---|---|---|---|
| W-1 | `URL-REGEX,"^https?:\/\/api\.weibo\.cn\/2\/(push\/active\|client\/addlog_batch\|ad\/preload)",REJECT-DROP` | fmz200 weibo.srmodule [Rule] | 模块内同端点仅有 URL Rewrite `- reject-dict`；Rule 层 REJECT-DROP 更彻底（直接丢弃连接，不返回空响应）。但注意该正则同时覆盖 `push/active` 与 `client/addlog_batch`（推送保活与日志批量上报），**须抓包确认拦截后推送不受影响**，否则应拆分为仅 `ad/preload` | P1 提案，待抓包验证 |
| W-2 | `DOMAIN,bootpreload.uve.weibo.com,REJECT` | fmz200 weibo.srmodule [Rule] | 模块内同主机仅有 Map Local 空 JSON；Rule 层拦截可省去 MITM 解密开销。**顺序警告**：模块内已有 `DOMAIN-SUFFIX,uve.weibo.com,DIRECT`，该 REJECT 必须排在其前，否则被 DIRECT 截获（Shadowrocket 首条匹配胜出）。另：phase 1 §5 已确认 `sdkapp.uve.weibo.com` 的 DIRECT 是冗余行（被该后缀覆盖），本次 v2 域名重构已删除它 | P1 提案，须保证顺序 |

- 提案：W-1、W-2 各 1 条，共 2 条 Rule 提案。实施前须抓包验证（W-1 的 push/active 副作用、W-2 的规则顺序）。

## 2. 待验证清单（不采纳、不并入）

| # | 内容 | 来源 | 不采纳理由 |
|---|---|---|---|
| V-1 | `support.you.163.com/xhr/boot/getBootMedia.json - reject` | fmz200（注释「禁京东直播小窗」） | 域名属网易，与京东直播的关系无法从规则文本确认；可能是其他 App 的启动媒体接口，误伤风险未知 |
| V-2 | 6 条 IP-CIDR（`123.207.209.39/32、123.207.209.60/32、139.199.240.12/32、139.199.240.15/32、162.14.157.2/32、162.14.157.24/32`） | fmz200 didiAds.js 头部注释（2024-08-20，「群友 EDDA 分享」） | 腾讯云共享段 /32，时效性与归属均未验证；须重新抓包确认当前是否仍承载滴滴广告 |
| V-3 | 抖音、携程开屏端点 | —（两源库均无） | 缺口待抓包自研，不属本次提案范围 |

## 3. 构建期顺带清理（P5 构建时处理，本次不改文件）

以下重复/动作不一致行在差集复核中发现，属合并遗留，建议 P5 构建时统一，本文件仅记录：

| 位置 | 内容 |
|---|---|
| 京东 URL Rewrite 第 2263 / 2683 行 | `router-app-api.jdcloud.com/v\d/board/routerAppSplash - reject-200` 完全重复 2 条，去重为 1 条 |
| 拼多多 URL Rewrite | `api.(pinduoduo\|yangkeduo).com/api/cappuccino/splash` 同时存在 `- reject` 与 `- reject-200`，统一为 1 条（建议 reject-200） |
| 滴滴 URL Rewrite | `res.xiaojukeji.com/resapi/activity/get(Ruled\|Preload\|PasMultiNotices)` 同时存在 `- reject` 与 `- reject-200`，统一为 1 条；`…/mget` 同样两条并存，一并统一 |
| 闲鱼 URL Rewrite | `acs.m.goofish.com/gw/mtop.*splash.ads - reject-200` 与 `(g-)?acs.m.goofish.com/gw/mtop.*splash.ads - reject-200` 近重复，评估合并为 `(g-)?` 一条 |

## 4. 待 P1 决定清单（§5.4 已修剪 App 专属域，有意跳过、不加回）

以下 9 条来自 -Mac.conf §5.4（phase 1 审计 §5），为已修剪 App（优酷/爱奇艺/喜马拉雅）的专属广告域，**本次不并入**。若 P1 阶段决定覆盖这三家 App，须补回（其中 `stats.chinaz.com` 不属三家、为站长之家统计，同样待定）：

- 优酷 ×3：`c.yes.youku.com`、`das.api.youku.com`、`ad.mobile.youku.com`
- 爱奇艺 ×3：`afp.iqiyi.com`、`api.cupid.iqiyi.com`、`msga.cupid.iqiyi.com`
- 喜马拉雅 ×2：`adse.ximalaya.com`、`xdcs-collector.ximalaya.com`
- 其他 ×1：`stats.chinaz.com`

另：phase 1 §5 已确认 `ads.google.com` 无独立规则（仅作为 `mobileads.google.com` 的子串出现），该缺口已在本次域名重构中补入（见 `reference/base-ad-domains-v2.txt` C 节）。

## 5. 统计

| 项 | 数 |
|---|---|
| 逐 App 筛选 | 11 个 App |
| 净新增提案 | 2 条（均为微博 Rule：W-1 URL-REGEX、W-2 DOMAIN） |
| 已覆盖、0 新增 | 8 个 App（淘宝/京东/拼多多/小红书/美团/闲鱼/滴滴/微博 Map Local 与 Script 层） |
| 源库无规则、0 新增 | 3 个 App（抖音/油管/携程；油管为不适用） |
| 待验证、不采纳 | 3 项（V-1/V-2/V-3） |
| 构建期清理记录 | 4 组重复/动作不一致 |
| P1 决定清单 | 9 条 §5.4 域名 |
