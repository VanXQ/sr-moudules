# 第六阶段 · 阶段总报告（视频专项）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第六阶段（YouTube、Bilibili 及复杂视频平台专项净化）——审计＋提案＋构建期清理应用
- 分支：`dev/v2-rebuild`（上一 commit `1c3b5ee8`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §5.4 / §6 / §8 / §10 / §11 / §15 / §18 / §19
- 基线（本阶段开始，已核实）：`Van-ADBlock.sgmodule` SHA256 `e8e704730d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56`（4,052 行 / 275,073 字节，第五阶段终态）
- 本阶段结束：模块 4,047 行 / 274,691 字节，SHA256 `dd3494c46782d013c3ebc2b84103ce3758028268209595fa83930cb3e2839a66`（仅构建期清理 4 组，净 -5 行；其余提案、审计均未并入模块）
- 真机验证：**尚待真机验证**。Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版并启用，称体验几天再报感受/发现的广告；反馈未到。本报告所有“通过”均为静态/模拟验证，不得误读为真机验收。

## 0. 结论先行

- 四位 worker 全部完成，交付 4 个新文件（§8），生产文件改动只有构建期清理（`Van-ADBlock.sgmodule`、`build.py`、`build.log`、`Audit/coverage-matrix.json`、`research/video.md`）。
- **YouTube 响应脚本逐行审计完成**（`Audit/phase6-youtube-response-audit.md`，433 行）：132,973 字节，与上游 65075cd 构建一致；无 eval、无外发、无 Cookie/Token 访问；fail-open 成立；唯一严重项是结构性风险——Protobuf schema 冻结在 2026/7/19、无失效告警，YouTube 改版后会静默失效。后台播放机制已精确描述（`pictureInPictureRender` 字段 21、`backgroundPlayerRender` 字段 11；全文无 `miniPlayer` 字符串），代码未动。
- **YouTube 缺口**（`Audit/phase6-youtube-gaps.md`，199 行）：akiralereal 兜底 5 条 URL Rewrite 与 MITM 的 `s.youtube.com`、`www.youtube.com` 全部缺失，已出精确提案（G1/G2），未并入；QUIC 不补（配置侧已有）；no-worker 路线与翻译默认 off 复核通过。
- **Bilibili 自研路线提案完成**（`Audit/phase6-bilibili-proposal.md`，358 行）：本地脚本改写，不经过任何第三方服务器；Workers 重定向（nanocat.cloud）不采用；自托管未确认且不作 P0–P2 路线；P1/P2 取决于两项前置原型验证（gRPC 无损往返、MITM 保 HTTP/2）。
- **其他视频 App 提案完成**（`Audit/phase6-video-apps-proposal.md`，30,849 字节）：爱奇艺与优酷需求完整、可按“域名→URL Rewrite→新写 JS”推进；腾讯视频无现成底本、排最后；§5.4 九条逐条建议已出（补回 4、暂缓 2、不补 3）。
- **构建期清理 4 组已应用**（父 agent 2026-12-10 12:00 已读 build.py 全文核实并明确授权，第五阶段停摆到此为止）：build.py 新增显式去重/归一化步骤＋断言；构建两次输出字节一致；模块 [URL Rewrite] 1535→1530，净 -5 行；check.py 8/8 全过（0 warning）；diff 核实恰为规格的 5 行改动。
- 构建管线本阶段未遇安全提示。若往后再有针对 build.py/check.py 读跑的提示，按父 agent 口径：先把提示原文报给父 agent，不自行停掉整条管线。
- 需 Van 定的事项见 §6（G1/G2 授权口径、Bilibili P0 立项与原型验证、§5.4 九条、腾讯视频是否做、phase 4 的 12 项余项等）。

## 1. 四位 worker 工作汇总

### 1.1 Worker 1 — YouTube 响应脚本只读审计（`Audit/phase6-youtube-response-audit.md`，433 行，约 40KB）

- 方法：原始文件 132,973 字节、SHA256 `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`，未改动；展开后 7,534 行，`node --check` 通过；格式化中间文件在 `/tmp/yt-audit/`（`formatted.js`、`orig.js`、`body.js`、`header.txt`）。
- 结构：esbuild 打包产物。打包头 3.0%（224 行）、protobuf-ts 运行时 24.7%（1,860 行）、生成的 Protobuf 消息定义 64.3%（4,847 行，83 个类型）、Maasea 业务逻辑仅 3.8%（286 行）、Env 适配器与主入口 4.2%（317 行）。
- 逐端点（10 个端点全部走 Protobuf 解码—改字段—再编码）：browse/next/search 共用 `Tr`（按黑白名单＋`pagead` 字节扫描删信息流条目）；player 清 `adPlacements`/`adSlots`＋删 `pageadViewthroughconversion`；reel 按 `isAd` 删条目；guide 按 browseId 删按钮；get_setting 注入两条设置；get_watch 复用 player/next 逻辑；config/log_event 不改响应体，只取 onesie 的 clientKey/encryptKey 存本地。
- 后台播放机制（只描述，未改代码）：player 侧 `Si` 把 `playabilityStatus.pictureInPictureRender`（字段 21）与 `backgroundPlayerRender`（字段 11）的 ability 置 true；get_setting 侧 `ji` 注入 item 151 的布尔开关（categoryId 10135）与 `backgroundPlayBackSettingRenderer`（backgroundPlayback/download/downloadQualitySelection/smartDownload 全 true，iconType 1093）。全文**不存在 `miniPlayer` 字符串**。
- 安全：无 `eval`、`new Function`、全局 `fetch`、Cookie/Token/鉴权头访问、无主动网络请求调用。`$httpClient`/`$task.fetch` 只以方法定义存在于 Env 适配器内，全文件零调用。`$persistentStore` 只读写两个本地键（`YouTubeAdvertiseInfo` 广告缓存、`YouTubeConfig` onesie 密钥），数据不出设备。唯一读的请求头是 User-Agent（仅判 `music`）。
- fail-open：成立。外层 try/catch 兜底，任何异常、未知端点、空响应体都走 `$done({})` 返回原始响应；未知字段默认保留并回写（读 `readUnknownField: true`、写 `writeUnknownFields: true`）。
- 一致性：`scripts/` 与 `sources/` 字节相同，SHA256 与 `Audit/Sources.json` 记录的上游 commit `65075cdb388fc5e3094afd7e7314c67b243f3525` 及 akiralereal 的 pin 一致；与 `YouTube.Enhance.sgmodule` 的端点 pattern 相同，仅 script-path 由 Maasea raw 改为自有仓库 raw。
- 发现的问题：严重 1 项（S1，见 §7.1）；一般 8 项（G1 debug 开关实际不生效——`F.isDebug` 恒 false、`$argument` 的 debug 无人消费；G2 未知端点时弹系统通知“脚本需要更新”，无定位信息；G3 路由用 `url.includes` 子串匹配，依赖模块 pattern 精确；G4 `ji` 与 `Si` 是“全有或全无”，缺失字段时整个端点不生效；G5 player 与 get_setting 总是重序列化，即使无改动；G6 `Fi` 的 shorts 正则删的是整个 Shorts 板块，不只是广告；G7 Env 的两个 `fetch` 方法是死代码，但保留了外发能力；G8 UMP/Onesie 两个消息类型已 vendored 但无业务引用）；提示 6 项（P1 `Ei` 只检查第一条未知字段；P2 `Pi`/`ji` 注入只作用于第一个匹配节点；P3 翻译语言表 `und` 的值是作者署名 `@VirgilClyne`；P4 广告缓存无上限、无过期；P5 `Q` 是 base64 编码，非加密；P6 两处无条件 `console.log`）。
- 与 `research/video.md` §2 的三处出入（已写入报告 §7.3，本阶段已据此给 video.md 加勘误 §11，以构建产物实测为准）：D1 §2.3 写的 `miniPlayer.miniPlayerRender` 在构建中不存在，实际是 `pictureInPictureRender`；D2 Shorts 删除标准是 `isAd` 而非“无 overlay”；D3 browse 遍历的是 `richItemContents` 而非 `richGridContents`。
- 未做/未确认：未真机验证；未核实 `$task` 是否存在于 Shadowrocket 运行时；未核实 YouTube 服务端字段自 2026/7/19 后是否变更；未重读 `youtube.request.js`（phase 4 已覆盖）。

### 1.2 Worker 2 — YouTube 缺口分析（`Audit/phase6-youtube-gaps.md`，199 行）

- 模块内 YouTube 现状（均已精确 grep 验证，非宽泛匹配）：[Script] 3 条（3909–3911 行）、[Rule] 仅 `ads.youtube.com`（1500 行）与 `fcmatch.youtube.com`（2123 行）、[MITM] 仅 `*.googlevideo.com` 与 `youtubei.googleapis.com`、[URL Rewrite] 与 YouTube 直接相关的行为 0 行。
- 缺口清单：
  - **G1**：[URL Rewrite] 缺 akiralereal 兜底 5 条（`&oad` reject、`ctier=L` 302 剥离、`stats/ads`、`pagead/ptracking`、`qoe?adcontext`），拟按 `sources/YouTubeAd.sgmodule` 第 17–21 行原文补在第 2903 行附近。另：`ctier=L` 规则里的 `,ctier,` 一段外观异常，提案中已标注须先实测命中才保留。5 条文本注明来源为 akiralereal（GPL-3.0），建议记入 `Audit/Sources.json`——见 §7.2 授权问题。
  - **G2**：[MITM] 缺 `s.youtube.com, www.youtube.com`，否则 G1 后三条对 HTTPS 不生效，拟追加到第 4052 行 hostname 列表。
  - **G3**：模块侧不补 QUIC 规则（配置 `-Mac.conf` 第 85–86 行已有，phase 1 已定保留在配置）；三场景分化时须原样带走。
  - **G4**：no-worker 路线复核通过（Worker 相关字符串 0 次，空 200 回退），无新提案，真机回退效果待 Van 反馈。
  - **G5**：翻译默认 off 复核通过（模块头与脚本默认均为 off，request 脚本无翻译逻辑），但 response.js 未逐行反编译——本阶段 worker 1 已完成该审计（见 §1.1）。
  - **G6**：log_event 的 content-encoding 删除逻辑与 Maasea 原版一致，无新提案；强制压缩下的 fail-open 行为未确认。
  - **G7**：响应脚本 SHA 与 Maasea 65075cd 构建一致，schema 冻结在 2026/7/19，改版静默失效风险列为维护触发器，不提案。
  - **O1/O2**（观察项）：redirector 是否排除出 MITM 未确认；iPhone 模块列表有重复旧 YouTube 模块（Van 已定先留着，仅作真机异常时的怀疑对象，不擅自删除）——与 MEMORY.md 同日记录一致（iFansClub - Youtube 与两条重复的 Youtube (Music) Enhance，Van 定先留着）。
- 文件中另附了真机验证清单（生效/误伤现象对照表与逐缺口验证方法），供 Van 反馈到达后对照使用。
- 合规复核：模块 SHA256 验后仍为 `e8e70473…64a56`（4,052 行未变）；未跑 build.py、未做 git 操作、未给 Van 发消息。

### 1.3 Worker 3 — Bilibili 自研路线提案（`Audit/phase6-bilibili-proposal.md`，358 行，31,464 字节）

- 路线三句话：开屏与信息流等 JSON 接口用本地脚本改写响应，不经过任何第三方服务器；搜索、动态、播放页、弹幕、评论等 gRPC 接口用本地最小 Protobuf 解析改写，只删广告字段、保留未知字段，改坏就原样放回；MITM 只覆盖确认需要的 Bilibili 域名，HTTP/2 是否保持是 gRPC 部分能否开始的前置验证项。
- 上游复核（2026-12-10 只读核查）：Biliverse/ADBlock 公开、main 分支、当前提交 `b005191`（与 `Audit/Sources.json` 的 pin 一致）、190 commits、147 stars、Apache-2.0、20 Releases；最新 Release 仍为 v0.7.5（2026-10-17），本轮搜索未发现更新的 Release，但 Releases 页未直接读到，此点记为未确认。Workers 版仍把全部 API 流量重定向到 `app.nanocat.cloud` / `grpc.nanocat.cloud`，不采用。
- 新发现：提交 `1e3e14f` 的 diff 显示上游 beta 分支已有本地脚本形态（`BiliBili.ADBlock.response.beta.js` / `request.beta.js`），且 `feed/index` 由 `script-request-body` 改为 `script-request-header`；但该 diff 所属模块文件是正式版还是仅 beta 通道未确认，beta 脚本本身按约束未拉取、未读。提案仍以“正式版只有 Workers 产物”为准绳，同时记录了这一修正。
- 基线纠正（任务书说法与实测不符，已写入提案 §0）：任务称“模块内无任何 bilibili/biliapi 相关行”，实测 `Van-ADBlock.sgmodule` 内有 8 行相关内容——行 1286（`chat.bilibili.com` P2P 拦截）、行 2972–2976 与 3531（`manga.bilibili.com` 漫画接口 rewrite）、行 4052（MITM 行内含 `api.bilibili.com`、`api.live.bilibili.com`、`app.bilibili.com`、`manga.bilibili.com`）。这些是随规则集带入的零散项，没有 Bilibili 净化脚本，`coverage-matrix.json` 的“暂不支持”状态仍然成立。
- 提案要点：按接口逐条写了方法、响应格式、判定逻辑、本地返回内容与 fail-open 方式（P0 开屏＋信息流、P1 搜索＋动态、P2 播放页＋弹幕＋评论）；MITM 新增 3 个确认主机名（`app.biliapi.net`、`api.biliapi.net`、`grpc.biliapi.net`），`grpc.bilibili.com` 与 `api.vc.bilibili.com` 待抓包确认；`DefaultWords` 5 字节空帧格式已确认、可直接用静态响应；许可证口径为 Apache-2.0 参考思路、独立重写、自有代码走 MIT，第三方中继明确不采用。
- 最大风险（提案 §2.2、§7.1）：P1/P2 能否开始取决于两项前置原型验证——Shadowrocket 下 gRPC 二进制响应的无损往返、以及 MITM 是否保持 HTTP/2；原型失败则 P1/P2 全部停，只做 P0。无抓包基线时无法开始的能力已逐项列出（信息流广告标识字段、全部 gRPC 字段编号、弹幕有无净化价值、gRPC 实际域名、QUIC 是否存在）；无基线可先做的只有开屏防御性脚本、`DefaultWords` 静态响应和两项原型验证。
- 自托管可行性结论：**未确认**。仓库根目录确认存在 `functions/`、`wrangler.jsonc`、`wrangler.workers.jsonc`，但内容未读、未做部署测试；且即使可自托管，也只是把第三方服务器换成自己运营的服务器，仍不符合“本地改写、不经过中间服务器”的目标，故自托管不作为 P0–P2 的路线，只列为 Van 明确同意中继形态时的备选评估项。
- 约束遵守：未修改 `Van-ADBlock.sgmodule`、`build.py`、`check.py`、`scripts/`、`sources/`；未跑 `build.py`；未做 git 操作与推送；未下载、未运行上游代码。

### 1.4 Worker 4 — 其他视频 App 提案（`Audit/phase6-video-apps-proposal.md`，30,849 字节）

- 每家 App 一句话：**腾讯视频**——上游支持最弱（可莉插件已停更、fmz200 该节全部注释停用），无现成底本，须抓包先行、完全自研，排最后。**爱奇艺**——fmz200 与可莉均有完整需求（开屏走 `(kjp|t7z).cupid.iqiyi.com/mixer`，信息流/搜索走 `cards.iqiyi.com` JS 改写），域名层补 3 条后可按“域名→URL Rewrite→新写 `iqiyi.js`”推进，MITM 已齐、无需新增。**优酷**——fmz200 需求最完整（开屏走 `un-acs.youku.com` 的 `play.ups.appinfo.get`，信息流/搜索走 `acs.youku.com` mtop JS 改写），但 `c.yes` / `das.api` 两域已被 fmz200 注释停用（原因未确认），须抓包后再定；模块已有的 `acs.youku.com` poplayer 规则与 fmz200 唯一活跃 rewrite 规则逐字相同。
- §5.4 九条逐条建议：补回 4 条（`ad.mobile.youku.com`、`afp.iqiyi.com`、`api.cupid.iqiyi.com`、`msga.cupid.iqiyi.com`，均为多家现行规则库一致收录的广告域；cupid 系与开屏链路同源）；暂缓、待抓包确认 2 条（`c.yes.youku.com`、`das.api.youku.com`，fmz200 现版已注释停用，停用原因未确认）；不补 3 条（喜马拉雅 ×2：`adse.ximalaya.com`、`xdcs-collector.ximalaya.com`——模块 L3460 的 URL Rewrite 已等效覆盖，补 DOMAIN 仅省一次 TLS 握手；且喜马拉雅是音频 App，不占视频 P1 名额；`stats.chinaz.com`——站长之家网站统计 beacon，不属三家 App、不属视频广告，与本阶段无关）。
- 其他核实到的关键事实：fmz200 许可证当日核实为 **GPL-3.0**（HEAD `3e778e67`，与 Sources.json 一致），与项目 MIT 冲突，只取需求、不并入代码；其 `blockAds.plugin`（2026-11-25，16,498 行，约 730 款）是 Loon 插件，Shadowrocket 须转换；其爱奇艺 [Rule] 偏激进（含登录、推送、商城等功能域），不得照搬。可莉授权结论不变：插件本体明文禁止爬取/二次修改/公开分发，CC BY-NC-SA 4.0 只覆盖配置模板，只记需求、全部自研。模块现状不是零覆盖：[Rule] 6 条、[URL Rewrite] 5 条核心规则、MITM host 已齐，缺的是 [Script] 层响应改写；另有 4 条 [Rule]（`appcfg.v.qq.com`、`bsrv.qq.com`、`commdata.v.qq.com`、`youku-acs.m.taobao.com`）定性为未确认，须抓包核实去留；模块 L2808 的 `vv.video.qq.com/getvmind` 与 fmz200 注释停用态冲突，已列入真机验证清单。覆盖矩阵备注的“爱奇艺 38 条 / 优酷 31 条”是 phase 4 构建时按注册域修剪掉的数量（`build.log`），不是九条的数量，已在提案中澄清。
- 合规确认：只新建了提案文件；`Van-ADBlock.sgmodule` 仍为 4,052 行（md5 `db3d827e…`， worker 侧核实）、`scripts/`、`sources/`、`build.py`、`check.py` 均未动；未跑 `build.py`；未做 git 操作；未给 Van 发消息；未下载、未运行上游代码（上游均以浏览器文本抓取方式读取）。

## 2. 本阶段实际改动

### 2.1 构建期清理 4 组已应用（协调员执行，父 agent 已授权）

- 落点：`build.py` 的 [URL Rewrite] 装配完成之后（原第 602–603 行之后），新增“Phase 6 构建期清理”显式步骤，仿 phase 4 的显式删除表做法：精确字符串匹配＋断言（每条删除目标必须恰好出现一次，否则构建失败，避免来源变化时静默漏删）；滴滴两端点为原地替换（保留先出现行的位置）。
- 改动（与 `Audit/phase5-cleanup-spec.md` §5 一致）：京东删 `^https:\/\/router-app-api\.jdcloud\.com\/v\d\/board\/routerAppSplash - reject-200`（保留 `https?` 行）；拼多多删 `^https?://api\.(pinduoduo|yangkeduo)\.com/api/cappuccino/splash - reject`（保留 reject-200 行）；闲鱼删 `^https?:\/\/acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200`（保留 `(g-)?` 超集行）；滴滴 get/mget 各两行二合一为 `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/get(Ruled|Preload|PasMultiNotices) - reject-200` 与 `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/mget - reject-200`。
- 应用前核实：9 行目标行与规格逐行一致（模块行号 2358/2359/2443/2544/2673/2863/2869/2870/3603），模块 SHA256 仍为基线 `e8e70473…64a56`；应用前已备份模块与 build.py 到 `/tmp/phase6-before.sgmodule`、`/tmp/build-phase5.py`。
- 构建：`python3 build.py` 跑两次，输出字节一致；第二次输出重定向生成 `build.log`（注：build.py 本身不写 build.log，日志文件由 shell 重定向生成，此前各阶段同口径）。`build.log` 含 `[phase6-cleanup] [URL Rewrite] 1535 -> 1530 (net -5, expected -5)`。
- diff 核实（新模块 vs 应用前备份）：恰为规格的 5 行改动——2358/2359 两行原地替换为带 `^` 的 reject-200 形式；2443、2673、2869/2870、3603 共 5 行删除；其余 4,042 行一字不差。
- 未动 main 分支、未 force push、未自动合并、未创建 PR（PR 在第十阶段）。未向 Van 发消息。

### 2.2 新增文件（4 个，均为 Audit/ 提案与审计）

| 文件 | 内容 |
|---|---|
| `Audit/phase6-youtube-response-audit.md`（433 行） | youtube.response.js 只读逐行审计：结构、10 端点逻辑、后台播放机制、安全扫描、fail-open、问题清单（S1＋G1–G8＋P1–P6）、与 video.md 的三处出入 |
| `Audit/phase6-youtube-gaps.md`（199 行） | YouTube 缺口 G1–G7 与观察项 O1/O2：精确拟新增规则文本、落点、风险、真机验证清单 |
| `Audit/phase6-bilibili-proposal.md`（358 行） | Bilibili 自研本地路线：接口逐条方案、MITM 清单、分批与抓包需求、自托管评估、上游复核 |
| `Audit/phase6-video-apps-proposal.md`（30,849 字节） | 腾讯/爱奇艺/优酷需求调研、最小可行自研路线、§5.4 九条逐条建议、模块现状清点 |

### 2.3 台账与研究文件更新

- `Audit/coverage-matrix.json`：更新 6 个条目 notes（基础/开屏广告、YouTube、Bilibili、腾讯视频、爱奇艺、优酷）；条目总数 52 不变，状态计数不变（无状态迁移：implemented 13、partial 10、not_supported_yet 22、abandoned_license 4、abandoned_security 2、failed 1）。
- `research/video.md`：追加 §11 勘误（D1/D2/D3，以构建产物实测为准，§2 相应表述作废）。
- `Audit/Sources.json`：无新增条目（G1 的 akiralereal 来源已在 phase 3/4 登记为 GPL-3.0；是否并入其 5 条规则须 Van 定授权口径，见 §7.2）。
- `THIRD_PARTY_NOTICES.md`：无改动。

## 3. 计数变化（重建前后，`Van-ADBlock.sgmodule`）

| 段 | 阶段开始 | 阶段结束 | 变化 |
|---|---|---|---|
| 总行数 | 4,052 | 4,047 | -5 |
| 文件大小 | 275,073 B | 274,691 B | -382 |
| SHA256 | `e8e70473…64a56` | `dd3494c4…9a66` | 已变（仅清理 4 组） |
| [Rule] | 2,291 | 2,291 | 0 |
| [URL Rewrite] | 1,535 | 1,530 | -5 |
| [Header Rewrite] | 1 | 1 | 0 |
| [Body Rewrite] | 57 | 57 | 0 |
| [Script] | 24 | 24 | 0 |
| [Map Local] | 111 | 111 | 0 |
| MITM host | 1,154 | 1,154 | 0 |

## 4. 测试结果

### 4.1 构建与静态校验

- `python3 build.py` 跑两次，输出字节一致（SHA256 两次均为 `dd3494c4…9a66`）；断言全部通过（每条删除目标恰好出现一次、每处替换源与重行恰好出现一次、替换结果此前不存在、净变化恰为 -5）。
- `python3 check.py`：**ALL CHECKS PASSED（0 warning）**——header 字段 ok、段顺序 ok、script-path 24 条与 staged 文件一致、scripts 与 sources 字节一致、arguments 定义与使用一致、script 24 个唯一名、MITM 1,154 host（含 1 条 exclusion）、MITM denylist 扫描 clean（无银行/支付/微信 host）、MITM 每个 host 均被至少一条规则/脚本/rewrite 引用、无残留上游 script-path。
- 滴滴候选脚本 harness（phase 5 成果）本阶段未重跑（脚本未动）；`node --check` 通过的是 worker 1 的格式化中间文件，非生产脚本。

### 4.2 真机验证：尚待真机验证

- 未做真机验证：清理 4 组的「URL Rewrite 首条匹配胜出」前提（拼多多、滴滴两组的“行为不变”结论依赖该前提）、滴滴 `mget` 的 URL Rewrite 与 Map Local 同命中时的生效顺序、闲鱼窄端点 reject-dict 是否被宽泛行遮蔽、YouTube no-worker 回退实效、G1/G2 提案的命中与误伤、Bilibili 全部内容、三家视频 App 全部内容。不得将本报告的静态通过误读为真机验收。
- Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版并启用，称体验几天再报感受/发现的广告；反馈未到。反馈到达后对照 worker 2 的真机验证清单（`Audit/phase6-youtube-gaps.md`）与各提案的验证清单逐项核对。

## 5. 暂缓项及原因（只作 `Audit/` 提案留存，未并入模块）

| # | 事项 | 提案文件 | 暂缓原因 |
|---|---|---|---|
| 1 | YouTube URL Rewrite 兜底 5 条（G1）＋MITM 补 2 域（G2） | `Audit/phase6-youtube-gaps.md` | G1 为 akiralereal GPL-3.0 来源原文，须 Van 定授权口径（见 §7.2）；G2 依赖 G1 |
| 2 | Bilibili 自研本地路线（P0–P2） | `Audit/phase6-bilibili-proposal.md` | P0 开屏可先行但须抓包基线；P1/P2 取决于两项前置原型验证；是否立项由 Van 定 |
| 3 | 腾讯/爱奇艺/优酷自研路线 | `Audit/phase6-video-apps-proposal.md` | 是否覆盖这三家 App 由 Van 定；腾讯视频须抓包先行 |
| 4 | §5.4 九条已修剪域 | `Audit/phase6-video-apps-proposal.md` §5 | 逐条建议已出（补回 4、暂缓 2、不补 3），待 Van 定 |
| 5 | 滴滴 didiAds.js、微博 W-2 等 phase 5 候选成果 | phase 5 提案文件 | 仍待 Van 拍板，本阶段未擅自并入 |
| 6 | 小红书 RuCu6、jq 转 JS、携程 R-1～R-5 抓包 | phase 5 提案文件 | 仍待 Van 定（见 phase 5 报告 §6） |
| 7 | 隐私 16 条待验证、HTTPDNS 待验证项 | phase 4 遗留 | 归属或用途无法从公开资料确认，须厂商文档或抓包核实；不猜、不删，保持现状 |
| 8 | 滴滴小桔充电页去广告 | phase 4 遗留 | kelee.one 脚本拿不到也不可转载，该页净化只能日后独立重写；是否立项由 Van 定 |

## 6. 需 Van 定的事项清单

### 6.1 YouTube（本阶段新增）

1. **G1/G2 是否并入**：URL Rewrite 兜底 5 条＋MITM 补 `s.youtube.com`、`www.youtube.com`。其中 G1 的 5 条为 akiralereal GPL-3.0 来源原文——授权口径须 Van 定（见 §7.2）：原样并入并记 GPL-3.0 来源、改写后并入、或不并入。
2. **`ctier=L` 规则的外观异常**：提案中 `,ctier,` 一段须先实测命中才保留。
3. **S1 的 schema 失效告警**：是否立项做“schema 漂移检测”（定期比对 YouTube 字段、失效时告警），还是只记为维护触发器、靠 Van 反馈发现。
4. **G1–G8/P1–P6 的修补**：一般项（如 debug 开关不生效、Env 死代码 fetch 方法、 shorts 正则删整个板块）是否随下次 YouTube 脚本重写一并修，还是维持原状不动（后台播放逻辑冻结的前提下，这些修补是否算“动后台播放代码”以外）。

### 6.2 Bilibili

1. **P0 是否立项**：开屏防御性脚本＋`DefaultWords` 静态响应（无基线可先做的两项）＋两项原型验证（gRPC 无损往返、MITM 保 HTTP/2），是否现在开工。
2. **抓包基线授权**：信息流广告标识字段、全部 gRPC 字段编号、弹幕净化价值、gRPC 实际域名、QUIC 是否存在——须 Van 在 iPhone 上跑 dev 模块提供日志或由本地 agent 协助（云端无法代抓）。
3. **自托管 Worker 是否彻底排除**：提案结论是不作 P0–P2 路线、只列为 Van 明确同意中继形态时的备选；Van 是否认同该排除。
4. **beta 分支本地脚本**：上游 beta 已有本地脚本形态，是否值得跟进核实（须拉取 beta 脚本读源码，当前未读）。

### 6.3 其他视频 App 与 §5.4 九条

1. **是否覆盖腾讯/爱奇艺/优酷**：三家是否都做、还是只做爱奇艺＋优酷。
2. **腾讯视频是否做**：投入最大、最不确定，须抓包先行、完全自研。
3. **§5.4 九条**：补回 4 条（`ad.mobile.youku.com`、`afp.iqiyi.com`、`api.cupid.iqiyi.com`、`msga.cupid.iqiyi.com`）、暂缓 2 条（`c.yes.youku.com`、`das.api.youku.com`，待抓包）、不补 3 条（喜马拉雅 ×2、`stats.chinaz.com`）——是否按此执行。
4. **喜马拉雅是否单独立项**：音频 App，不占视频 P1 名额；如要做须另立项。
5. **`stats.chinaz.com` 是否纳入隐私层**：站长之家统计 beacon，与视频广告无关。

### 6.4 Phase 4/5 的余项（仍待定，本阶段未改其中未决部分）

ads.google.com 是否继续拦、Apple 遥测 2 条保留、e.crashlytics 定性、play.googleapis.com 定性与 iOS 保留、隐私误伤 4 条删除的回滚可能、滴滴小桔充电页是否立项、滴滴 4 项＋U-1/U-2、微博 W-1/W-2、携程 R-1～R-5 抓包授权、小红书 RuCu6 与 jq 转 JS、真机验证——仍按 phase 4/5 报告 §6 待定（其中 youtube.response.js 逐行审计已在本阶段完成，不再待定）。

### 6.5 构建与仓库

1. **仓库自包含问题**（phase 4 遗留）：`build.py`、`check.py`、`sources/`、`reference/`、`build.log`、`mitm-dropped.txt`、`scenes/` 从未入仓；仓库目前不能仅凭自身内容复现构建，是否纳入待后续阶段决定。
2. **构建管线口径**（已定，不再待定）：父 agent 2026-12-10 12:00 已读 build.py 全文核实——它只是本地组装脚本（读 sources/＋reference/，写模块＋scripts/ 副本＋mitm-dropped.txt，无网络、无凭证），明确授权后续阶段继续读跑；local-agent-prompt.md 不在云端协调员任务内、永不照它行动。

## 7. 已知问题与注意事项

### 7.1 S1 — YouTube schema 冻结且无失效告警（结构性风险，非代码漏洞）

- Protobuf 定义冻结在 2026/7/19，上游自 2026-07-19 后无更新；无版本校验、无失效检测，YouTube 改版后去广告与后台播放会静默失效；叠加 `adCache` 按字段号持久化，字段号复用后误判持续存在。
- 缓解方向：立项做 schema 漂移检测（§6.1 第 3 项），或至少在每次 Van 反馈“广告又出来了”时先查 schema 而不是先加规则。

### 7.2 G1 的 GPL-3.0 授权问题

- G1 的 5 条 URL Rewrite 文本取自 `sources/YouTubeAd.sgmodule`（akiralereal，GPL-3.0）。5 条均为短小功能性 pattern（域名＋路径＋动作），但项目口径是 MIT、不并入 GPL/AGPL 代码（Van 2026-12-10 10:59 定），原样并入须 Van 明确拍板授权口径；否则应改写表述后并入，或不并入。本阶段未并入，只作提案。

### 7.3 Van 真机试用进行中

- Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版并启用，称体验几天再报感受/发现的广告；iPhone 模块列表另有 iFansClub - Youtube 与两条重复的 Youtube (Music) Enhance，Van 定先留着（与 worker 2 的 O2 一致）。反馈未到之前，本阶段不预判试用结果；反馈到达后纳入第七阶段考量。
- 注意：Van 试用的是本次推送前的 dev 版（1c3b5ee8，4,052 行）；本次推送后 dev 版为 4,047 行（仅清理 4 组，预期行为不变）。如他反馈的广告现象与清理行相关（京东/拼多多/滴滴/闲鱼开屏），须先确认他装的是哪一版。

### 7.4 构建顺序风险（phase 5 遗留，跨阶段注意）

- [Rule] 段是多源分块拼接、不是全局有序表；v2 域名层输入的 A 节是类型分块（DOMAIN-SUFFIX 升序在前、DOMAIN 升序在后）。任何显式增补的 DOMAIN 形式规则，若依赖“排在某条 DIRECT 行之前”，都可能因构建顺序而到货即死。后续凡涉及规则顺序的提案，必须像微博 W-2 一样改写为可由排序本身保证的形式，或在构建后断言行号顺序。

### 7.5 其他

- 微博脚本 4 项问题（eval、未调用的联网能力、无 try/catch、非法 JSON 返回）留待下次重写时修，本阶段不改文件。
- 携程第 3,867 行 jq 为死规则且与无许可证来源逐字一致：走整端点拦截路线时随死规则删除、风险同步消除；走精细 jq 路线时须重写。
- 小红书 jq 35 条目前应视为大概率静默失效（Body Rewrite/jq 无官方确认），转 JS 后行为会变，必须逐端点真机验证。
- `metrics.icloud.com` / `metrics-config.icloud.com` 仍为配置与模块双处 REJECT（phase 4 遗留说明不变）。
- Bilibili 模块内 8 行零散项（P2P 拦截、漫画接口、MITM 行）与净化无关，不得误读为“Bilibili 已部分支持”。

## 8. 改动文件清单

| 文件 | 改动 |
|---|---|
| `Audit/phase6-youtube-response-audit.md` | 新增（433 行） |
| `Audit/phase6-youtube-gaps.md` | 新增（199 行） |
| `Audit/phase6-bilibili-proposal.md` | 新增（358 行） |
| `Audit/phase6-video-apps-proposal.md` | 新增（30,849 字节） |
| `Audit/Reports/phase6-report-2026-12-10.md` | 本文件 |
| `Audit/coverage-matrix.json` | 更新 6 个条目 notes；总数 52、状态计数不变 |
| `research/video.md` | 追加 §11 勘误（D1/D2/D3） |
| `Van-ADBlock.sgmodule` | 构建期清理 4 组：4,052 行 → 4,047 行，SHA256 `e8e70473…64a56` → `dd3494c4…9a66` |
| `build.py` | 新增 Phase 6 清理步骤（显式删除表＋原地替换＋断言） |
| `build.log` | 重新生成（含 phase6-cleanup 行） |
| 未动 | `scripts/`、`sources/`、`Audit/Sources.json`、`THIRD_PARTY_NOTICES.md`、main 分支 |

## 9. 推送与回滚

- 推送：本阶段改动作为有意义的 commit 推到 `dev/v2-rebuild` 分支（推送前 HEAD 已核实为 `1c3b5ee8`，与基线一致，未发现 Mac 侧写入；新增路径经远端核实均不存在，`coverage-matrix.json` 与 `research/video.md` 的远端内容经 blob SHA 核实与本地改前内容逐字节一致）。本次推送的 commit SHA：`f486ceef588991fa2669e31f7c3369782b5fa6dd`（读回核实：分支 head 已为该 commit，父 commit 为 `1c3b5ee8`；远端模块 blob SHA `d2bcacfa…` 与本地一致）。
- 随后以单独 commit 推送本报告（补 §9 的 SHA），该 commit SHA 见同步记录。
- 回滚：模块可回滚到上一版 SHA256 `e8e704730d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56`（4,052 行）；任一提案/审计文件均可单独删除回滚；`coverage-matrix.json` 的 6 条 notes 更新可单独还原；`research/video.md` 的 §11 勘误可单独删除；`build.py` 的清理步骤可单独删除（删除后重建即回到 4,052 行版）。

## 10. 协作口径：云端与 Mac 侧两边怎么写（Van 2026-12-10 11:37 定）

- 同一个仓库、两种写法：本地 Mac 的 agent 也参与 `sr-moudules`，到 Mac 上 pull 下来、远程走同一个 GitHub 仓库协作。分工是：**云端这边（第六阶段）在 `dev/v2-rebuild` 上直接写**；**Mac 侧从 `dev/v2-rebuild` 另开自己的分支、走 PR 给 Van 审**，不直接动 main、不直接推 `dev/v2-rebuild`。
- 约束两边一样：不 force push、不改历史、不发未经审核版本、不建境外 `.conf`。
- 推送纪律：同一个分支上现在有了第二个写手，push 前必须先查 HEAD（用 connector 查 `dev/v2-rebuild` 当前 HEAD）。若 HEAD 已不是推送前核实的基线（即对方已推了东西），不要强行覆盖：先把远端新状态拉下来核对、把自己的改动合到最新基线上再推；合并不了或有冲突解决不了的，停下来汇报，不要 force push、不要重写历史。
- 本次执行情况：阶段改动推送前 HEAD 核实为 `1c3b5ee8`，与基线一致，未发现 Mac 侧写入；本段为协作口径执行情况，随报告一并推送。
