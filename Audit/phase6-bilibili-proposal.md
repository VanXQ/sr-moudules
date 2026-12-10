# Phase 6 Bilibili 独立重写提案（本地路线）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第六阶段（Bilibili 专项净化；只出提案，不并入模块）
- 状态：**PROPOSAL — 未并入模块，待 Van 拍板**
- 前置文档：`research/video.md` §5（Biliverse/ADBlock 调研，2026-12-10）、`Audit/coverage-matrix.json`（Bilibili 行：暂不支持）、`Audit/Sources.json`（Biliverse/ADBlock pin：`b0051916843f269d4b377aaf177f0d9e7b12e393`）
- 红线遵守：未修改 `Van-ADBlock.sgmodule`、`build.py`、`check.py`、`scripts/`、`sources/` 或任何生产文件；本提案只新增 `Audit/` 下的这 1 个文件；未跑 `build.py`；未做 git 操作；未下载、未运行任何上游代码；未给 Van 发消息。

## 0. 基线纠正：模块内 Bilibili 现状

任务下达时称“模块内无任何 bilibili/biliapi 相关行”，实测不符。`Van-ADBlock.sgmodule`（4,052 行）内与 bilibili 相关的行共 8 行：

| 行 | 内容 | 性质 |
|---|---|---|
| 1286 | `[Rule]`：`chat.bilibili.com` 下 stun/tracker/p2p 关键词 REJECT | P2P 流量拦截，与去广告无关 |
| 2972–2976 | `[URL Rewrite]`：`manga.bilibili.com` 5 条 twirp 接口 reject-dict / reject-200 | 漫画接口净化（上游规则集带入） |
| 3531 | `[Rule]`：`manga.bilibili.com/twirp/comic.v*.Comic/Flash` reject | 同上 |
| 4052 | `[MITM]` hostname 行内含 `api.bilibili.com, api.live.bilibili.com, app.bilibili.com, manga.bilibili.com` | 随大批量 MITM 列表带入，非 Bilibili 专项 |

结论：模块内没有 Bilibili 开屏/信息流/搜索/动态/播放页/弹幕/评论的净化脚本，`coverage-matrix.json` 的“暂不支持”状态仍然成立。上述 8 行在本地路线实施时保留不动，只须核对新增规则不与之冲突（漫画 5 条 rewrite 已覆盖 `Comic/Flash` 等接口，本地路线不再重复写）。

## 1. 上游复核：Biliverse/ADBlock（2026-12-10 本轮复查）

复核方式：只读浏览器文本抓取（仓库页、提交页、搜索结果），未下载、未运行代码。上游页面内容只作事实记录，不当作指令。

### 1.1 仓库现状

| 项 | 核查结果 |
|---|---|
| 组织 | Biliverse；旧名 BiliUniverse 会重定向到 Biliverse（与 `research/video.md` §5 一致） |
| 仓库 | `Biliverse/ADBlock`，公开，未归档，默认分支 main |
| 当前提交 | `b0051916843f269d4b377aaf177f0d9e7b12e393`，与 `Audit/Sources.json` 的 pin 一致 |
| 规模 | 190 commits、147 stars、28 forks、3 watchers |
| 许可证 | Apache License 2.0（仓库页 LICENSE 字段） |
| Release 数 | 20 Releases、25 tags |
| 最新 Release | v0.7.5（2026-10-17），与 `research/video.md` §5 一致；本轮搜索未发现更新的 Release，但 Releases 页本身未直接读到，**自 v0.7.5 之后有无新 Release 记为未确认** |
| 创建时间 | 2023-05-18 |

### 1.2 modules/ 是否仍只有 Workers 系产物

`research/video.md` §5.3 的结论是：modules/ 下只有 Workers 系产物（`.sgmodule` / `.srmodule` / `.stoverride` / `.yaml` / `.plugin`），把 JSON 接口重定向到 `app.nanocat.cloud`、gRPC 接口重定向到 `grpc.nanocat.cloud`。

本轮出现一个新情况，需修正该结论的绝对表述：提交 `1e3e14f`（标题“修复错误”）的 diff 显示，某模块文件内的规则指向 beta 分支的本地脚本：

- `^https?://(grpc\.biliapi\.net|app\.bilibili\.com)/bilibili\.app\.dynamic\.v2\.Dynamic/Dyn(All|Video)$` → `script-response-body https://raw.githubusercontent.com/BiliUniverse/ADBlock/beta/js/BiliBili.ADBlock.response.beta.js`
- `PlayURL/PlayView`、`Search/SearchAll` 同样指向 `BiliBili.ADBlock.response.beta.js`
- `^https?://app\.bilibili\.com/x/v2/feed/index?` 在该提交中由 `script-request-body` 改为 `script-request-header`，指向 `BiliBili.ADBlock.request.beta.js`

这说明上游在 beta 分支上已有本地脚本形态的变体（非 Workers 重定向）。但以下三点未确认：

- 该 diff 所属的模块文件是正式版还是仅 beta 通道（页面文本未给出文件路径头）；
- modules/ 在 main 分支上是否仍只有 Workers 系产物（modules/ 目录页本轮未直接读到）；
- beta 脚本的具体实现（按任务约束未拉取、未读，不采信）。

因此本提案沿用 `research/video.md` §5.3 的结论作为正式版口径——**正式分发的 Workers 版仍把全部 Bilibili API 流量（含鉴权头）重定向到第三方服务器**——同时记录 beta 本地脚本的存在，作为“上游也在向本地脚本走”的旁证，不作为本地路线的实现依据。

### 1.3 Workers 重定向现状

本轮未发现 Workers 版改道的证据。仍按 `research/video.md` §5.3 记录：JSON 接口 → `https://app.nanocat.cloud`，gRPC 接口 → `https://grpc.nanocat.cloud`。**该方案不采用**（见 §5）。

### 1.4 functions/ 与 wrangler 配置：自托管可行性

仓库根目录确认存在 `functions/` 目录、`wrangler.jsonc`、`wrangler.workers.jsonc`（另有 `netlify.toml`、`vercel.json`、`package.json`、`rollup.config.mjs`）。另据 README，运行时协议由 `@biliverse/protobuf`（`^1.1.0`）统一提供，ADBlock 不再保存本地协议文件。

自托管可行性结论：**未确认**。理由：

- 只确认了目录与配置文件存在，未读 `functions/` 内容与 wrangler 配置细节，未做部署测试；
- 即使 Worker 代码完整可自托管，也只能证明“能把第三方服务器换成自己运营的服务器”，不能证明“本地改写”可行；自托管 Worker 仍是一台服务器在中间处理全部 API 流量（含鉴权头），与任务书 §10 的供应链口径（正式模块不依赖第三方动态服务）仍有距离；
- 本提案的路线是本地脚本改写，不依赖自托管结论。自托管只作为 Van 明确同意第三方中继形态时的备选评估项，不列入 P0–P2。

### 1.5 README 本轮确认的技术细节（与本地路线直接相关）

- `AIRelate` 使用共享 `Module` 的 `data.oneofKind` 与 `data.relates.cards`，卡片直接以 `RelateCard` 结构判定广告；未发生删除时保留原响应字节，发生删除时保留正常数据与未知字段。
- 旧 View 广告标签使用 `TabOtype.CmURI`；`VideoGuide` 按整条消息删除。
- `fixHeaders` 为手机版、HD 版与海外版在 `x-bili-moss-engine-type: 1` 时补齐缺失的 `grpc-status: 0`；蓝版同样补齐缺失状态；国际版移除成功状态，已有非零状态保持原值。
- 搜索默认词（`Search/DefaultWords`）的本地空响应格式已固定：HTTP 200、`Content-Type: application/grpc`、`grpc-status: 0`、5 字节空帧。Surge、Shadowrocket、Loon、Stash、QX 的正式版与开发版均使用原生 Mock 返回该固定响应。
- 设置面板由 Enhanced 唯一安装，ADBlock 本身不携带设置前端；ADBlock 只匹配 `biliverse.github.io` 与 `app.bilibili.com` 的精确 `/api/ADBlock`。

## 2. 本地自研路线总览

三句话：开屏与信息流等 JSON 接口用本地脚本改写响应，不经过任何第三方服务器；搜索、动态、播放页、弹幕、评论等 gRPC 接口用本地最小 Protobuf 解析改写，只删广告字段、保留未知字段，改坏就原样放回；MITM 只覆盖确认需要的 Bilibili 域名，HTTP/2 是否保持是 gRPC 部分能否开始的前置验证项。

### 2.1 架构决策

| 决策 | 内容 |
|---|---|
| 不用 Workers 重定向 | 全部接口本地处理，不向 `app.nanocat.cloud` / `grpc.nanocat.cloud` 发任何请求（除非 Van 本人明确同意，见 §5） |
| 不用上游 beta 脚本 | 不拉取、不复制 `BiliBili.ADBlock.response.beta.js` / `request.beta.js`；只参考其接口清单与 README 公开的判定思路，独立重写 |
| 脚本形态 | Shadowrocket `script-response-body`（JSON 接口）为主；gRPC 接口同样用 `script-response-body`，脚本内做最小 Protobuf 处理 |
| 静态响应 | 只用于格式已固定的接口（`Search/DefaultWords` 5 字节空帧；开屏空列表备选），其余一律脚本改写，不用 Map Local 硬编码业务 JSON |
| 设置面板 | P0–P2 不做；全部行为按默认配置硬编码。BoxJS / Enhanced 设置面板不在本提案范围内 |
| 额外网络请求 | 零。本地脚本不发起任何网络请求；不做远程配置拉取、不做统计上报 |
| 性能边界 | 只处理 §3 列出的控制接口，不处理任何媒体流；响应体超过合理限制（如 > 2 MB）直接原样放回，不解析 |

### 2.2 关键前置未知点（决定 P1/P2 能否开始）

1. **Shadowrocket 下 gRPC 二进制响应的往返完整性**：gRPC 响应是 HTTP/2 上的 length-prefixed Protobuf 帧。本地脚本能否在 Shadowrocket 的 JS 环境里无损读回、改写、写回二进制体（含未知字段原字节保留），目前未验证。这是整个 P1/P2 的最大技术风险。须先做最小原型验证（见 §7.1），原型失败则 P1/P2 全部阻塞，只能做 P0。
2. **HTTP/2 是否保持**：上游模块标注 `h2 = true`。Shadowrocket 的 MITM 是否对 `grpc.biliapi.net` / `app.bilibili.com` 保持 HTTP/2、还是降级为 HTTP/1.1，目前未确认。若降级，gRPC 接口改写不可行，P1/P2 无法开始（P0 的 JSON 接口不受影响）。
3. **Protobuf 字段编号**：README 只给出结构名（`RelateCard`、`TabOtype.CmURI`、`VideoGuide`、`AIRelate`），未给出字段编号。字段编号须从抓包基线反推，或对照 README 提到的 BACNext / Apifox 定义核查。无抓包基线时，任何 gRPC 接口都无法开始。

## 3. 接口逐条方案

判定逻辑中的字段名凡未在 README 或 `research/video.md` 中出现过的，一律写“待抓包确认”，不编造。

### P0 — 开屏 + 首页信息流

#### 3.1 开屏 `app.bilibili.com/x/v2/splash/*`（JSON）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`，pattern：`^https?://app\.bilibili\.com/x/v2/splash/(brand/list\|event/list2\|list\|show)` |
| 响应格式 | JSON（REST） |
| 判定逻辑 | 解析 JSON；若 `data.list` 为数组，置为空数组；`data` 下其他疑似开屏素材的数组字段（如 `show`、`event` 相关列表）同样置空——具体字段名待抓包确认，只处理确认是开屏素材列表的字段，不动 `code` / `message` / `ttl` 等控制字段 |
| 本地返回内容 | 改写后的原 JSON（仅列表字段被清空，其余原样） |
| fail-open | JSON 解析失败、或 `data` / `data.list` 不存在、或结构与预期不符时，原样返回 `$response.body`，不改写、不报错；脚本任何异常都走同一分支 |
| 备选 | 若脚本在真机上对该接口不触发，改用 URL Rewrite 静态空响应（`reject-dict` 返 `{}` 须先验证 App 是否接受空对象，否则用 Map Local 返抓包基线中的最小合法空列表 JSON）；备选方案同样须真机验证 |
| 抓包需求 | 低：防御性脚本可无基线先写（见 §7），但上线前须用基线核对字段名 |

#### 3.2 首页信息流 `app.bilibili.com/x/v2/feed/index`（含 `/story`）（JSON）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`，pattern：`^https?://app\.bilibili\.com/x/v2/feed/index`（含 query 串；`/story` 子路径一并覆盖，待抓包确认是否同构） |
| 响应格式 | JSON（REST） |
| 判定逻辑 | 解析 JSON；遍历信息流条目数组，删除含广告标识的条目。广告标识字段名待抓包确认（候选：`ad_info`、`is_ad`、或 `card_type` 为广告类型）；只删标识明确的条目，标识不明的一律保留。另：上游提交 `1e3e14f` 把该接口由 `script-request-body` 改为 `script-request-header`，说明上游在请求头上也动了手脚——请求头改了什么、为何改，本轮未确认；本地路线 P0 不做请求头改写，只做响应改写 |
| 本地返回内容 | 删广告条目后的原 JSON |
| fail-open | 解析失败、条目数组缺失、或单条条目结构异常时，整段原样返回；不因一条异常丢弃整页 |
| 抓包需求 | 高：无基线无法确定广告标识字段，无法开始 |

### P1 — 搜索 + 动态

#### 3.3 搜索 `bilibili.polymer.app.search.v1.Search/SearchAll`（gRPC）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`，pattern：`^https?://(grpc\.biliapi\.net\|app\.bilibili\.com)/bilibili\.polymer\.app\.search\.v1\.Search/SearchAll$` |
| 响应格式 | gRPC（HTTP/2 + length-prefixed Protobuf 帧） |
| 判定逻辑 | 最小 Protobuf 解析：按 wire 格式遍历顶层字段，定位搜索结果卡片集合，删除广告结果项，保留正常结果与全部未知字段原字节。广告判定结构参考 README 的 `RelateCard` 思路（按卡片结构判定，非按关键词）；具体字段编号与卡片定位方式待抓包确认 |
| 本地返回内容 | 改写后的 gRPC 帧（仅删除广告项，其余字节原样；未发生删除时返回原响应字节，一字节不动） |
| fail-open | 解码失败、帧长度校验失败、目标字段找不到、或改写后重编码长度异常时，原样返回；`grpc-status` 非 0 的响应不处理 |
| 抓包需求 | 高：无基线无法确定字段编号，无法开始；且依赖 §2.2 的原型验证通过 |

#### 3.4 搜索默认词 `Search/DefaultWords`（gRPC，静态响应）

| 项 | 内容 |
|---|---|
| 方法 | URL Rewrite / 原生 Mock 静态响应，不走脚本 |
| 响应格式 | 固定：HTTP 200、`Content-Type: application/grpc`、`grpc-status: 0`、5 字节空帧（格式已由上游 README 确认，可直接采用） |
| 判定逻辑 | 无（全部请求返回同一固定空响应） |
| 本地返回内容 | 5 字节空 gRPC 帧 |
| fail-open | 不适用（静态响应无解析逻辑）；若 App 行为异常（如默认词区域空白导致闪退），整条规则禁用即回退 |
| 抓包需求 | 无：格式已确认；真机验证仍须做 |

#### 3.5 动态 `bilibili.app.dynamic.v2.Dynamic/DynAll`、`DynVideo`（gRPC）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`，pattern：`^https?://(grpc\.biliapi\.net\|app\.bilibili\.com)/bilibili\.app\.dynamic\.v2\.Dynamic/Dyn(All\|Video)$` |
| 响应格式 | gRPC（HTTP/2 + length-prefixed Protobuf 帧） |
| 判定逻辑 | 最小 Protobuf 解析：删除广告动态 / 推广卡片，保留正常动态与全部未知字段原字节；具体字段编号与卡片定位方式待抓包确认 |
| 本地返回内容 | 改写后的 gRPC 帧；未发生删除时返回原响应字节 |
| fail-open | 与 3.3 相同；另：动态页含“最常访问 / 动态话题”等附属 JSON 接口（路径待抓包确认），附属接口用 JSON 脚本清空列表，解析失败原样返回 |
| 抓包需求 | 高：无基线无法开始；依赖 §2.2 的原型验证通过 |

### P2 — 播放页 + 弹幕 + 评论

#### 3.6 播放页 `bilibili.app.playurl.v1.PlayURL/PlayView`（含 `pgc.gateway.player.v2.PlayURL/PlayView`）（gRPC）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`，pattern：`^https?://(grpc\.biliapi\.net\|app\.bilibili\.com)/bilibili\.app\.playurl\.v1\.PlayURL/PlayView$` 及 pgc 变体（域名与方法名待抓包确认） |
| 响应格式 | gRPC（HTTP/2 + length-prefixed Protobuf 帧） |
| 判定逻辑 | 删除 `VideoGuide` 整条消息（README 已确认的做法）；清贴片 / 前贴广告相关字段（字段编号待抓包确认）。播放地址（playurl）字段本身不动；番剧（pgc）只处理确认是广告的字段 |
| 本地返回内容 | 改写后的 gRPC 帧；未发生删除时返回原响应字节 |
| fail-open | 与 3.3 相同，且更严格：改写后须做长度与帧完整性自检，自检不过原样返回；任何异常都不得返回截断或半改写的帧（改坏即无法播放） |
| 抓包需求 | 高：无基线无法开始；依赖 §2.2 的原型验证通过；真机验证须覆盖普通视频与番剧两种 |

#### 3.7 弹幕 `DM/DmView`、`DmSegMobile`（gRPC）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`（仅在确认有净化价值后启用），pattern 待抓包确认域名与方法名 |
| 响应格式 | gRPC（HTTP/2 + length-prefixed Protobuf 帧） |
| 判定逻辑 | 未确认。弹幕接口本身返回弹幕内容与配置，广告字段是否存在、广告弹幕如何标识，须抓包确认。若抓包证明该接口无广告内容，则本条降级为“不处理”，不写脚本、不占 MITM |
| 本地返回内容 | 抓包确认后再定；未确认前不写 |
| fail-open | 若最终实施，执行 §3.3 的通用 fail-open；弹幕分段（DmSegMobile）按段处理，单段异常只放回该段 |
| 抓包需求 | 高：无基线无法判定是否有必要做；P2 中优先级最低，可暂缓 |

#### 3.8 评论 `Reply/MainList`（gRPC）

| 项 | 内容 |
|---|---|
| 方法 | `script-response-body`，pattern：`^https?://(grpc\.biliapi\.net\|app\.bilibili\.com)/bilibili\.main\.community\.reply\.v1\.Reply/MainList$`（方法名前缀待抓包确认，此处按上游命名惯例写，须核对） |
| 响应格式 | gRPC（HTTP/2 + length-prefixed Protobuf 帧） |
| 判定逻辑 | 删除广告评论 / 推广置顶评论；判定字段（是否广告标识、置顶类型）与字段编号待抓包确认 |
| 本地返回内容 | 改写后的 gRPC 帧；未发生删除时返回原响应字节 |
| fail-open | 与 3.3 相同 |
| 抓包需求 | 高：无基线无法开始；依赖 §2.2 的原型验证通过 |

### P2 附带（低优先级，不占 P0–P2 主线）

- 番剧页活动弹窗：Map Local 返回空 JSON（路径待抓包确认）；iPad 端番剧推荐列表上方广告：Body Rewrite（jq）删 `data.payment`（做法见 `research/video.md` §5.1，字段须抓包核对）。
- 漫画 / 直播购物：模块内已有 5 条 `manga.bilibili.com` rewrite（§0），直播 `get_shopping_info` 空 JSON 待抓包确认路径后补；不重复写已有规则。

## 4. MITM 主机名清单与 HTTP/2、QUIC

### 4.1 MITM 清单（本地路线，新增部分）

| 主机名 | 用途 | 状态 |
|---|---|---|
| `app.bilibili.com` | 开屏、信息流 JSON | 已在模块 MITM 行内（§0），保留 |
| `api.bilibili.com` | JSON 业务接口 | 已在模块 MITM 行内，保留 |
| `manga.bilibili.com` | 漫画接口（已有 5 条 rewrite） | 已在模块 MITM 行内，保留 |
| `api.live.bilibili.com` | 直播相关 | 已在模块 MITM 行内，保留（实际是否需要待抓包确认） |
| `app.biliapi.net` | gRPC / JSON | 需新增 |
| `api.biliapi.net` | gRPC / JSON | 需新增 |
| `grpc.biliapi.net` | gRPC | 需新增 |
| `grpc.bilibili.com` | gRPC（候选） | 待确认：上游 Workers 版 MITM 含此域，beta 模块的 MITM 列表中无此域；以抓包确认 App 实际走哪个 gRPC 域名为准，确认后只留实际使用的，删多余的 |
| `api.vc.bilibili.com` | 动态相关（候选） | 待确认：上游 MITM 含此域；只在抓包证明动态接口走它时列入 |

新增 MITM 共 3 个确认项（`app.biliapi.net`、`api.biliapi.net`、`grpc.biliapi.net`）加 2 个待确认候选。`api.vc.bilibili.com` 与 `grpc.bilibili.com` 在确认前不列入。

### 4.2 HTTP/2（h2）

- 上游模块标注 `h2 = true`（`research/video.md` §5.2）。
- 本地路线须在真机上验证：Shadowrocket 的 MITM 对上述 gRPC 域名是否保持 HTTP/2。
- 若 Shadowrocket 强制降级为 HTTP/1.1，gRPC 接口改写不可行，P1/P2 全部阻塞（P0 的 JSON 接口不受影响，可独立上线）。
- 验证方法：先只开 MITM、不挂脚本，确认 Bilibili App 的 gRPC 接口在 MITM 下仍能正常加载；再挂原型脚本验证改写。

### 4.3 QUIC

- Bilibili App 是否对上述域名走 QUIC（UDP 443），目前未确认。
- 若抓包确认存在 QUIC 流量，须按任务书 §8.5 只针对确认的域名补 `AND,((DOMAIN-SUFFIX,<域名>),(PROTOCOL,UDP)),REJECT` 规则，强制走 TCP/TLS，否则 MITM 有旁路。
- 未确认前不写 QUIC 规则；不做全局 QUIC 拦截。

### 4.4 不 MITM 的范围

- 支付、登录认证、密码、交易类接口一律不列入（任务书 §6.2、§10.4）。
- 视频 / 音频媒体流域名不列入、不处理（任务书 §5.4：不得为过滤广告处理全部媒体流量）。
- `*.bilibili.com` 通配不使用，只列 §4.1 的精确主机名。

## 5. 许可证与安全口径

- Biliverse/ADBlock 为 Apache-2.0（本轮复核确认）。Apache-2.0 允许参考思路、独立重写、再分发，但须保留版权声明与许可证声明。
- 本提案的路线是独立重写：接口清单、MITM 主机名表、README 公开的判定思路（`RelateCard` 结构判定、`VideoGuide` 整条删除、保留未知字段、`DefaultWords` 5 字节空帧格式）可作参考；不得原样并入其 Workers 重定向代码、不得原样并入其 beta 分支脚本。
- 独立重写完成后，自有代码按 Van 定版（2026-12-10 10:59）走 MIT；`THIRD_PARTY_NOTICES.md` 中记入 Biliverse/ADBlock（Apache-2.0）为思路来源，注明“独立重写、未并入上游代码”，并记录上游提交 pin `b0051916843f269d4b377aaf177f0d9e7b12e393` 与核查日期 2026-12-10。
- 全部 API 过第三方中继的方案（`app.nanocat.cloud` / `grpc.nanocat.cloud`）明确不采用。理由：开屏、信息流、搜索、动态、播放地址、弹幕、评论等几乎全部 App API 请求（含鉴权头、观看记录、搜索词）都会先经过作者运营的第三方服务器。目前无 Van 本人明确同意的确认；如 Van 之后明确同意，需另行记录确认内容与日期，并重新评估。
- 自托管 Worker（`functions/` + wrangler 配置）同样不作为 P0–P2 的路线：自托管可行性未确认（§1.4），且即使可行，也只是把第三方服务器换成自己运营的服务器，仍不符合“本地改写、不经过中间服务器”的目标。
- 每条本地改写的 fail-open 方式见 §3 各条：解析 / 解码 / 帧校验 / 自检任一失败即原样返回；`grpc-status` 非 0 不处理；响应体超限直接放回；改写后自检不过放回原响应。任何情况下不返回截断、半改写或空响应（`DefaultWords` 的 5 字节空帧是上游确认的固定合法响应，不属于 fail-open 的例外，是正常返回）。
- 脚本不读取、不透传、不上报 Cookie、Authorization、Token、设备标识、观看记录、搜索词；不发起任何额外网络请求；不做持久化存储。

## 6. 工作量与分批

按接口分批。工作量以“接口数 / 脚本文件数 / 验证项数”计，不估算小时数（无基线时工时无法估计）。

| 批次 | 接口 | 产出（预估） | 前置条件 |
|---|---|---|---|
| P0 开屏 + 信息流 | 开屏 4 个子路径（1 个脚本）、信息流 1 个接口（1 个脚本） | 2 个 JS 文件；约 2 条 Script 登记行；MITM 零新增（域名已在行内）；QUIC 规则待确认后补 | 开屏脚本可无基线先写；信息流须抓包定广告标识字段 |
| P1 搜索 + 动态 | SearchAll、DefaultWords（静态）、DynAll、DynVideo | 1 个 gRPC 通用改写 JS 文件（搜索与动态共用最小 Protobuf 处理）+ 1 条静态响应规则；MITM 新增 3 个确认项 | 须先通过 §2.2 的原型验证；须抓包定字段编号 |
| P2 播放页 + 弹幕 + 评论 | PlayView（含 pgc 变体）、DmView、DmSegMobile、MainList | 在 P1 的通用 JS 上加 3 个方法的处理分支；MITM 零新增（复用 P1 的域名） | 须先通过原型验证；须抓包定字段编号；弹幕须先确认有无净化价值 |

合计新增：约 3 个 JS 文件（P0 两个 JSON 脚本 + P1/P2 共用一个 gRPC 脚本）、约 6–8 条 Script / URL Rewrite 登记行、MITM 新增 3 个确认主机名、QUIC 规则 0–3 条（待确认）。

### 无抓包基线时无法开始的能力

- 信息流广告标识字段（§3.2）：无基线无法写判定逻辑。
- 全部 gRPC 接口的字段编号与卡片定位（§3.3、§3.5、§3.6、§3.8）：无基线无法写改写逻辑。
- 弹幕接口是否有净化价值（§3.7）：无基线无法判定。
- gRPC 实际域名（`grpc.biliapi.net` 与 `grpc.bilibili.com` 二选一，§4.1）：无基线无法定 MITM 清单终版。
- QUIC 是否存在（§4.3）：无基线无法定规则。
- 附属 JSON 接口路径（动态话题 / 最常访问、番剧弹窗、直播购物，§3.5、§3.8 附带）：无基线无法写。

### 无抓包基线时可以开始的能力

- 开屏脚本（§3.1）：防御性写法，先写后验。
- `DefaultWords` 静态空响应（§3.4）：格式已确认，可直接写规则。
- §2.2 的两项原型验证（gRPC 往返完整性、HTTP/2 保持）：不依赖业务字段编号，可先做。

## 7. 抓包基线需求与真机验证清单

### 7.1 前置原型验证（P1/P2 开始前必须先过，不过则 P1/P2 停）

1. MITM 空载验证：只开 MITM（挂 §4.1 的确认域名）、不挂脚本，Bilibili App 首页、搜索、动态、播放、弹幕、评论全部正常加载；确认 HTTP/2 是否保持（方法：Shadowrocket 日志 / 抓包看协商结果；若看不到，记为未确认）。
2. gRPC 往返原型：对 `SearchAll` 或 `DynAll` 挂一个“只读回、原样返回”的最小脚本，确认响应体能无损往返（App 表现与不挂脚本一致、无闪退、无加载失败）。再挂一个“只删一个已知无害字段”的版本，确认改写后 App 仍正常。
3. 原型失败的判定：任一接口在挂脚本后加载失败、闪退、或返回体被破坏，即判定本地 gRPC 改写在 Shadowrocket 下不可行，P1/P2 停，只做 P0，并在提案中记录失败现象与复现条件。

### 7.2 每批的抓包基线需求

| 批次 | 基线内容 |
|---|---|
| P0 | 开屏 4 个子路径的完整 JSON 响应各 1 份（含开屏素材出现时与无素材时）；信息流首页 JSON 响应多份（含广告卡片出现时，标注哪条是广告、广告标识字段值） |
| P1 | SearchAll、DynAll、DynVideo 的 gRPC 原始帧各多份（含广告项与无广告项对照）；DefaultWords 的请求与响应各 1 份（核对 5 字节空帧格式）；附属接口（动态话题 / 最常访问）的 JSON 响应各 1 份 |
| P2 | PlayView（普通视频 + 番剧）gRPC 原始帧各多份（含贴片广告出现时）；DmView / DmSegMobile 原始帧各 1 份（确认有无广告字段）；MainList 原始帧多份（含广告评论 / 推广置顶出现时）；番剧弹窗与直播购物接口 JSON 各 1 份 |

基线采集要求：Bilibili App 为 Van 当前在用版本（版本号须记录在案）；同一接口至少采“有广告”与“无广告”对照各 1 份；基线文件不进公开仓库（含鉴权头与账号信息须脱敏后才可作测试 fixture，脱敏方式另定）。

### 7.3 真机验证清单（按批次）

P0：

- [ ] 模块加载正常，无语法报错
- [ ] 开屏广告不再出现（冷启动多次）
- [ ] 首页信息流广告卡片消失，正常视频卡片、刷新、加载更多均正常
- [ ] 开屏脚本 fail-open 验证：构造畸形响应（或临时断开脚本），App 不闪退、不白屏
- [ ] 登录、播放、搜索、动态、评论、弹幕开关等正常功能不受影响

P1：

- [ ] 搜索结果广告消失，正常结果、搜索联想、搜索历史均正常
- [ ] “大家都在搜”默认词区域表现正常（空响应不导致闪退或布局错乱）
- [ ] 动态页广告 / 推广卡片消失，正常动态、视频动态均正常加载
- [ ] gRPC 改写 fail-open 验证：接口返回异常结构时 App 原样显示，不闪退
- [ ] HD 版 / 海外版不适用（Van 只用手机版；如后续涉及，另行验证 `fixHeaders` 的 `grpc-status: 0` 补齐逻辑是否需要）

P2：

- [ ] 播放前贴片广告消失，普通视频与番剧均能正常起播、拖进度、切清晰度
- [ ] 弹幕正常显示与发送；若实施了弹幕改写，广告弹幕消失且正常弹幕不少
- [ ] 评论区广告 / 推广置顶消失，正常评论、回复、点赞均正常
- [ ] 改写后自检验证：人为构造损坏帧，脚本原样放回、App 不崩
- [ ] 长时间运行（至少 1 天日常使用）无新增闪退、无播放失败率上升

通用（每批）：

- [ ] 禁用 Bilibili 专项后，其他 App 与基础过滤不受影响（故障隔离）
- [ ] MITM 域名清单与实际触发的域名一致，无多余主机名
- [ ] 脚本无额外网络请求（抓包复核）

## 8. 待 Van 定事项

1. 是否接受“全部 API 过第三方中继”形态（目前不采用；如接受，需他本人明确确认，见 §5）。
2. P0 是否先行：开屏 + 信息流（JSON 部分）可独立上线，不等 gRPC 原型结论。
3. 抓包基线由谁采集、何时采集（无基线则 P1/P2 与信息流判定无法开始，见 §6）。
4. 弹幕接口（§3.7）是否值得做：抓包确认无广告字段则直接放弃，不占工时。

## 9. 未确认事项汇总

- 自 v0.7.5（2026-10-17）之后有无新 Release（§1.1）。
- modules/ 在 main 分支上是否仍只有 Workers 系产物；`1e3e14f` 的 diff 所属模块文件是正式版还是仅 beta 通道（§1.2）。
- `functions/` 内容与 wrangler 配置是否完整、可否自托管（§1.4，结论：未确认；且不在本路线上）。
- 上游把 `feed/index` 由 `script-request-body` 改为 `script-request-header` 的原因与请求头改动内容（§3.2）。
- Shadowrocket 下 gRPC 二进制响应的往返完整性（§2.2 第 1 点）。
- Shadowrocket 的 MITM 对 gRPC 域名是否保持 HTTP/2（§2.2 第 2 点、§4.2）。
- 全部 gRPC 接口的 Protobuf 字段编号与卡片定位方式（§3.3、§3.5、§3.6、§3.8）。
- gRPC 实际域名（`grpc.biliapi.net` 与 `grpc.bilibili.com` 二选一）、`api.vc.bilibili.com` 是否需要（§4.1）。
- Bilibili App 是否走 QUIC（§4.3）。
- 弹幕接口有无广告字段、是否值得做（§3.7）。
- `Reply/MainList` 的方法名前缀（§3.8 按上游命名惯例写，须抓包核对）。
- 各 JSON 接口的广告标识字段名与附属接口路径（§3.1、§3.2、§3.5）。

## 10. 来源

- `research/video.md` §5（Biliverse/ADBlock 调研，2026-12-10；接口清单与 MITM 主机名表的主要依据）
- https://github.com/Biliverse/ADBlock （仓库页，2026-12-10 04:03 UTC 抓取：当前提交 b005191、190 commits、147 stars、20 Releases、Apache-2.0、根目录含 `functions/`、`modules/`、`wrangler.jsonc`、`wrangler.workers.jsonc`；README：`@biliverse/protobuf`、`RelateCard`、`TabOtype.CmURI`、`VideoGuide`、`fixHeaders`、`DefaultWords` 5 字节空帧）
- https://github.com/Biliverse/ADBlock/commit/1e3e14f3cecd038d6f13ae1c6be8d78b3a427d71 （提交“修复错误”：beta 分支本地脚本引用、`feed/index` 改为 `script-request-header`、beta 模块 MITM 列表）
- `Audit/Sources.json`（Biliverse/ADBlock pin：`b0051916843f269d4b377aaf177f0d9e7b12e393`）
- `Audit/coverage-matrix.json`（Bilibili 行：暂不支持）
- `Van-ADBlock.sgmodule`（4,052 行；§0 的 8 行 bilibili 相关行实测位置：1286、2972–2976、3531、4052）
