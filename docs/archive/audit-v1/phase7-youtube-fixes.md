# 第七阶段：YouTube 修补提案（G1–G8 / P1–P6）

- 日期：2026-12-10
- 针对：第六阶段两份文件——`Audit/phase6-youtube-response-audit.md`（S1 严重项＋G1–G8 一般项＋P1–P6 提示项）与 `Audit/phase6-youtube-gaps.md`（G1–G7 缺口＋观察项 O1/O2）
- 权威依据：项目执行任务书 §9（fail-open）、§10（供应链安全）、§11（授权溯源）、§2.6（YouTube 模块经验：音乐视频后台播放已知不可解）
- 性质：只出提案，不改任何生产文件。本文件不改动 `Van-ADBlock.sgmodule`、`scripts/`、`sources/`、`build.py`、`check.py`；未运行 `build.py`；未做 git 操作；未推送；未给 Van 发消息。

## 0. 编号说明（先读，避免混淆）

两份第六阶段文件用了**两套 G 编号**，含义完全不同：

| 编号体系 | 来源 | 内容 |
|---|---|---|
| 审计 G1–G8 / P1–P6 | `phase6-youtube-response-audit.md` §8 | `scripts/youtube.response.js` 本体的问题（debug 开关、通知、路由、重序列化等） |
| 缺口 G1–G7 / O1–O2 | `phase6-youtube-gaps.md` §5–§6 | 模块层缺口（URL Rewrite 兜底、MITM、QUIC 等） |

本报告分两节逐项提案：§1 为**审计 G1–G8 / P1–P6**（响应脚本本体），§2 为**缺口 G1–G7 / O1–O2**（模块层）。任务书中“G1 的 5 条 URL Rewrite”与“G2（MITM 补 2 域）”指的是**缺口体系**的 G1/G2，见 §2。

## 0.1 总前提（适用于 §1 全部 14 项）

- `scripts/youtube.response.js` 是 132,973 字节的单行压缩 esbuild bundle，**无法做外科手术式补丁**：任何对它的改动都只能走两条路——(a) 上游 Maasea 出新构建（上游自 2026-07-19 后无更新）；(b) 下次重写（按新 schema 重新生成 Protobuf 定义并重写业务逻辑）。因此 §1 的全部 14 项都是**重写时修**，不是“现在改 bundle”。
- **后台播放逻辑已冻结**：`Si`（player 侧能力 flag 翻转，格式化行 6937–6945）与 `ji`（get_setting 侧两条伪造设置项注入，7115–7156 行）绝不动。凡修补方案触及这两段代码的，一律标“随下次重写一并修”，本阶段不建议现在动——下表“触及后台播放？”一列逐项标明。
- 音乐视频锁屏即停是已知不可解（任务书 §2.6），不在任何修补项的验收范围内；修补验收只看非音乐视频后台播放与去广告。
- 真机验证仍未做：下表“验证方法”均为建议的验证方式，不是已验证的结果。

---

## 1. 审计 G1–G8 / P1–P6：响应脚本本体（全部随下次重写一并修）

### 1.1 一般项 G1–G8

| 编号 | 问题（phase 6 定位） | 精确改动内容（重写时） | 风险 | 触及后台播放？ | 建议 |
|---|---|---|---|---|---|
| 审计-G1 | `debug` 开关实际不生效：`ai()` 解析 `$argument.debug` 但没有任何代码消费 `params.debug`；`F.isDebug` 取自从未传入的 Env 构造函数第三个参数，恒为 false（7229 行；`K.getInstance("YouTube")` 7452 行未传第三参）；仅有的无条件 `console.log` 是 `ri` 缺 key 提示与外层 catch 异常打印 | 二选一：(a) 接通——把 `params.debug` 传进 Env 构造函数第三参（或在 `ai()` 返回后显式赋值 `F.isDebug`），并把现有 `F.debug(…)` 调用点与 `ri` 缺 key 提示、外层 catch 打印都收进 debug 门内；(b) 撤下——从模块 `#!arguments` 与脚本 `argument` 里删除 `debug` 这一项，停止承诺一个不存在的功能。推荐 (a)，因为 S1 排障需要日志；但 (a) 须同时定义 debug 日志的输出上限（避免刷屏） | 低。只改参数传递与日志门，不改任何响应改写逻辑 | 否 | 随下次重写一并修 |
| 审计-G2 | 未知端点时弹系统通知：`Ki` 在 `ii` 返回 null 时调 `F.msg` 发“脚本需要更新”通知（约 7516–7524 行）；YouTube 新增任何 youtubei 端点都会触发一次；通知内容固定，不含 URL，无法定位是哪个端点 | 改为仅 debug 模式下通知（依赖审计-G1 接通）；或改为只写 `console.log` 不弹窗；通知文案若保留，须带上触发 URL（`F.request.url`）。三者可组合 | 低。只改通知触发条件；注意：通知是当前唯一的“端点新增”信号源，改成纯日志后，S1 检测须靠 `phase7-schema-drift.md` 的外部工具补位（该工具已交付） | 否 | 随下次重写一并修 |
| 审计-G3 | 路由用子串匹配：`ii`（7201 行）用 `url.includes(path)`，表中顺序决定优先级；URL 查询串里出现另一端点名会误路由；当前正确性依赖模块 pattern 的精确限定 | 改为对 URL 路径段精确匹配：取 `new URL(url).pathname`，按 `/youtubei/v1/<endpoint>` 段匹配；`reel/reel_watch_sequence` 按两段匹配；`config` 与 `log_event` 共用 handler 的现状保持不变 | 低。须回归 10 个端点的路由表（`Mi`，7188–7198 行）逐一对照；`log_event` 与 `config` 共用 `kr`/`ri` 的行为不得变 | 否 | 随下次重写一并修 |
| 审计-G4 | `ji` 与 `Si` 是“全有或全无”：`settingItems` 缺失时 `ji` 在注入第二条时抛错，整个 get_setting 端点不生效（第一条注入已做但随异常丢弃）；`playabilityStatus` 缺失时 `Si` 抛错，整个 player 端点不生效（`Ni` 的清广告也随之丢弃） | 对两个注入点分别 try/catch：`Si` 的 `pictureInPictureRender` 与 `backgroundPlayerRender` 两处写入各自兜底；`ji` 的两条注入各自兜底；任一注入失败只丢该注入，不丢整个端点（`Ni` 的清广告必须保留）。属于 fail-open 的精细化（任务书 §9.1） | 中。改动点正好在冻结逻辑上——不是改逻辑本身，是给它加错误隔离；但任何对 `Si`/`ji` 的触碰都有回归风险，须真机对照（后台播放开关是否还在、player 广告是否还清） | **是——`Si` 与 `ji` 都是后台播放注入点** | **随下次重写一并修，不建议现在动** |
| 审计-G5 | player 与 get_setting 总是重序列化：`Ai` 与 `ji` 的 `bodyChanged` 恒为 true（7086、7115 行），即使无任何改动也走一次完整 Protobuf 解码再编码；未知字段虽保留，但属于不必要的编解码开销 | 只在确实改动时回写：`Ai` 在 `Ni` 清掉东西或 `Si` 实际改了 flag 时才置 `bodyChanged`；`ji` 同理。注意 `Si` 是无条件覆盖写入，所谓“确实改动”须定义为“写入前的值与写入后的值不同”（即先读 `pictureInPictureRender` / `backgroundPlayerRender` 再决定），否则 `Ai` 永远判定为“改了”，等于没修 | 中。比较逻辑本身有成本；且“读—比—写”引入新的失败面（字段缺失时读会抛错，须与审计-G4 的 try/catch 一起做）。收益只是省一次编解码，优先级低于 G1–G4 | **是——`Ai` 的改动判定绕不开 `Si` 的写入，`ji` 本身就是后台播放注入** | **随下次重写一并修，不建议现在动** |
| 审计-G6 | `Fi` 的 shorts 正则删的不只是广告：`/shorts(?!_pivot_item)/`（7053 行）会把 `eml` 含 `shorts` 的所有信息流条目判定为广告并删除，包括正常的 Shorts 板块入口。这是“去 Shorts 板块”的行为，不只是“去广告” | 分两步：(1) 文档先行——在功能说明里写明“信息流去 Shorts 板块”是现有行为，避免误以为只是广告过滤（零代码改动，立即可以做）；(2) 行为可选化——重写时加一个与 `blockShorts` 同级的参数（如 `blockShortsFeed`），默认保持现状（删），Van 可关。注意模块头已有 `blockShorts`（只管 guide 里的 Shorts 按钮），不要复用同一个参数名，以免把“按钮”和“信息流板块”两种行为绑在一起 | (1) 零风险；(2) 低风险，但须真机确认参数关掉后 Shorts 板块回来、且广告条目仍被删（两者判定路径不同：板块靠 `eml` 正则，广告靠 `Ei`/`Ui` 的 `pagead` 扫描） | 否 | (1) 文档修正可立即做；(2) 随下次重写一并修 |
| 审计-G7 | Env 的 `fetch` 方法是死代码但保留了外发能力：Surge 分支 `Ve.fetch`（7323 行）与 QuanX 分支 `G.fetch`（7401 行）定义完整、调用为零；按任务书 §10.3 应记录在案 | 重写时直接删除两个 `fetch` 方法定义，缩小攻击面；同时删除 `$httpClient` / `$task.fetch` 的引用（只留方法定义之外的 Env 能力：`$persistentStore`、`$notification`、`$done`） | 极低。零调用点，删除不改变任何执行路径；但须 grep 确认重写后的新代码里确实无调用（防止复制粘贴带回） | 否 | 随下次重写一并修 |
| 审计-G8 | UMP/Onesie schema 已 vendored 但未接线：`youtube.ump.encrypted.*` 两个消息类型在 D、E 段中无任何引用，白占定义体积 | 重写时从生成的消息定义里剔除 `EncryptedInnertubeResponsePart` 与 `OnesieInnertubeResponse` 两个类型。注意：`ri` 从 `Config` 消息里读 `onesieHotConfig`（`mediaHotConfig` 字段）与这两个类型无关，剔除不影响 `ri` 的密钥读取 | 极低。须确认重写后的生成代码里确实无引用（以 grep 为准）；若未来要走 UMP/Onesie 解密路径，须重新引入——留一条注释说明剔除原因 | 否 | 随下次重写一并修 |

### 1.2 提示项 P1–P6

| 编号 | 问题（phase 6 定位） | 精确改动内容（重写时） | 风险 | 触及后台播放？ | 建议 |
|---|---|---|---|---|---|
| P1 | `Ei` 只检查第一条未知字段（7068 行 `d.list(l)[0]`）：首条未知字段良性、后续字段含 `pagead` 时会漏判并写入白名单 | `Ei` 改为遍历该条目的全部未知字段：任一字段 `ni(data)` 命中 `pagead` 即判广告；全部良性才判非广告；黑白名单写入以“字段号→结论”为单位逐条写（不要只写第一条）。注意 `Li`（7067 行）的调用方式不变 | 低。只扩大扫描范围；误判方向是“多删”（把含 `pagead` 的条目删掉），符合去广告目标；须真机确认信息流无正常条目被误删 | 否 | 随下次重写一并修 |
| P2 | `Pi` 与 `ji` 的注入只作用于第一个匹配节点（`ce` 回调返回真值即停，6946 行机制）：响应里若有多个 `captionTracks` 节点或多个 `categoryId` 10135 分类，只处理第一个 | `Pi`：遍历全部 `captionTracks` 节点逐一注入（回调不返回真值）；`ji`：遍历全部 `categoryId === 10135` 的分类逐一追加画中画开关。`ji` 的第二条（顶层 `backgroundPlayBackSettingRenderer`）仍只追加一次，不得重复追加（重复追加同一设置项可能导致设置页出现重复开关） | 低（`Pi` 部分）；**中（`ji` 部分）**：`ji` 的第一条注入点是后台播放开关，改遍历方式须真机确认设置页无重复项 | **是——`ji` 一半**（`Pi` 否） | `Pi` 部分随下次重写一并修；`ji` 部分同上，**不建议现在动** |
| P3 | 翻译语言表里 `und` 的值是作者署名：`Oi`（6956 行）中 `und: "@VirgilClyne"`，属作者署名混入数据字段；默认 `captionLang` 为 `off`，不触发，无实际影响 | 重写时把 `und` 的值改为合法语言名（或删除 `und` 这一项）；同时把作者署名移到代码注释里，不要留在数据表里。仅当 `captionLang != off` 时才有可观测差异 | 极低。默认 off 下零影响；开翻译时 `und` 轨的名称从署名变回正常值 | 否 | 随下次重写一并修（优先级最低，可与 P1 同批） |
| P4 | 广告缓存无上限、无过期：`YouTubeAdvertiseInfo` 的黑白名单数组只增不减（`Ei` / `Fi` 内 push，无清理），版本号 `1.0` 硬编码 | 重写时三改：(a) 缓存键版本号改为随 schema 走（如 `2.0-20260719`，schema 一变即失效旧缓存，堵住 phase 6 §6.3 的字段号复用误判）；(b) 数组设上限（如各 500 条，超了按 FIFO 淘汰最旧的）；(c) 写缓存时记一个时间戳，超 90 天未命中即清理。注意：改版本号会使全部用户缓存一次性失效重建，属于预期行为，须写进变更说明 | 低。缓存失效只会导致短期内重新学习字段号（多几次 `pagead` 扫描），不影响播放；上限与过期是纯本地行为 | 否 | 随下次重写一并修；缓存版本号策略与 S1 检测联动（`phase7-schema-drift.md` §7） |
| P5 | `Q` 函数名与行为：`Q`（289 行）是 Uint8Array → base64 编码，用于 `ri` 存储 onesie 密钥；非解码、非加密，无混淆意图 | **无改动**。仅记录：函数名短是压缩产物，不是混淆；行为已核实。重写时若用可读源码，顺手改名 `u8ToBase64` 即可，不单独立项 | 无 | 否 | 不修，仅记录 |
| P6 | 无条件 `console.log` 两处：`ri` 的缺 key 提示（约 7175 行）与外层 catch 的异常打印（7532 行）；量极小，无性能影响 | 并入审计-G1：接通 debug 开关后，这两处收进 debug 门内；debug 关时不打印。不要单独为这两行开一次改动 | 极低。日志量本来就极小；改完后排障时须记得先开 debug（否则连异常打印都看不到——须在变更说明里写明） | 否 | 随审计-G1 一并修 |

### 1.3 §1 小结

- 14 项里**真正触及冻结后台播放逻辑的只有 3 项**：审计-G4（`Si`/`ji` 加错误隔离）、审计-G5（`Ai`/`ji` 回写判定绕不开 `Si`）、P2 的 `ji` 一半。**这 3 项一律“随下次重写一并修”，本阶段不建议现在动**——理由：后台播放是 Van 正在用的功能（2026-12-10 已装 dev 版体验中），任何对 `Si`/`ji` 的触碰都须真机对照，而本任务不做真机验证。
- 其余 11 项不触及后台播放，但同样全部是重写时修：bundle 无法打补丁是硬约束，不是优先级判断。
- 若上游 Maasea 复活并出新构建：先按任务书 §16 走“拉取→固定 SHA→差异→授权→安全审计→适配→测试→候选 PR→人工审核→真机验收”，再决定本表哪些项被上游顺带修了、哪些仍须重写时修。不要拿上游新构建直接替换本地文件。

---

## 2. 缺口 G1–G7 / O1–O2：模块层（Van-ADBlock.sgmodule）

### 2.1 缺口 G1–G7

| 编号 | 缺口（phase 6 定位） | 精确改动内容（提案） | 风险 | 触及后台播放？ | 建议 |
|---|---|---|---|---|---|
| 缺口-G1 | `[URL Rewrite]` 缺 akiralereal 兜底 5 条：`&oad` reject-200、`ctier=L` 302 剥离、`s.youtube.com/api/stats/ads` reject-200、`(www\|s).youtube.com/(pagead\|ptracking)` reject-200、`s.youtube.com/api/stats/qoe?adcontext` reject-200（`sources/YouTubeAd.sgmodule` 第 17–21 行原文；模块现状：`[URL Rewrite]` 段与 YouTube 直接相关的行为 0 行） | **授权问题先行，见 §2.2**。功能提案（只写规格，不并入原文）：在 `[URL Rewrite]` 段、紧邻第 2903 行 `pagead2.googlesyndication.com/pagead/` 规则之后新增 5 条（与现有 Google 广告 rewrite 归组）：(1) 拦 googlevideo 请求里带 `&oad`（广告）参数的，`videoplayback?` 与 `dclk_video_ads` 开头路径除外；(2) 剥离 googlevideo 请求 URL 里的 `&ctier=L` 参数后 302；(3) 拦 `s.youtube.com` 与 `www.youtube.com` 下 `/api/stats/ads`；(4) 拦 `(www\|s).youtube.com` 下 `/pagead` 与 `/ptracking`；(5) 只拦带 `adcontext` 参数的 `s.youtube.com/api/stats/qoe` 上报。**以上是功能描述，不是可粘贴的规则文本**——规则文本须 Van 定授权口径后，另行起草、测试、评审 | 逐条风险（phase 6 §5 已列）：(1) 若 YouTube 把 `&oad` 用到正常播放 URL 上会误伤，或改广告参数名则失效；(2) 每次命中多一次往返，且原文正则里 `,ctier,` 一段外观异常，**须先在 Shadowrocket 下实测是否命中，不命中则此条作废，不硬上**；(3)(4) 只拦统计/广告路径，低风险；(5) 正常 QoE 上报不带该参数，设计上不影响播放质量统计，须真机确认 | 否（URL Rewrite 与响应脚本互不相干；`Si`/`ji` 不动） | **只记录授权问题，不并入、不改写后并入**。待 Van 定授权口径后，再走“起草→check.py→真机对照”流程 |
| 缺口-G2 | `[MITM]` 缺 `s.youtube.com, www.youtube.com`（第 4052 行 hostname 列表无此两项；`mitm-dropped.txt` 中无 youtube 相关条目，说明不是构建期剔除、是从未加过） | 在第 4052 行 hostname 列表、YouTube 相关主机名处（`*.googlevideo.com, youtubei.googleapis.com` 附近）追加 `s.youtube.com, www.youtube.com` | MITM 范围扩大两个域；`www.youtube.com` 是网页端主域，App 内嵌 WebView 也可能走它，解密面扩大。但只用于广告统计路径的 rewrite，不新增脚本；证书信任链不变（同一 CA）。另须对照任务书 §10.4 最小权限：这两个域是广告统计域，不是银行/支付/认证域，不触红线；但“解密面扩大”本身须 Van 知情 | 否 | **依赖缺口-G1**：没有 G1 的后三条，G2 加了也无规则可用；没有 G2，G1 的后三条对 HTTPS 不生效。两者须同批决定、同批验证（验证方法：日志确认 `s.youtube.com/api/stats/ads`、`/pagead`、`/ptracking`、`qoe?adcontext` 有 reject 记录） |
| 缺口-G3 | QUIC 规则：模块侧无 googlevideo/youtubei 的 QUIC 拦截；配置侧 `-Mac.conf` 第 85–86 行已有（`REJECT-NO-DROP`，QUIC 退 TCP） | **模块侧不补**。请协调员把“QUIC 两条随三场景配置分化原样带走”记入场景配置分化清单（当前 `-Mac.conf` 是在家/出门混用底本，三场景分化时丢一条即丢 MITM 覆盖） | 无模块改动风险；风险在配置侧遗漏 | 否 | 不提案，只记录提醒 |
| 缺口-G4 | no-worker 路线：已复核通过（`scripts/youtube.request.js` 内 `maasea` / `workers.dev` / `init-stream` / `workerUrl` grep 计数均为 0；`initplayback` 空 200 回退；phase 4 Node mock harness 5 场景已证分支行为） | 无新提案 | — | 否 | 无动作；真机回退效果待 Van 反馈（2026-12-10 12:03 已装 dev 版体验中） |
| 缺口-G5 | 翻译默认 off：已核实到字符串与调用点层面（模块头与脚本默认均为 `off`；request 脚本无翻译逻辑；response 脚本内无翻译端点 URL、无远程调用点） | 无新提案。补充：phase 6 审计（response.js 专项审计）已完成，`fetch` 字面量 3 处全部是平台适配器方法定义、无调用点，G5 的“未逐行反编译”遗留项**已由 phase 6 审计关闭**——“captionLang=off 时零额外请求”现已核实到行为审计层面，不再是未确认 | — | 否 | 无动作 |
| 缺口-G6 | log_event 的 content-encoding 处理：与 Maasea 原版一致（`kt(n)` 始终删 `content-encoding`；仅无缓存 clientKey 时才删 `x-youtube-hot-hash-data`），无新提案 | 无新提案。补充：G6 的“强制压缩下 fail-open 未确认”遗留项**已由 phase 6 审计 §5.2 回答**：Protobuf 解码失败（包括 gzip 体误当明文解码失败）会抛到外层 try/catch，走 `$done({})` 原样放行——fail-open 成立，无需另提案 | — | 否 | 无动作 |
| 缺口-G7 | 响应脚本 SHA 与 Maasea 65075cd 构建一致，schema 冻结在 2026/7/19，改版静默失效风险列为维护触发器 | 本阶段已交付检测方案，见 `Audit/phase7-schema-drift.md`（本地工具＋Actions 草案＋测试结果）。缺口-G7 在本阶段的身份从“维护触发器”升级为“有工具覆盖的触发器”，但工具的盲区（字段号、语义、get_setting/Shorts/真机）仍在，见该报告 §4 | — | 否 | 检测工具已交付；是否安装 Actions 草案待 Van 定 |

### 2.2 缺口-G1 授权问题（单独成节，绝不擅自并入）

- **来源**：5 条 URL Rewrite 原文取自 akiralereal/shadowrocket-toolkit（`dist/youtube.module`，本地留存本 `sources/YouTubeAd.sgmodule` 第 17–21 行），许可证 **GPL-3.0**。
- **任务书口径**：§11 要求每项上游资源核查原始作者、来源、许可证、修改/再分发权限、署名、Copyleft；`research/video.md` §8 第 7 项已定“GPL-3.0 资源只参考做法、不直接并入代码”。
- **本阶段的定性**：
  - 5 条规则是**短规则事实文本**（URL pattern＋动作），不是脚本代码——phase 6  gaps 报告曾据此建议“仍在 `Audit/Sources.json` 里注明来源与许可证”后并入。本阶段**不采纳“注明来源即可并入”的结论**，理由：GPL-3.0 的 copyleft 是否及于短规则文本，尚无 Van 定口径；“短＝不受 copyleft 约束”是我方的一厢情愿，不是授权结论。
  - **绝不擅自并入原文**：本报告 §2.1 缺口-G1 一栏只写了功能规格，没有给出可粘贴的规则文本。
  - **“改写后并入”也不当作已解决**：把正则换个写法再并入，仍是同一规则的衍生表达，授权问题没有消失，只是换了个形式。本报告因此只把“改写方案”写为提案（功能规格层面），不产出改写后的规则文本、不声称问题已解决。
  - **待 Van 定**：是否接受“注明来源（akiralereal，GPL-3.0）＋原样并入 5 条规则文本”；或接受“参考做法、自行重写规则文本”；或决定“不要这层兜底，只靠响应脚本”。三种口径的决定权都在 Van，不在本阶段。
  - 若 Van 定了任一并入口径，后续步骤仍须走：起草规则文本 → `check.py` 静态检查 → 真机对照验证（开关对照＋请求日志确认命中＋误伤排查，方法见 phase 6 gaps §7）→ 记入 `Audit/Sources.json`（原始作者、原始仓库、原始文件路径、来源网址、上游 Commit SHA、获取日期、文件 SHA256、许可证、改动说明、目标路径、安全审计状态、兼容性状态、测试状态、已知限制，任务书 §11 清单）。
- **附带**：即使 G1 最终不并入，`initplayback` 空回退＋响应脚本清洗仍是现有的一道防线；G1 的缺失不等于“无去广告”，等于“无第二道拦截”（phase 6 gaps §2 结论）。

### 2.3 观察项 O1/O2

| 编号 | 观察项 | 提案 |
|---|---|---|
| O1 | akiralereal 的 MITM 带 `-redirector*.googlevideo.com`（把 redirector 排除出 MITM）；本模块 `*.googlevideo.com` 把 redirector 也包进来。redirector 用于就近视频服务器重定向，是否应排除未确认；模块内没有任何脚本 pattern 匹配 redirector，排除它理论上无影响 | **不提案，只记录**。可选后续动作（须 Van 定）：在 MITM 列表里加 `-redirector*.googlevideo.com` 排除项，真机对照播放是否受影响；若无影响则保留排除（缩小解密面，合任务书 §10.4 最小权限方向），若有影响则回滚。优先级低，不随 G1/G2 同批 |
| O2 | iPhone 模块列表同时存在 `iFansClub - Youtube` 与两条重复的 `Youtube (Music) Enhance`（据 MEMORY 2026-12-10 12:03 更新，来源为 Van 的 iPhone 截图；本阶段未亲见截图）。**Van 已定先留着** | **不提案，不擅自删除**。仅列为真机验证时的怀疑对象：若出现播放异常或耗电/发热明显上升，先查是否多模块重复执行（同一 player 响应被两个 response 脚本各改一次），但不经 Van 同意不动它们 |

## 3. 汇总：什么可以动、什么必须等

| 类别 | 项 | 状态 |
|---|---|---|
| 可立即做（零代码） | 审计-G6 的文档修正（写明“去 Shorts 板块”是现有行为） | 提案已出，待协调员/ Van 定稿措辞后写入功能说明 |
| 待 Van 定授权口径 | 缺口-G1（5 条 URL Rewrite 并入与否及以何种形式）、缺口-G2（随 G1 同批） | **本阶段不并入、不改写后并入**；三种口径待 Van 选 |
| 随下次重写一并修 | 审计-G1、G2、G3、G4、G5、G7、G8、P1、P2、P3、P4、P6（共 12 项；其中 G4、G5、P2 的 `ji` 部分触及冻结后台播放逻辑） | 提案已出，重写时按表执行；重写前不动 bundle |
| 不修，仅记录 | P5（`Q` 函数名）、缺口-G3（模块侧不补 QUIC，配置侧提醒）、O1、O2 | 已记录 |
| 已关闭（phase 6 审计补完） | 缺口-G5 的“未逐行反编译”遗留、缺口-G6 的“强制压缩下 fail-open 未确认”遗留 | 见 §2.1 相应行，不再立项 |
| 已交付检测工具 | 缺口-G7 / S1 | `Audit/phase7-schema-drift.md`＋两件候选工具 |

## 4. 未做事项

- 未改动任何生产文件；未运行 `build.py`；未做 git 操作；未推送；未给 Van 发消息。
- 未做真机验证：本报告全部 14＋7＋2 项的“验证方法”均为建议，未执行；Van 正在体验 dev 版（2026-12-10 12:03 装好），反馈到后再对照。
- 未并入 GPL/AGPL 代码原文；未产出改写后的 G1 规则文本。
- 未核实 `$task` 是否存在于 Shadowrocket 运行时（phase 6 审计遗留，与本阶段修补提案无关，不展开）。
