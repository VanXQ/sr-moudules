# 第七阶段 · 阶段总报告（功能增强）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第七阶段（通用功能增强）——调研＋提案＋候选脚本，模块零改动
- 分支：`dev/v2-rebuild`（上一 commit `bf40aaa0`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §5.5 / §6.4 / §8 / §9 / §10 / §11 / §15 / §19
- 基线（本阶段开始，已核实）：`Van-ADBlock.sgmodule` SHA256 `dd3494c46782d013c3ebc2b84103ce3758028268209595fa83930cb3e2839a66`（4,047 行 / 274,691 字节，第六阶段终态）
- 本阶段结束：模块 4,047 行 / 274,691 字节，SHA256 `dd3494c4…9a66`（未变；本阶段只产提案、审计与候选脚本）
- 真机验证：**全部未做**。Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版（1c3b5ee8，4,052 行）并启用，称体验几天再报感受/发现的广告；反馈未到。本报告所有“通过”均为静态/模拟验证，不得误读为真机验收。

## 0. 结论先行

- 四位 worker 全部完成，交付 5 份报告＋6 个候选文件（§8）；**生产文件零改动**（模块、build.py、check.py、scripts/、sources/ 均未动；build.py 未跑）。
- **双语字幕自研可行**（`Audit/phase7-dualsubs.md`）：DualSubs 机制核实为拦截 timedtext、用 YouTube 自身 `tlang` 端点取翻译轨再合并——默认路径不接第三方翻译 API、无需 Key；候选脚本 `Audit/phase7-proposals/dualsubs.js`（自写 MIT，202 行）harness **55/55 通过**。定位只能是独立可选模块（§8.6：在线字幕翻译不进常驻核心），须新增 MITM `www.youtube.com`、`m.youtube.com`；待 Van 定是否要＋真机验证。iRingo 口径确认不变（独立模块，不并入）。
- **URL 追踪参数清理：全网去 utm 做不到**（`Audit/phase7-url-clean.md`）：HTTPS 的 path/query 在 TLS 内，不解密就看不见；只有已 MITM 的 host 才能改写 query。能做的只是 host-scoped 窄功能：候选规则 17 条（自写 MIT），模拟 **64/64 通过**；Tier 1（微博/小红书，MITM 已有）待 V-1 真机验证（`$1` 捕获引用在模块 1,603 行 URL Rewrite 中 0 行先例，协调员复核确认），Tier 2 须 Van 逐域批 MITM。**链接净化用 URL Rewrite 做不到**（短链目标只在服务端；编码跳转 `$1` 不解码；加密包装连 JS 也解不开），维持暂不支持，不再立项。
- **营销通知过滤在模块层基本无解**（`Audit/phase7-marketing-notifications.md`）：锁屏远程推送只能经 APNs 下发，非越狱真机上 MITM 对 `courier.push.apple.com:5223` 的 Apple 二进制协议连接无效，代理看不到任何一条推送的标题、正文与分类字段；直接拦截整个 APNs 是任务书 §14 明文禁止的。模块唯一能碰的是应用内消息中心与推送配置类业务接口；11 个 App 中仅京东 `lite_SmartPush` 有一条上游留下的业务接口线索（五项全未知，须抓包证实）；其余走官方开关＋系统设置（报告已给出立即生效的操作建议排序）。
- **S1 漂移检测只能做到“冒烟报警”，做不到“证明没漂移”**（`Audit/phase7-schema-drift.md`）：无 Van 设备、无登录态条件下只能拿到 JSON 形态的公开响应，看不到 Protobuf 字段号与 wire type。候选工具 `Audit/phase7-proposals/yt_schema_drift_check.py`（Python 3 纯标准库）`--live` 实测 6 项 5 PASS＋1 INFO，退出 0；Actions 草案 `yt-schema-drift.yml`（DRAFT，未安装，三个 Action 全部钉死完整 SHA）。
- **YouTube 修补提案完成**（`Audit/phase7-youtube-fixes.md`）：审计 G1–G8/P1–P6（14 项）全部“随下次重写一并修”（bundle 132,973 字节单行压缩包无法打补丁）；其中触及冻结后台播放逻辑的 3 项（审计-G4、审计-G5、P2 的 `ji` 一半）已逐项标注“不建议现在动”。缺口-G1（5 条 URL Rewrite，akiralereal GPL-3.0）**只记录授权问题，未给出可粘贴的规则文本**；“改写后并入”也不当作已解决；三种口径待 Van 定。缺口-G2 依赖 G1，须同批决定、同批验证。
- 需 Van 定的事项见 §6（双语字幕是否要、URL 清理 Tier 2 逐域 MITM、京东候选是否立项、G1/G2 授权口径、S1 工具与 Actions 草案是否安装、phase 6 的余项等）。

## 1. 四位 worker 工作汇总

### 1.1 Worker 1 — 双语字幕（`Audit/phase7-dualsubs.md`，20,581 字节）

- 上游核实（2026-12-10 实抓）：DualSubs/Universal（1,410 stars，Apache-2.0，头提交 `c30268c`）、DualSubs/YouTube（541 stars，Apache-2.0，头提交 `037dce0`，最新发布 **v1.6.0，2026-10-11**），全系单维护者 VirgilClyne。Universal 最新版本号因 GitHub API 当次返回 403 未能复核，沿用第二阶段 v1.8.3 / 2026-11-03，已记录。
- 机制核实：拦截 `/youtubei/v1/player`＋`/api/timedtext`，Translate 模式由响应脚本自行向 YouTube 自身 `tlang` 端点取翻译轨再合并——**默认路径不接第三方翻译 API、无需 Key**，这是自研可行性的关键。配置链（在线设置站＋BoxJS＋Rollup bundle）重且不可审计，拒绝直接采用。
- “未测试”出处已逐字核实：Eugene-Prime/YouTube-subtitle README 平台状态表——Surge 已在 iOS 实机测试，**Shadowrocket `.srmodule` 明确标注 Untested**；另上游仓库内 srmodule 是 v1.3.4 过期产物（发布资产已是 v1.6.0），不能直接取用。
- 现状核实：模块已有单语翻译（`youtube.response.js` 的 `Pi()`，模块头参数 `字幕翻译语言` 默认 off，向 player 响应注入 `&tlang=` 翻译轨并设为默认）——那是单语替换，不是双语；双语是新功能，但与之**二选一互斥**（该参数开时候选脚本见 `tlang` 即透传，不破坏）。
- 候选脚本 `Audit/phase7-proposals/dualsubs.js`（202 行，自写 MIT，IIFE＋`$done` 恰一次）：只挂 timedtext 响应，不碰 player 响应，与冻结的 `youtube.response.js` 无改写冲突；翻译只发同源 tlang 请求；须新增 MITM `www.youtube.com`、`m.youtube.com`（现模块未含）；不读 Cookie/Token 的代价是 tlang 更易 529（fail-open 回原文，已明示 trade-off，不绕过）。
- 测试（真实跑出，Node v24.22.1）：`node dualsubs.test.js` **通过 55，失败 0**（exit 0）。覆盖正常合并、仅译文、`tStartMs` 对齐、11 类透传、超时兜底（永不返回的翻译请求约 50ms 后透传，`$done` 恰一次）、翻译请求检查（同源、带 timeout、无 headers）、去注释静态扫描（无 eval/new Function/`$persistentStore`/`$notification`/Cookie/Authorization）。**协调员独立重跑一致（55/0，exit 0）。**
- iRingo 口径确认不变：Van 已在用独立 iRingo 天气/定位/TV 模块，不并入本体系；本次未做任何合并工作。
- 卡点：真机验证缺口（fmt 是否确为 json3、SR 内 `$httpClient`＋`setTimeout` 竞态、529/超时回退、故障隔离、MITM 新增后无异常）全部未做；Universal 最新发布版本号未复核；无 Cookie 的 tlang 请求更容易 529（合规与成功率的 trade-off，是否放宽须 Van 定）。

### 1.2 Worker 2 — URL 追踪参数清理＋链接净化（`Audit/phase7-url-clean.md`，36,755 字节）

- 核心发现：**“全网去 utm”在 Shadowrocket 下做不到。** HTTPS 的 path/query 在 TLS 内，不解密就看不见；只有列入 `[MITM]` 的主机名才能改写 query。通用规则对未 MITM 的域是静默失效，不是误伤，是零效果。
- 能做的只是 host-scoped 窄功能，17 条候选规则，分两层：Tier 1（可试点，无需新增 MITM）：微博 `wm`、小红书 `xhsshare/appuid/apptime`——两家 Web 域已在模块 MITM（1,154 个主机名中实测确认）；Tier 2（须 Van 逐域批 MITM）：淘宝/天猫 `spm` 族、YouTube `si`、X `s`、B 站分享族——四家 Web 域均不在 MITM。每族 2 条规则覆盖全部 4 个位置（A=首位/唯一，B=中间/末位），动作 302，含多追踪参数的 URL 靠 302 链逐跳剥离。
- **链接净化（短链展开、营销跳转 unwrap）用 URL Rewrite 做不到，已证伪：** 短链目标只存在于服务端；`google.com/url?q=`、`link.zhihu.com/?target=` 的目标是百分号编码，`$1` 不解码，302 过去是坏链；加密型包装（淘宝客、京东联盟）连 JS 也解不开。候选文件为此 0 条规则，只写原因。
- 许可证：没有一家上游规则文本可直接抄。AdGuard GPL-3.0、ClearURLs LGPL-3.0、adfilt Dandelicence（非标准自定义许可证，全文实读）、Neat URL/Linkumori 许可证未核实、Brave/Firefox 清单 MPL-2.0——全部只取参数名需求，正则全部自写，候选文件为 MIT。
- 抖音 0 条规则：分享走 `v.douyin.com` 路径短链（无法展开），视频页 `a_bogus`/`msToken` 是反爬签名，碰了就坏。
- 测试（真实跑出）：`python3 url-clean.test.py` **64 通过 / 0 失败**，最大 4 跳，无循环。strip 39 条、keep 23 条、性能探针 2 条（4,821 字符长 query 全规则扫描 0.5–1.0 ms，无灾难性回溯）。两条“有意不动”的 keep 用例锁定的是机制边界本身：fragment 中间位置不剥离、大写 `UTM_SOURCE` 不剥离（fail-closed）。**协调员独立重跑一致（64/0，最大跳数 4，无循环）。**
- 卡点（须 Van 定夺）：V-1（最大单点风险）：`$1/$2` 捕获引用在 SR `[URL Rewrite]` 中 0 行先例——模块 1,603 行 URL Rewrite 全是无捕获引用的规则，57 条 302 全是整站重定向。Surge 手册支持 `$1`，但 SR 是否实现未证实；若不支持，17 条规则整体 inert。**协调员复核确认：`[URL Rewrite]` 段内 `$1` 出现 0 次（grep 实测）；非注释行 1,531 行（worker 报告的 1,603 行为原始行跨度，含注释/空行）。** 建议下一步先做 V-1 单条规则真机验证，成本最低、决定整组生死。Tier 2 须 Van 逐域批 MITM（为去分享链接追踪参数而解密整域 Web 流量，与任务书 §8.4 最小化 MITM 原则有张力）。302 链代价与 POST 风险（每参数一跳；POST 经 302 会变 GET）。

### 1.3 Worker 3 — 营销通知过滤（`Audit/phase7-marketing-notifications.md`，30,898 字节，211 行）

- 结论：**营销通知过滤在模块层基本无解，根因在投递链路，不在规则多少。** 锁屏远程推送只能经 APNs 下发（服务端 → `api.push.apple.com:443` → 设备 `apsd` 与 `courier.push.apple.com:5223` 的长连接，Apple 二进制协议＋设备证书认证）。非越狱真机上 Shadowrocket 的 MITM 对此连接无效（解密需越狱＋SSL Kill Switch＋mitmproxy 改 ALPN，Leith 2026 论文实测）；代理看不到任何一条推送的标题、正文与分类字段，按内容“只拦营销、不拦正常”没有技术落点。直接拦截整个 APNs 是任务书 §14 明文禁止的，且杀死的是全部通知。
- 模块唯一能碰的是应用内消息中心与推送配置类业务接口（App 运行时主动拉取的消息列表、注册/配置接口），它们只影响应用内红点与列表清净，不影响锁屏推送是否到达。两者必须严格区分。
- 三家重点上游均无此方向实现：可莉 275 条覆盖地图中无营销推送过滤插件（站方首页明文“禁止爬取、二次修改及公开分发”，本次未再爬站内页）；fmz200（6,543 文件）唯一的 push 相关项是 PushPlus 转发服务的去广告，与本方向无关；iab0x00（117 文件）零 push 相关文件。
- 11 个 App 评估：10 个无模块路径（油管除外——官方开关已足够细），仅京东 `lite_SmartPush` 有一条上游留下的业务接口线索（`api.m.jd.com/client.action?functionId=lite_SmartPush`，仅存于 `sources/adlite.module`，未进生产模块），且响应结构、分类字段、是否在用五项全未知。微博的应用内推送接口已有覆盖（`push/daily`、`push/info`），无新增工作，只剩基线验证。
- 不需要模块也能解决的部分很大：App 内通知分类开关＋ iOS 系统级工具（按 App 关闭、通知摘要、专注模式）已能覆盖绝大多数需求，且是唯一能真正减少锁屏营销推送到达量的手段。报告已诚实写出这一点，并给了 Van 立即生效的操作建议排序。
- 未写候选脚本（无抓包基线，写了也无法验证）。模块内事实已核实：`gw5/gw6.push.mcp.weibo.cn` REJECT（第 1,552–1,553 行）、`push/daily`/`push/info` reject-dict 与空 JSON、`show_push_splash_ad=false`（`scripts/weibo_launch.js:20`）、`push/active` 与 `addlog_batch` 在模块内零命中、京东 `lite_SmartPush` 在生产模块内零命中。
- 卡点：7 个 App 的 App 内开关路径未核实（京东、小红书、美团、闲鱼、滴滴、携程、微博）；抖音/淘宝/拼多多的开关路径引自二手操作指南（已标注“未真机核实”）；微博 `gw5/gw6.push.mcp.weibo.cn` REJECT 的实际影响未知（是否影响正常推送到达、有无重试），须按 phase 5 已有的基线测试计划验证；若正常推送已受损，应优先考虑放行而非继续净化。

### 1.4 Worker 4 — S1 漂移检测＋YouTube 修补提案（`Audit/phase7-schema-drift.md` 17,493 字节；`Audit/phase7-youtube-fixes.md` 25,115 字节）

- S1 检测设计：**只能做到“冒烟报警”，做不到“证明没漂移”**——冻结的 `youtube.response.js` 解的是 Protobuf 二进制，而无 Van 设备、无登录态条件下只能拿到 JSON 形态的公开响应：JSON 里看不到字段号与 wire type，看不到 `get_setting` / Shorts / onesie 路径，也看不到真机实效。一次 PASS 不等于脚本仍有效；它的价值是把“上游动了”和“顶层结构大改”变成定时告警，把 S1 从“完全静默”降级为“部分可观测”。
- 候选工具 (a) 本地定时检查工具 `Audit/phase7-proposals/yt_schema_drift_check.py`（Python 3 纯标准库 v1.0.0）：6 项检查（本地完整性、上游 Maasea HEAD、watch 页形态、browse/search 形态、Innertube player 仅 INFO）。**协调员独立复核：`--help` / `--dry-run` 均通过，退出 0，打印 6 步计划＋7 条 NOT CHECKABLE。**
- 测试（真实跑出）：`--live` 实测（2026-12-10）6 项中 5 PASS＋1 INFO，退出 0——本地完整性 SHA 与钉住值一致、上游 Maasea HEAD 仍是 `65075cd`（2026-07-19，无移动）、watch 页 `status OK`、browse/search 壳结构完整。实测抓出两个 bug 并已修复（`--module-root` 默认值算错一层；`adPlacements` 缺失误判 WARN，已改为只记录、不判定——同一视频数分钟内一次有、一次无，系广告竞价导致）。`--live --json`＋基线往返、`py_compile` 全部通过。两个实测发现已写入设计：直接 Innertube player 端点从数据中心出口对全部视频一律返回 `UNPLAYABLE`（watch 页则正常），故该探针只记 INFO、永不 FAIL；browse 首页首屏只有 `richSectionRenderer`、无 `richItemRenderer`，脚本接受任一存在即 PASS。
- 候选工具 (b) Actions 草案 `Audit/phase7-proposals/yt-schema-drift.yml`（DRAFT，未安装；`contents: read`；三个 Action 全部钉死完整 SHA，2026-12-10 经 GitHub API 实时核实：checkout `11d5960a…`、setup-python `a26af69b…`、upload-artifact `ea165f8d…`；不自动部署、不自动建 issue、不自动合并）。取舍：先用 (a)，基线稳定后再由 Van 定是否安装 (b)——(b) 的唯一增量价值是“不用人记得跑”，检测能力与 (a) 完全相同。
- 修补提案：审计 G1–G8/P1–P6（14 项）全部“随下次重写一并修”（bundle 无法打补丁）；触及冻结后台播放逻辑的有 3 项（审计-G4 `Si`/`ji` 错误隔离、审计-G5 `Ai`/`ji` 回写判定、P2 的 `ji` 一半），已逐项标注“不建议现在动”。缺口-G1 只记录授权问题，绝未并入（未给出可粘贴的规则文本；“改写后并入”也不当作已解决；三种口径待 Van 定）。缺口-G2 依赖 G1，须同批决定、同批验证。缺口-G5/G6 的两项 phase 6 遗留（“未逐行反编译”、“强制压缩下 fail-open 未确认”）已由 phase 6 审计本身关闭，不再立项。观察项 O1（redirector 是否排除出 MITM）只记录、不提案；O2（iPhone 重复 YouTube 模块，Van 已定先留着）不提案、不擅自删除。
- 卡点：GitHub Actions 运行器出口未知（安装后第一次运行须人工看结果——若 Actions 出口也被 YouTube 限流，watch 页检查可能误 FAIL）；检测盲区无法消除（字段号复用、字段改语义这两类最致命的漂移，任何无登录态的外部工具都看不见；最终仲裁永远是 Van 真机观察＋phase 6 §6.4 征兆清单）。

## 2. 本阶段实际改动

### 2.1 生产文件：零改动

- `Van-ADBlock.sgmodule`：4,047 行 / 274,691 字节，SHA256 `dd3494c4…9a66`，与阶段开始基线一字不差（协调员核实）。
- `build.py`、`check.py`、`scripts/`、`sources/`：均未动；`build.py` 本阶段未跑（无模块改动可构建；`check.py` 上次通过状态仍为 phase 6 的 8/8 全过）。
- 未动 main 分支、未 force push、未自动合并、未创建 PR（PR 在第十阶段）。未向 Van 发消息。

### 2.2 新增文件（11 个，均为 Audit/ 提案、审计与候选）

| 文件 | 内容 |
|---|---|
| `Audit/phase7-dualsubs.md`（20,581 字节） | 双语字幕调研＋自研可行性＋真机验收清单＋溯源 |
| `Audit/phase7-proposals/dualsubs.js`（202 行） | 双语字幕候选脚本（自写 MIT），harness 55/55 |
| `Audit/phase7-proposals/dualsubs.test.js`（213 行） | dualsubs Node harness |
| `Audit/phase7-url-clean.md`（36,755 字节） | URL 追踪参数清理＋链接净化调研＋机制分析＋验证清单 |
| `Audit/phase7-proposals/url-clean.rules`（17 条） | URL 追踪参数清理候选规则（自写 MIT，分 Tier 1/2） |
| `Audit/phase7-proposals/url-clean.test.py` | URL 清理 Python 模拟器，64/64 |
| `Audit/phase7-marketing-notifications.md`（30,898 字节） | 营销通知过滤机制分析＋逐 App 评估＋操作建议 |
| `Audit/phase7-schema-drift.md`（17,493 字节） | S1 漂移检测方案设计＋候选工具＋测试结果 |
| `Audit/phase7-proposals/yt_schema_drift_check.py` | S1 本地定时检查工具（Python 3 纯标准库），--live 实测 5 PASS＋1 INFO |
| `Audit/phase7-proposals/yt-schema-drift.yml` | S1 GitHub Actions 工作流草案（DRAFT，未安装） |
| `Audit/phase7-youtube-fixes.md`（25,115 字节） | 审计 G1–G8/P1–P6＋缺口 G1–G7/O1–O2 逐项修补提案 |

### 2.3 台账更新

- `Audit/coverage-matrix.json`：更新 5 个条目 notes（双语字幕、URL 追踪参数清理、链接净化、营销通知、YouTube）；条目总数 52 不变，状态计数不变（implemented 13、partial 10、not_supported_yet 22、abandoned_license 4、abandoned_security 2、failed 1）。
- `Audit/Sources.json`：`upstream_head_shas` 新增 2 条（DualSubs/Universal `c30268c8…`、DualSubs/YouTube `037dce00…`，2026-12-10 核实）；sources 条目仍为 40 条（本次无新吸收资源，DualSubs 溯源记在 phase7-dualsubs.md §7，候选脚本为自写未复制上游代码）。
- `THIRD_PARTY_NOTICES.md`：无改动（DualSubs 登记待并入时再补）。

## 3. 计数变化（重建前后，`Van-ADBlock.sgmodule`）

| 段 | 阶段开始 | 阶段结束 | 变化 |
|---|---|---|---|
| 总行数 | 4,047 | 4,047 | 0 |
| 文件大小 | 274,691 B | 274,691 B | 0 |
| SHA256 | `dd3494c4…9a66` | `dd3494c4…9a66` | 未变 |
| [Rule] | 2,291 | 2,291 | 0 |
| [URL Rewrite] | 1,530 | 1,530 | 0 |
| [Header Rewrite] | 1 | 1 | 0 |
| [Body Rewrite] | 57 | 57 | 0 |
| [Script] | 24 | 24 | 0 |
| [Map Local] | 111 | 111 | 0 |
| MITM host | 1,154 | 1,154 | 0 |

## 4. 测试结果

### 4.1 候选脚本与规则的模拟测试（协调员独立重跑一致）

- dualsubs harness：`node Audit/phase7-proposals/dualsubs.test.js` **55 通过 / 0 失败**（exit 0；worker 与协调员两次一致）。
- url-clean 模拟器：`python3 Audit/phase7-proposals/url-clean.test.py` **64 通过 / 0 失败**（最大跳数 4，无循环；worker 与协调员两次一致）。
- drift 工具：`python3 Audit/phase7-proposals/yt_schema_drift_check.py --help` / `--dry-run` 均通过（退出 0）；`--live` 实测 5 PASS＋1 INFO（worker 实测，见 §1.4；协调员未重跑 `--live`，因其联网取 YouTube 公开页，结果时效性强，不复述为己方验证）。
- `check.py`：本阶段未跑（模块未改，上次通过状态仍为 phase 6 的 8/8 全过）。

### 4.2 真机验证：全部未做

- 未做真机验证：双语字幕 5 项验收、URL 清理 V-1 至 V-6、营销通知基线、S1 工具的真机仲裁价值、全部 G/P 修补的验证方法。不得将本报告的模拟通过误读为真机验收。
- Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版（1c3b5ee8，4,052 行）并启用，称体验几天再报感受/发现的广告；反馈未到。反馈到达后纳入第八阶段考量。

## 5. 暂缓项及原因（只作 `Audit/` 提案留存，未并入模块）

| # | 事项 | 提案文件 | 暂缓原因 |
|---|---|---|---|
| 1 | 双语字幕候选脚本（独立可选模块） | `Audit/phase7-dualsubs.md`＋`Audit/phase7-proposals/dualsubs.js` | 待 Van 定是否要＋真机验证；须新增 MITM 2 域；与模块头字幕翻译参数二选一 |
| 2 | URL 追踪参数清理 17 条候选规则 | `Audit/phase7-url-clean.md`＋`Audit/phase7-proposals/url-clean.rules` | Tier 1 待 V-1 真机验证（$1 捕获引用 0 行先例）；Tier 2 须 Van 逐域批 MITM |
| 3 | 链接净化 | `Audit/phase7-url-clean.md` §4 | 机制上不可为，已证伪，不再立项 |
| 4 | 营销通知过滤 | `Audit/phase7-marketing-notifications.md` | 锁屏推送模块层无解；唯一候选京东 `lite_SmartPush` 五项未知，须抓包证实后才可立项 |
| 5 | S1 漂移检测工具与 Actions 草案 | `Audit/phase7-schema-drift.md`＋候选工具 | 工具已交付可用；Actions 草案安装须 Van 批准；检测盲区无法消除 |
| 6 | YouTube 审计 G1–G8/P1–P6 修补 | `Audit/phase7-youtube-fixes.md` §1 | 全部随下次重写一并修；3 项触及冻结后台播放逻辑，不建议现在动 |
| 7 | 缺口-G1/G2（URL Rewrite 兜底 5 条＋MITM 补 2 域） | `Audit/phase7-youtube-fixes.md` §2 | G1 为 akiralereal GPL-3.0 来源原文，须 Van 定授权口径；G2 依赖 G1 |
| 8 | Phase 4/5/6 的余项 | 各阶段报告 §6 | ads.google.com、Apple 遥测、e.crashlytics、play.googleapis.com、§5.4 九条、滴滴/微博/携程/小红书待定项、真机验证——仍按原报告待定 |

## 6. 需 Van 定的事项清单

### 6.1 本阶段新增

1. **双语字幕是否要**：是否进入真机验证（独立可选模块，默认关闭；与模块头“字幕翻译语言”参数二选一；须新增 MITM `www.youtube.com`、`m.youtube.com`）；无 Cookie 的 tlang 请求更容易 529，是否放宽 Cookie/Token 红线（不建议，须他定）。
2. **URL 清理 Tier 2 逐域 MITM**：淘宝/天猫、京东、拼多多、YouTube、X、B 站、知乎 Web 域，是否为“去分享链接追踪参数”而逐域批准新增 MITM（解密面扩大与 §8.4 最小化 MITM 原则有张力）；Tier 1（微博/小红书）试点是否先做 V-1 单条规则真机验证。
3. **京东 `lite_SmartPush` 是否立项抓包**：五项未知（响应结构、分类字段、是否在用等）须抓包证实后才可立项；且即使证实，收益上限也只是“服务端是否遵守该配置”，锁屏推送未必减少。
4. **S1 工具与 Actions 草案**：本地工具 (a) 是否开始每周跑；Actions 草案 (b) 是否安装到 `.github/workflows/`（须他批准）；检测盲区（字段号、语义、get_setting/Shorts/真机）是否接受。
5. **缺口-G1/G2 授权口径**（phase 6 遗留，本阶段定性收紧）：原样并入（注明 akiralereal GPL-3.0 来源）、自行重写规则文本、或不要这层兜底——三选一；“改写后并入”不算已解决，仍须他选口径。

### 6.2 Phase 6 的余项（仍待定，本阶段未改其中未决部分）

Bilibili P0 是否立项（含两项原型验证与抓包基线授权）；§5.4 九条是否按“补回 4、暂缓 2、不补 3”执行；腾讯视频是否做；喜马拉雅是否单独立项；S1 是否立项做 schema 漂移检测（本阶段工具已交付，见 §6.1 第 4 项）；G1–G8/P1–P6 是否随下次重写一并修（本阶段提案已出，见 §1.4）。

### 6.3 Phase 4/5 的余项（仍待定）

ads.google.com 是否继续拦、Apple 遥测 2 条保留、e.crashlytics 定性、play.googleapis.com 定性与 iOS 保留、隐私误伤 4 条删除的回滚可能、滴滴小桔充电页是否立项、滴滴 4 项＋U-1/U-2、微博 W-1/W-2、携程 R-1～R-5 抓包授权、小红书 RuCu6 与 jq 转 JS、真机验证——仍按 phase 4/5 报告 §6 待定。

### 6.4 构建与仓库

1. **仓库自包含问题**（phase 4 遗留）：`build.py`、`check.py`、`sources/`、`reference/`、`build.log`、`mitm-dropped.txt`、`scenes/` 从未入仓；仓库目前不能仅凭自身内容复现构建，是否纳入待后续阶段决定。
2. **构建管线口径**（已定，不再待定）：父 agent 2026-12-10 12:00 已读 build.py 全文核实——它只是本地组装脚本（读 sources/＋reference/，写模块＋scripts/ 副本＋mitm-dropped.txt，无网络、无凭证），明确授权后续阶段继续读跑；local-agent-prompt.md 不在云端协调员任务内、永不照它行动。本阶段未遇安全提示。

## 7. 已知问题与注意事项

### 7.1 本阶段三个“做不到”的结论是成果，不是未完成

- 全网去 utm 做不到（TLS 约束）、链接净化用 URL Rewrite 做不到（服务端信息缺失）、锁屏营销推送模块层无解（APNs 通道不可 MITM）——三项均有明确的机制原因与证据，已写入提案，不建议再立项（除非改走 http-request JS 路线并接受 §8.2 的冲突评估，或接受 MITM 扩大）。
- 不得将这三项的“暂不支持”误读为“还没调研”。

### 7.2 计数口径澄清

- Worker 2 报告中“[URL Rewrite] 1,603 行”指第 2302–3904 行的原始行跨度（含注释/空行）；规则行数为 1,531 行（非注释行，协调员实测），与 phase 6 报告的 1,530 条规则差 1 行（空行口径）。`$1` 出现 0 次的结论不受口径影响（grep 覆盖整个跨度）。
- Worker 2 报告中“57 条 302”与协调员实测 58 条差 1 条（一条含 `302` 字样的注释/说明行），不影响结论。

### 7.3 Van 真机试用进行中

- Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版（1c3b5ee8，4,052 行）并启用，称体验几天再报感受/发现的广告；iPhone 模块列表另有 iFansClub - Youtube 与两条重复的 Youtube (Music) Enhance，Van 定先留着（phase 6 §7.3、§7.5 与 MEMORY.md 一致）。反馈未到之前，本阶段不预判试用结果；反馈到达后纳入第八阶段考量。
- 注意：Van 试用的是本次推送前的 dev 版（1c3b5ee8，4,052 行）；第六阶段推送后 dev 版为 4,047 行（仅清理 4 组，预期行为不变）。如他反馈的广告现象与清理行相关（京东/拼多多/滴滴/闲鱼开屏），须先确认他装的是哪一版。

### 7.4 其他

- 微博脚本 4 项问题（eval、未调用的联网能力、无 try/catch、非法 JSON 返回）留待下次重写时修，本阶段不改文件。
- 携程第 3,867 行 jq 为死规则且与无许可证来源逐字一致：走整端点拦截路线时随死规则删除、风险同步消除；走精细 jq 路线时须重写。
- 小红书 jq 35 条目前应视为大概率静默失效（Body Rewrite/jq 无官方确认），转 JS 后行为会变，必须逐端点真机验证。
- 双语字幕候选脚本与模块头字幕翻译参数二选一（参数开 → 脚本恒透传）；候选脚本定位为独立可选模块，不进常驻核心。
- `metrics.icloud.com` / `metrics-config.icloud.com` 仍为配置与模块双处 REJECT（phase 4 遗留说明不变）。

## 8. 改动文件清单

| 文件 | 改动 |
|---|---|
| `Audit/phase7-dualsubs.md` | 新增（20,581 字节） |
| `Audit/phase7-proposals/dualsubs.js` | 新增（202 行，自写 MIT） |
| `Audit/phase7-proposals/dualsubs.test.js` | 新增（213 行） |
| `Audit/phase7-url-clean.md` | 新增（36,755 字节） |
| `Audit/phase7-proposals/url-clean.rules` | 新增（17 条，自写 MIT） |
| `Audit/phase7-proposals/url-clean.test.py` | 新增（Python 模拟器） |
| `Audit/phase7-marketing-notifications.md` | 新增（30,898 字节） |
| `Audit/phase7-schema-drift.md` | 新增（17,493 字节） |
| `Audit/phase7-proposals/yt_schema_drift_check.py` | 新增（Python 3 纯标准库） |
| `Audit/phase7-proposals/yt-schema-drift.yml` | 新增（DRAFT，未安装） |
| `Audit/phase7-youtube-fixes.md` | 新增（25,115 字节） |
| `Audit/Reports/phase7-report-2026-12-10.md` | 本文件 |
| `Audit/coverage-matrix.json` | 更新 5 个条目 notes；总数 52、状态计数不变 |
| `Audit/Sources.json` | `upstream_head_shas` 新增 2 条（DualSubs/Universal、DualSubs/YouTube）；sources 条目仍为 40 条 |
| 未动 | `Van-ADBlock.sgmodule`、`build.py`、`check.py`、`scripts/`、`sources/`、`THIRD_PARTY_NOTICES.md`、main 分支 |

## 9. 推送与回滚

- 推送：本阶段改动作为有意义的 commit 推到 `dev/v2-rebuild` 分支（推送前 HEAD 已核实为 `bf40aaa0`，与基线一致，未发现 Mac 侧写入；新增路径经远端核实均不存在，`coverage-matrix.json` 与 `Audit/Sources.json` 的远端内容经 blob SHA 核实与本地改前内容逐字节一致）。本次推送的 commit SHA：`c46d52097fdf3cb7d4ab47e0835cd1d5832d6b0d`（读回核实：分支 head 已为该 commit，父 commit 为 `bf40aaa0`；远端模块 blob 未变，仍为 phase 6 终态）。
- 随后以单独 commit 推送本报告（补 §9 的 SHA），该 commit SHA 见同步记录。
- 回滚：模块未改，无需回滚；任一提案/审计/候选文件均可单独删除回滚；`coverage-matrix.json` 的 5 条 notes 更新可单独还原；`Audit/Sources.json` 的 2 条 head SHA 新增可单独删除。

## 10. 协作口径：云端与 Mac 侧两边怎么写（Van 2026-12-10 11:37 定）

- 同一个仓库、两种写法：本地 Mac 的 agent 也参与 `sr-moudules`，到 Mac 上 pull 下来、远程走同一个 GitHub 仓库协作。分工是：**云端这边（第七阶段）在 `dev/v2-rebuild` 上直接写**；**Mac 侧从 `dev/v2-rebuild` 另开自己的分支、走 PR 给 Van 审**，不直接动 main、不直接推 `dev/v2-rebuild`。
- 约束两边一样：不 force push、不改历史、不发未经审核版本、不建境外 `.conf`。
- 推送纪律：同一个分支上现在有了第二个写手，push 前必须先查 HEAD（用 connector 查 `dev/v2-rebuild` 当前 HEAD）。若 HEAD 已不是推送前核实的基线（即对方已推了东西），不要强行覆盖：先把远端新状态拉下来核对、把自己的改动合到最新基线上再推；合并不了或有冲突解决不了的，停下来汇报，不要 force push、不要重写历史。
- 本次执行情况：阶段改动推送前 HEAD 核实为 `bf40aaa0`，与基线一致，未发现 Mac 侧写入；本段为协作口径执行情况，随报告一并推送。
