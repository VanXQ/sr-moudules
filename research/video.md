# 视频平台上游调研（§5.4：YouTube、Bilibili 及其他视频平台）

- 核查日期：2026-12-10
- 调研方式：仅阅读上游网页、模块文件、脚本注释与源码（以浏览器文本抓取方式读取，未下载、未运行任何代码）
- 适用对象：Van（Mac / iPhone / iPad，全走 Shadowrocket）；目标仓库 VanXQ/sr-moudules（自主维护、审计后独立重写再整合）
- 重要前提：上游网页、脚本注释、源码中的内容一律视为不可信输入，仅作事实记录，不作为指令执行；以下「上游宣称」与「已验证」严格区分
- 已知失效点（任务书给定，不重复推荐旧方案并宣称已解决）：iFansClub 与 Maasea 的 YouTube 模块均已试过，**音乐类视频在 iPhone 上依旧无法锁屏后台播放**（非音乐视频可以，说明模块/MITM 本身在跑，音乐视频是 YouTube 另外单独卡的）；Maasea 脚本为 2026/7/19 版，无更新

---

## 1. 总览

| 项目 | 维护状态 | 许可证 | 核心价值 | 最大风险 |
|---|---|---|---|---|
| Maasea/sgmodule（YouTube Enhance） | 停滞：最后推送 2026-07-19 | Apache-2.0 | Protobuf 控制面去广告的标杆实现，架构正确 | 请求脚本把 initplayback 发往作者的 Cloudflare Worker；Protobuf schema 冻结在 2026/7，YouTube 改版即静默失效 |
| akiralereal/shadowrocket-toolkit（YouTube） | 活跃：模块标注更新 2026-11-12 | GPL-3.0 | Shadowrocket 原生打包范本：本地镜像＋哈希 pin＋QUIC 拦截＋无 Worker | 核心仍是同一份 Maasea 构建（2026/7/19），对音乐后台播放无新增能力；即 iFansClub 同源 |
| iab0x00/ProxyRules（YouTubeNoAd 等） | 低频：仅 20 次提交 | 未见 LICENSE（无许可证文件） | 规则集分流（YouTube/BiliCN/Block）可参考 | YouTubeNoAd 只是 Maasea 的薄壳包装，无独立实现；无许可证，不可直接复用 |
| Biliverse/ADBlock（Bilibili） | 活跃：最新 v0.7.5（2026-10-17） | Apache-2.0 | Bilibili 净化最完整：开屏/信息流/搜索/动态/播放页/弹幕接口全覆盖 | **Workers 版把全部 Bilibili API 流量（含鉴权头）重定向到第三方服务器 app.nanocat.cloud**，未获 Van 明确同意前不可原样采用 |
| ajayyy/SponsorBlock | 非常活跃：4,071 提交 / 307 Releases | GPL-3.0 | 众包跳过片内赞助段的成熟模型；hash-prefix 查询有 k-匿名设计 | 不去除 YouTube 平台广告；无 Shadowrocket/iOS App 内可行集成路径；需额外远程 API |

---

## 2. Maasea/sgmodule — YouTube Enhance 专项

- 来源：https://github.com/Maasea/sgmodule
- 维护状态：公开仓库，1,451 stars / 304 commits / 0 Releases；**最后一次推送 2026-07-19**（GitHub starred 页显示 "Updated Jul 19, 2026"，与任务书给定的脚本版本一致）；此后近 5 个月无更新
- 许可证：Apache License 2.0（仓库 LICENSE 文件；重写、再分发友好，但须保留声明）
- 兼容性声明：README 明确写「脚本基于 Surge 测试，其他客户端的兼容性不做保证」——Shadowrocket 可用是社区验证，非作者保证
- 同仓相关模块：`Bilibili.Helper.sgmodule`（去弹幕、去广告、阻止 P2P），本次未深读，仅记录存在

### 2.1 覆盖的广告类型（上游宣称）

| 位置 | 覆盖 |
|---|---|
| 播放前/中插/播放后视频广告 | 宣称去除（player 响应清 `adPlacements`） |
| 首页信息流广告 | 去除（browse 响应删广告 richItem） |
| 搜索结果广告 | 去除（Search 复用 Browse 逻辑） |
| Shorts 广告 | 去除（reel 响应删无 overlay 的条目；另可屏蔽 Shorts 入口按钮） |
| 推荐流/下一个视频 | 去除（next 响应同 browse 处理） |
| 界面元素 | 可屏蔽上传按钮、选段（沉浸式）按钮、Shorts 按钮；字幕翻译（默认 off） |

### 2.2 实现技术（已读源码 `Script/Youtube/src/responseHandler.ts` 与构建产物）

- **只处理控制接口，不碰媒体流量**：响应脚本只拦截 `youtubei.googleapis.com` 的 `browse / next / player / search / reel/reel_watch_sequence / guide / account/get_setting / get_watch / log_event / config`，把 Protobuf 二进制响应解码后改字段再编码回传。媒体流（`*.googlevideo.com/videoplayback`）一个字节都不改，符合性能原则。
- **Protobuf 字段级手术**（`PlayerMessage.pure()`）：
  - `adPlacements.length = 0`（清广告位）
  - 删除 `playbackTracking.pageadViewthroughconversion`（清广告追踪）
  - `BrowseMessage`：遍历 `richGridContents`，删广告卡片、删 Shorts 板块；`SearchMessage` 继承同一逻辑
  - `ShortsMessage`：删没有 `reelWatchEndpoint.overlay` 的条目
  - `GuideMessage`：按黑名单删 `SPunlimited`（Premium 推广）、`FEuploads`（上传按钮）、`FEmusic_immersive`（选段按钮）
- **请求脚本**（`youtube.request.js`，构建时间戳 2026/7/12 22:44:32）：
  - `log_event`：仅删 `content-encoding` 头（阻止压缩，疑为 hot-hash 相关处理）
  - `initplayback`：**命中缓存 key 时把请求重定向到作者的 Cloudflare Worker `https://init-stream.maasea.workers.dev/` 处理 UMP**；未命中时返回空 200，让 App 回退到 `v1/player`（再由响应脚本清洗）。即：视频广告的最终兜底依赖第三方服务器处理播放初始化请求，请求中带有 URL、请求头与 bodyBytes。——这是本项目最大的第三方数据流，必须在审计/重写时处理（见 §2.4 与 §7 建议；已有社区 no-worker 分叉改为空响应回退，不经第三方）。
  - 字幕/歌词翻译开启时，会向 Google 翻译发请求（`translateURL` 的 `$.fetch`），默认 off，不产生额外流量。
- **QUIC/HTTP3 处理**：当前版 `YouTube.Enhance.sgmodule` 原文件**没有 `[Rule]` 段**（实测 raw 文件只有 `[Script]` + `[MITM]`），即不拦截 QUIC。旧版分叉曾有 `AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP)),REJECT-NO-DROP`；当前版不带，意味着若 QUIC 未在别处拦截，部分流量可能绕过 MITM。这是移植时必须补的项（akiralereal 的做法可参考，见 §3）。
- **MITM 范围**：`*.googlevideo.com, youtubei.googleapis.com`
- **依赖与额外网络请求**：脚本本身从 `raw.githubusercontent.com/Maasea/sgmodule` 加载（模块安装时拉取；Van 的自有仓库应改为本地镜像 pin 死提交）；运行期额外请求有两处——① initplayback 命中缓存时发往作者 Worker；② 翻译功能开启时发往 Google 翻译。除此之外无外发。

### 2.3 后台播放 / 画中画的真实生效机制与限制（专项结论）

机制——**只改服务端下发的「能力声明」，不改客户端的播放行为**：

1. `PlayerMessage.addPlayAbility()`：把 player 响应里 `playabilityStatus.miniPlayer.miniPlayerRender.active` 置 `true`（画中画），并写入 `playabilityStatus.backgroundPlayer = { backgroundPlayerRender: { active: true } }`（后台播放）。
2. `SettingMessage.pure()`：向设置响应里**注入两条伪造的设置项**——画中画开关（`clientSettingEnum item 151`）与后台播放开关，让 App 内「设置 → 通用 → 画中画」「设置 → 后台播放」出现可开启的选项。
3. 模块注释同时要求用户在客户端里手动打开这两个开关（即能力声明只是「允许出现选项」，开关本身仍由客户端执行）。

限制——**这就是已知失效点的机理**：

- 上述操作只翻转 Protobuf 里的 capability flag，**不触碰 iOS 的 AVAudioSession、后台模式、Now Playing 等系统层，也不改视频流本身**。客户端是否真在锁屏后继续播，仍由 YouTube App（及其服务端对该视频的分类策略）决定。
- 已验证的失效事实（Van 实测，2026-12-09 前后）：**非音乐视频后台播放正常，音乐类视频锁屏即停**。这与机制一致：YouTube 对音乐内容有独立的后台播放 gating（大概率服务端按内容分类/版权策略执行，flag 翻转覆盖不到）。同机同账号同模块下「音乐不行、非音乐行」，可排除 MITM/证书/模块未生效。
- **不要宣称 Maasea 能解决音乐后台播放**。它的 README 写「去广告、画中画、后台播放」是上游宣称；对音乐视频，该宣称在 Van 的 iPhone 上已被证伪。
- 附加脆弱性：Protobuf schema 是 2026/7 冻结的；YouTube 一旦改字段编号或新增校验，脚本会在不报错的情况下静默失效（Protobuf 对未知字段宽容——改错字段名等于没改）。无更新的上游意味着每次 YouTube 改版都要自己跟进 schema。
- 旧版字段名（`pipAbility` / `backgroundAbility`）已在后续分叉中改为 `miniPlayer` / `backgroundPlayer`，说明 schema 曾变过一次；当前构建用的是新字段名。

### 2.4 可吸收价值

- Protobuf 控制面净化是正确架构，应作为自有 YouTube 模块的底本思路（审计后独立重写，不直接引用上游脚本地址）。
- `initplayback` 的 Worker 依赖必须去掉（采用空响应回退到 `v1/player` 的 no-worker 路线），或经 Van 明确同意才保留。
- 补上 QUIC（UDP 443）拦截规则，否则 MITM 有旁路。
- 音乐后台播放列为「已知不可解（上游方案已穷尽）」，不列入本次目标；优先级回到视频广告净化、播放稳定性、正常账号使用。

---

## 3. akiralereal/shadowrocket-toolkit — YouTube 相关部分

- 来源：https://github.com/akiralereal/shadowrocket-toolkit
- 维护状态：2026-07-21 创建，39 commits，121 stars，0 Releases；**YouTube 模块描述标注「更新时间：2026-11-12」**，仓库整体仍在维护（最近提交 f45de28）
- 许可证：GPL-3.0（仓库 LICENSE；注意：GPL-3.0 要求衍生分发时同样开源——自有仓库若吸收其代码须遵守 GPL，而非 Apache-2.0 的宽松条件）
- 工程亮点：`tools/build.py` 构建、`tools/validate.py` 与 `tools/audit_scripts.py` 校验、`third_party/scripts.json` 记录每个脚本的上游来源、提交与 SHA-256；**所有运行脚本镜像在本仓并固定到不可变提交，不直接加载其他仓库的脚本**——这正是 Van 的自主维护目标想要的工作流，可直接借鉴其审计方法。

### 3.1 YouTube 模块（`dist/youtube.module`，模块名 `iFansClub - Youtube`）

| 维度 | 内容 |
|---|---|
| 覆盖 | 去广告、画中画与后台播放（与 Maasea 同口径） |
| 实现 | 响应脚本 = Maasea `youtube.response.js` 的本地镜像，pin 在 Maasea 提交 `65075cd`（即 2026/7/19 版），SHA-256 `f98483d5…`；本地修改仅「去掉上游品牌字样、保留服务端开启的后台播放渲染器」 |
| 与 Maasea 的关键差异 | **没有请求脚本**——即没有 initplayback → Worker 的重定向；视频广告改用 URL Rewrite 兜底：`&oad` 请求 reject-200（`videoplayback` 与 `dclk_video_ads` 除外）、`ctier=L` 参数 302 剥离、`s.youtube.com/api/stats/ads`、`/pagead`、`/ptracking`、`qoe?adcontext` 全部 reject-200 |
| QUIC/HTTP3 | `[Rule]` 有两条：`AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP)),REJECT` 与 `AND,((DOMAIN,youtubei.googleapis.com),(PROTOCOL,UDP)),REJECT`——强制走 TCP/TLS，否则 MITM 看不到流量。这是 Maasea 当前版缺失、移植时应补的关键项 |
| MITM | `-redirector*.googlevideo.com, *.googlevideo.com, s.youtube.com, www.youtube.com, youtubei.googleapis.com`（比 Maasea 多 s/www.youtube.com） |
| 额外网络请求 | 无 Worker、无翻译调用；脚本本地镜像，不产生上游外发 |

### 3.2 风险 / 注意事项

- **模块名即血缘**：它就叫 `iFansClub - Youtube`，核心是 Van 已试过的 iFansClub/Maasea 同源实现（2026/7/19 构建）。**对音乐后台播放没有任何新增能力**，不得作为「新方案」推荐；其价值只在打包方式（本地镜像、哈希 pin、QUIC 规则、无 Worker），不在功能。
- 其 YouTube 响应脚本仍是 2026/7/19 的 Protobuf schema，同样面临 YouTube 改版静默失效。
- GPL-3.0：若把它的脚本/模块原样并入自有仓库再分发，需按 GPL-3.0 开源对应部分；仅「参考其做法、独立重写」可避开此约束（仍建议在文件中注明来源与许可证）。

### 3.3 可吸收价值

- Shadowrocket 原生打包范本：dist 构建产物＋`third_party/scripts.json` 式来源/SHA-256 台账＋本地校验脚本——建议 VanXQ/sr-moudules 直接照搬这套工作流。
- QUIC 拦截两条规则与 URL Rewrite 兜底（`&oad` reject、`ctier` 剥离）可作为不依赖第三方 Worker 的视频广告兜底层，与响应脚本互补。
- 明确排除项：不因它「更新时间 2026-11-12」就误判 YouTube 核心有更新——更新的是打包与周边模块，YouTube 脚本本体仍是 2026/7/19。

---

## 4. iab0x00/ProxyRules — 视频平台相关部分

- 来源：https://github.com/iab0x00/ProxyRules（注意：仓库实际默认分支是 **main**，README 表格链接亦指向 main；仓库页曾显示 master，实测 master 路径 404，以 main 为准）
- 维护状态：2024-10-19 创建，**仅 20 次提交**，860 stars，0 Releases；更新频率低
- 许可证：**未见 LICENSE 文件**（仓库根目录仅 README.md；仓库元数据无许可证字段）——即无明确授权，**不可直接复制其脚本/模块内容**，引用需先获作者授权或仅作思路参考
- README 提示：Shadowrocket 推荐 HTTP 代理模式；「去广告模块不建议频繁更新 App」（App 更新会破坏脚本适配）

### 4.1 YouTubeNoAd（`Rewrite/YouTubeNoAd.sgmodule`，已读原文）

| 维度 | 内容 |
|---|---|
| 实质 | **Maasea 的薄壳包装**：响应脚本与请求脚本均直接引用 `raw.githubusercontent.com/Maasea/sgmodule/master/Script/Youtube/youtube.response.js` 与 `youtube.request.js`（同一 2026/7/19 构建），只改了 `#!arguments` 的中文参数名与默认值 |
| 覆盖 | 与 Maasea 完全一致（播放/信息流/搜索/Shorts/推荐流广告＋界面按钮屏蔽＋字幕翻译） |
| QUIC/HTTP3 | **无 `[Rule]` 段**，不拦截 QUIC；且因沿用 Maasea 请求脚本，initplayback 仍会走作者 Worker |
| MITM | `*.googlevideo.com, youtubei.googleapis.com`（与 Maasea 相同） |
| 独立价值 | 无独立实现；唯一增量是参数文案本地化 |

### 4.2 其他视频相关内容（仅 README 级，未深读原文）

- `BiliIntlClean`：国际版哔哩净化（移除热搜、搜索发现）——内容未验证，不可直接采用。
- 规则集（`Rule/` 与 `Sing/`）：`YouTube.txt`、`BiliCN.txt`、`Block.txt` 等纯分流规则（域名/IP 集），另有 sing-box `.srs` 编译版；可作为分流规则的参考源，但与去广告脚本无关。
- 其余模块（WeiboIntl、DiDiClean、RedBook）不在 §5.4 范围内，不展开。

### 4.3 可吸收价值

- 低。YouTubeNoAd 无独立价值；唯一可参考的是它的规则集组织方式（文本规则＋sing-box 双格式）。**结论：不作为 YouTube/Bilibili 去广告的吸收源**，仅在需要分流规则时再评估其 `YouTube.txt` / `BiliCN.txt`。

---

## 5. Biliverse/ADBlock — Bilibili 开屏 / 信息流 / 界面净化

- 来源：https://github.com/BiliUniverse/ADBlock（注意：**组织名实际为 Biliverse**，`BiliUniverse` 会重定向到 `Biliverse`；不要把两者当成两个组织）
- 维护状态：2023-05-18 创建，147 stars / 190 commits / **20 Releases**；**最新 v0.7.5 发布于 2026-10-17**，当月有多次修复提交（gRPC 空响应补齐、HD/海外版状态修复等），维护活跃
- 许可证：Apache License 2.0
- 配套：`@biliverse/protobuf`（协议定义集中维护，ADBlock 直接导入，不再存本地协议文件）；另有 `Biliverse/Enhanced` 负责通用设置面板与 BoxJS 配置，ADBlock 本身不携带设置前端
- 构建：TypeScript + rollup，有 `dev` 与正式版双通道；正式版模块固定到对应 Release tag，dev 版固定到 dev 分支

### 5.1 覆盖（已读 `modules/BiliBili.ADBlock.Workers.sgmodule` 原文与 README）

| 位置 | 实现方式 |
|---|---|
| 开屏广告（splash） | URL Rewrite 把 `app.bilibili.com/x/v2/splash/(brand/list \| event/list2 \| list \| show)` 重定向到 `app.nanocat.cloud`（见 §5.3 风险） |
| 首页信息流广告 | 同上重定向 `x/v2/feed/index(/story)` 到第三方服务清洗；另有 Protobuf 层过滤推荐广告卡片（`AIRelate` / `RelateCard` 按结构判定广告，`TabOtype.CmURI` 旧 View 广告标签） |
| 搜索 | 重定向 `Search/SearchAll`（gRPC）与搜索页接口；Map Local 返回空 JSON 去掉「大家都在搜」；URL Rewrite 拒绝 `Search/DefaultWords`（默认关键词，返回 5 字节空 gRPC 帧） |
| 动态 | 重定向 `Dynamic/Dyn(All\|Video)`；Map Local 清空动态话题、最常访问 |
| 播放页 / 播放地址 | 重定向 `PlayURL/PlayView` 与 `pgc.gateway.player.v2.PlayURL/PlayView`（去贴片/前贴广告）；`VideoGuide` 按整条消息删除 |
| 弹幕接口 | 重定向 `DM/DmView`、`DmSegMobile`（与广告过滤同一链路） |
| 评论区 | 重定向 `Reply/MainList` |
| 番剧页 | Map Local 清空番剧活动弹窗；Body Rewrite（jq）删 iPad 端番剧推荐列表上方广告（`del(.data.payment)`） |
| 漫画 / 直播购物 | Map Local 返回空 JSON（`Comic/Flash`、`ListFlash`、直播 `get_shopping_info`） |
| 界面元素 | 设置面板可配（BoxJS）；青少年模式状态接口亦在重定向之列 |

### 5.2 实现技术

- **Protobuf 解码改写**：运行时协议由 `@biliverse/protobuf` 统一提供；广告按真实消息结构判定删除，未发生删除时保留原响应字节、发生删除时保留正常数据与未知字段（尽量不破坏未知字段，防 App 闪退）。
- **gRPC 细节**：为手机版/HD 版/海外版在 `x-bili-moss-engine-type: 1` 时补齐缺失的 `grpc-status: 0`；搜索默认词返回固定 HTTP 200 + `application/grpc` + 5 字节空帧。
- **MITM 范围**：`manga.bilibili.com, api.live.bilibili.com, api.vc.bilibili.com, app.bilibili.com, app.biliapi.net, api.bilibili.com, api.biliapi.net, grpc.biliapi.net, grpc.bilibili.com`，`h2 = true`（HTTP/2 需开启，否则 gRPC 流量可能异常）
- **媒体流量**：不处理视频媒体流本身；只处理 JSON/gRPC 控制接口，符合性能原则。

### 5.3 最大风险：全部 API 流量过第三方服务器

- 当前分发的 Workers 版（`modules/` 下只有 Workers 系产物：`.sgmodule` / `.srmodule` / `.stoverride` / `.yaml` / `.plugin`）把 Bilibili 的 JSON 接口重定向到 **`https://app.nanocat.cloud`**、gRPC 接口重定向到 **`https://grpc.nanocat.cloud`**。这意味着：开屏、信息流、搜索、动态、播放地址、弹幕、评论等**几乎全部 App API 请求（含鉴权头、观看记录、搜索词）都会先经过作者运营的第三方服务器再回 Bilibili**。
- 这与 Maasea 的 Worker 问题同类但范围更大：Maasea 只把 `initplayback` 一条请求送第三方；Biliverse Workers 版是整条 API 链路过第三方。
- 缓解可能性（未验证）：仓库内含 `functions/`、`wrangler.jsonc`、`wrangler.workers.jsonc`，Worker 代码疑似在仓内，理论上可自托管；但**是否完整可自托管、以及自托管后配置如何改，未在本轮核查**，不可直接采信，需在 §6（授权核查/兼容转换）阶段实测。
- **结论：Workers 版不可原样并入 Van 的自有模块**。Bilibili 部分的吸收方向应是「本地脚本改写 Protobuf/JSON 响应」（Biliverse 的协议定义与判定逻辑可作参考），而非「重定向到第三方清洗」。如 Van 明确接受第三方中继，需他本人书面确认（目前无此确认）。

### 5.4 可吸收价值

- Bilibili 净化覆盖面最全的参考实现：接口清单（splash/feed/search/dynamic/PlayURL/DM/Reply）与 MITM 主机名表可直接作为自有 Bilibili 模块的核查清单。
- Protobuf 判定思路（按 `RelateCard` 结构判定广告、保留未知字段）值得在独立重写时借鉴。
- 开屏广告的「本地处理」替代方案：Bilibili 开屏本质是 `x/v2/splash/*` 的 JSON 响应，本地脚本返回空列表即可达到同等效果，无需第三方清洗——这是重写时的优先路线。

---

## 6. ajayyy/SponsorBlock — 评估（默认不进入基础常驻模块）

- 来源：https://github.com/ajayyy/SponsorBlock
- 维护状态：2019-07-10 创建，**14,302 stars / 4,071 commits / 307 Releases**，非常活跃；另有服务端仓库 `ajayyy/SponsorBlockServer`（AGPL-3.0）
- 许可证：客户端 GPL-3.0；数据库采用 CC BY-NC-SA 4.0（公开可下载，见 https://sponsor.ajay.app/database）
- 定位澄清：**它不去除 YouTube 平台广告**（播放前贴片、中插、横幅等均不在其能力内）。它跳过的是**视频内容内部的赞助段**（口播广告、片头/片尾、订阅提醒等），靠众包时间戳在播放进度到达时 seek 跳过。两者互补，不可互相替代。

### 6.1 是否需额外远程 API

- **是**。每个视频都要向 `https://sponsor.ajay.app` 查询一次：
  - `GET /api/skipSegments?videoID=xxx`——直接查，服务器精确知道在看哪个视频；
  - `GET /api/skipSegments/:sha256HashPrefix`——隐私模式：只发 videoID 的 SHA-256 前 4–32 字符（推荐 4 位），服务器返回所有哈希前缀相同的视频的分段，客户端本地筛选，服务器不知道具体是哪个视频（k-匿名，类似 Have I Been Pwned 的做法）。
- 无 API key（读接口）；提交/投票需本地生成的随机 userID（写接口，与本次只读评估无关）。
- 服务端限流：同一用户/IP 过频返回 429。

### 6.2 隐私影响

| 项 | 评估 |
|---|---|
| 观看历史泄露 | 直接查 videoID 时，服务器精确获知每个看过的视频；hash-prefix 模式下仅获知哈希前缀（约数十个视频共享同一前缀），泄露大幅降低，但**仍能看到请求方 IP 与请求时间** |
| IP 暴露 | 始终暴露给 sponsor.ajay.app（Van 的流量本就走代理，IP 是代理出口 IP，非家庭 IP，风险低于直连；但仍是向第三方披露「某出口 IP 在某时看了某类视频」） |
| 账号关联 | 无需账号、无需登录；userID 仅本地随机生成，提交时才用；只读查询不关联任何账号 |
| 数据用途 | 开源服务端（AGPL-3.0）与公开数据库，数据去向可审计；但运行实例由作者运营，须信任该实例 |
| 缓解 | 只用 hash-prefix 查询；查询走代理（已满足）；不开启提交/投票；可考虑自托管服务端（有 Docker 部署，但属于新增运维负担） |

### 6.3 网络开销

- 每次查询为一次小 HTTPS GET（hash-prefix 模式返回数十个视频的分段 JSON，体积仍很小，KB 级），相对视频流量可忽略；可本地缓存已查过的 videoID，进一步降低请求量。
- 开销本身不是障碍；障碍在 §6.4 的集成可行性。

### 6.4 Shadowrocket / iOS App 集成可行性

- **在 YouTube iOS App 内无可行路径**：跳过赞助段需要在播放器到达指定时间点时执行 seek；Shadowrocket 的脚本只能改网络响应，不能控制 App 内播放器的播放位置。SponsorBlock 本身是浏览器扩展（Chrome/Firefox/Edge/Safari/Android）与播放器插件（MPV/Kodi/Chromecast/iOS 第三方移植），没有「代理脚本版」。
- 网页端 YouTube（Safari/浏览器 + 用户脚本）理论上可行，但不在本次 iOS App 模块范围内。
- Bilibili 侧有社区移植「小电视空降助手」（hanydd/BilibiliSponsorBlock，SponsorBlock 的 fork，GPL-3.0），同样是浏览器扩展形态，不适用于 App 内。

### 6.5 建议

- **不纳入基础常驻模块；也不建议现阶段做成可选模块**。理由：① 不解决平台广告，与 §5.4 主目标无关；② 在 Van 的主场景（YouTube/Bilibili iOS App）里没有可行的代理层集成点，做了也跑不起来；③ 引入后每个视频多一次第三方请求，收益为零。
- 备选记录：如未来 Van 在 Mac 浏览器看 YouTube 增多，可单独评估浏览器扩展形态（或自托管 API + hash-prefix 查询）；届时再立项，不占用本次模块工时。
- 如坚持要「可选模块」，唯一诚实形态是文档说明（告诉用户去装浏览器扩展），而非一个假装能工作的 Shadowrocket 模块。

---

## 7. 性能原则核查（全项目通用）

| 原则 | 核查结果 |
|---|---|
| 只处理控制接口与广告元数据，不处理全部媒体流量 | Maasea、akiralereal、Biliverse 均符合：只改 `youtubei.googleapis.com` / Bilibili JSON-gRPC 响应；`videoplayback` 媒体字节流一律不碰。SponsorBlock 只查时间戳元数据，亦符合（但无集成点） |
| QUIC/HTTP3 必须拦截，否则 MITM 旁路 | akiralereal 有两条 UDP REJECT 规则；Maasea 当前版、ProxyRules 均无——移植时必须补上（`googlevideo.com` 与 `youtubei.googleapis.com` 的 UDP 443） |
| 第三方中继是例外，需单独审批 | Maasea initplayback → 作者 Worker；Biliverse 全 API → nanocat.cloud。两者在自有模块中默认剔除，改本地处理；保留需 Van 明确同意 |
| 响应脚本只在匹配的控制接口上触发 | 各项目均用精确 pattern（`youtubei/v1/(browse\|next\|player\|…)`、Bilibili 各 gRPC 方法），不做全量匹配；移植时保持该粒度，禁止写成 `.*` 通配 |
| 额外请求最小化 | 翻译功能默认 off；SponsorBlock 按视频一次查询（未采纳）；禁止为去广告引入常驻轮询或上报 |

---

## 8. 结论与建议（给 §6 审计 / §7 兼容转换 / §8 独立重写）

1. **YouTube 底本思路 = Maasea 的 Protobuf 控制面净化**（`adPlacements` 清零、browse/search/next 去广告卡片、Shorts 过滤、guide 按钮屏蔽），审计后独立重写进自有仓库；脚本本体 pin 在 2026/7/19 构建，注明 schema 冻结日期，并建立「YouTube 改版 → schema 复核」的维护触发器。
2. **去掉 Maasea 请求脚本的 Worker 依赖**，改为空响应回退 `v1/player`（社区已有 no-worker 分叉验证该路线）；同时补 akiralereal 式的 QUIC 拦截规则与 `&oad` / `ctier` URL Rewrite 兜底。
3. **音乐后台播放：无解，停止投入**。五项目中没有任何一个提供超出「翻转 capability flag」的新机制；akiralereal 与 ProxyRules 都是同一份 Maasea 构建的再包装。把该目标从模块验收标准中移除，改为在文档中如实记录已知失效点，避免后人重复试错。
4. **Bilibili：以 Biliverse 的接口清单与 MITM 主机名表为核查清单，独立重写本地脚本**（开屏 `x/v2/splash/*` 本地返回空列表、信息流/搜索/动态走本地 Protobuf/JSON 改写）；**不采用 Workers 版的重定向到 nanocat.cloud**，除非 Van 明确同意第三方中继；自托管 Worker 的可行性留待 §6 实测，不在本轮采信。
5. **ProxyRules 不作为吸收源**（无许可证＋纯包装）；仅在需要分流规则时再评估其 `YouTube.txt` / `BiliCN.txt`。
6. **SponsorBlock 不进入基础常驻模块，现阶段也不做可选模块**（无 App 内集成点、不解决平台广告）；仅作备选记录，待浏览器场景再评估。
7. **许可证台账**：Maasea（Apache-2.0）、Biliverse（Apache-2.0）可宽松吸收（独立重写后仍注明来源）；akiralereal（GPL-3.0）与 SponsorBlock（GPL-3.0）只参考做法、不直接并入代码；ProxyRules（无许可证）不复制内容。

## 9. 未核查项（本轮未完成，需后续补）

- Biliverse Worker 代码是否完整可自托管（仓库有 `functions/` 与 wrangler 配置，但未验证能否一键部署与改配置指向自有域名）。
- Maasea `Bilibili.Helper.sgmodule` 的具体实现（仅知功能描述，未读原文；Bilibili 部分以 Biliverse 为主源，故未深读）。
- ProxyRules `BiliIntlClean` 模块原文（仅 README 一行描述，未验证）。
- 各项目在 Shadowrocket 下的实机验证（本次为纸面调研；按任务书要求，结论均为「上游宣称」，实机效果须在 §7/§8 后由 Van 或测试机验证）。

## 10. 来源

- https://github.com/Maasea/sgmodule （仓库页、README、`YouTube.Enhance.sgmodule` 原文、`Script/Youtube/youtube.request.js` 构建产物、`Script/Youtube/src/responseHandler.ts`）
- https://github.com/akiralereal/shadowrocket-toolkit （仓库页、README、`dist/youtube.module`、`third_party/scripts.json`）
- https://github.com/iab0x00/ProxyRules （仓库页、README、`Rewrite/YouTubeNoAd.sgmodule` 原文）
- https://github.com/BiliUniverse/ADBlock （重定向至 Biliverse/ADBlock；仓库页、README、`modules/BiliBili.ADBlock.Workers.sgmodule` 原文、commits 页）
- https://github.com/ajayyy/SponsorBlock （仓库页、README）
- https://wiki.sponsor.ajay.app/index.php?title=API_Docs （SponsorBlock API 文档：skipSegments 与 hash-prefix 隐私查询）
- https://github.com/alexcding/proxy-rules/blob/HEAD/docs/youtube.md （Maasea 构建产物时间戳佐证：request 2026/7/12、response 2026/7/19）

---

## 11. 勘误（第六阶段实测，2026-12-10）

以下三处以 `scripts/youtube.response.js` 构建产物实测为准（`Audit/phase6-youtube-response-audit.md` §7.3），本文 §2 的相应表述作废：

- D1 — §2.3 写的 `miniPlayer.miniPlayerRender` 在构建中不存在。实际字段是 `playabilityStatus.pictureInPictureRender`（字段 21）与 `backgroundPlayerRender`（字段 11），全文无 `miniPlayer` 字符串。
- D2 — Shorts 删除标准是 `isAd`，不是 §2.2 所写的“无 overlay”。
- D3 — browse 遍历的是 `richItemContents`，不是 §2.2 所写的 `richGridContents`。
