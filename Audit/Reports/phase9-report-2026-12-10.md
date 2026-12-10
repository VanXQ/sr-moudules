# 第九阶段 · 阶段总报告（性能与容错测试）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第九阶段（性能优化、防报错、防卡死与故障降级测试）——静态测量＋Mock 容错审计＋降级矩阵＋真机验收方案；生产模块零改动
- 分支：`dev/v2-rebuild`（上一内容 commit `4feca712`；报告 commit `dce17799`；修正 commit `4f2bb6f8`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §7 / §8 / §9 / §15 / §19；Van 2026-12-10 13:40 补充决定（目前只更新合集，不上拆分三模块）
- 基线（本阶段开始，已核实）：合集 `Van-ADBlock.sgmodule` SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`（3,887 行 / 258,395 字节，第八阶段终态）；拆分三模块 Base 3,047 行、AppCleanup 821 行、YouTube 47 行
- 本阶段结束：生产模块零改动（4 个模块 SHA256 与阶段开始时完全一致）；只产审计报告、测量脚本、Mock harness、降级矩阵与真机验收方案
- 真机验证：**全部未做**。Van 手机上现为去重后合集新版（3,887 行），此前试用的 `1c3b5ee8` 已被替代；他的试用反馈未到。本报告所有“通过”均为静态/Mock 验证，不得误读为真机验收。

## 0. 结论先行

- 三位 worker 全部完成（性能测量、容错审计、降级矩阵＋真机方案）；**协调员独立复核了全部关键数字与全部高风险断言**（harness 重跑 76/95 一致、weibo_launch 0 try/catch、youtube.request 末尾 `Et()` 无兜底、拼多多 div 扫描循环、L3669–L3671 三条 `http?` 行、302 共 56 条、代驾网关配对在 Base 内、pangolin 掩盖机制），并纠正了 2 处计数（2 MiB 上限脚本 17→16 条；mid-`*` 32 与复核脚本 27 的口径差，见 §5）。
- **性能面健康**：合集规模较第七阶段缩小约 4–6%；正则无灾难性回溯（Node V8 实测全部线性/平坦）；MITM 死 host 为 0；拆分合计只比合集多 28 行 / 608 B，静态代价无实质差别。发现 3 条低严重度问题（L3670 疑似笔误、L3669 死行、7 条脚本无体积上限）。
- **容错面有真问题**：Mock 95 用例 **76 PASS / 19 FAIL**。最严重的是三处“异常即请求挂起”（weibo_main.js 10 条路径、weibo_launch.js 3 条路径、youtube.request.js 4 条路径，`$done` 0 次）与拼多多 1.52MB HTML 超线性耗时 25.9 秒（超 timeout=5）。youtube.response.js（冻结逻辑）10/10 PASS，未动。修复建议 P0–P3 已出（只作提案，未实施）。
- **降级面**：8 种开关组合矩阵完成（合集为 live 形态、拆分为备选形态）；唯一已确认的跨模块行为变化是 A-only / A+Y 下 2 个 MITM host（pangolin 系）由“被 Base Rule REJECT”变为“由 App MITM 解密”；停用安全可逆，模块文件损坏时的行为静态无法断言（已知未知项）。
- **真机方案**：45 项编号、44 项可执行（D-01~D-20 第八阶段遗留、P-01~P-07 §8.8 对照组规程、R-01~R-18 合集验收），拆分验收冻结为 §5 非执行项。
- 需 Van 定的事项见 §6（fail-open P0–P3 是否修、max-size、L3669/L3670、check.py 补项、掩盖数口径，以及第四至八阶段的全部待定项）。

## 1. 三位 worker 工作汇总

### 1.1 Worker 1 — 性能测量（agent 61afa903，完成 2026-12-10 05:49 UTC）

- 交付：`Audit/phase9-performance.md`（320 行）＋测量脚本与原始数据（`phase9-measure.py/.json`、`phase9-order.py/.json`、`phase9-mitm.py/.json/.txt`、`phase9-regex.py/.json`、`phase9-hostclass.json`、`phase9-regex-timing.js/.json`、`phase9-scripts.py/.json/.txt`、`phase9-build-run{1,2,3}.log`、`phase9-build-before.txt`）。
- 规模表：合集 3,887 行 / 258,395 B（[Rule] 2,227、[URL Rewrite] 1,441、[Header] 1、[Body] 50、[Script] 24、[Map Local] 111、MITM 875）；较第七阶段 −3.95% 行 / −5.93% 字节。
- 顺序复测：47 组不同动作 URL Rewrite 组全部同模块内（跨模块组 0）；但只有 29 组是 reject-200 在前、reject 在后，10 组顺序相反（其余为 reject-dict/reject-img 组合）；27 条 [Rule] 子→父依赖 64/64 同模块复验通过；现文件残留多行组 0、顺序敏感 Rule 对 0。
- MITM：死 host 0；被 [Rule] REJECT 掩盖 78 个（同模块内双保险）。
- 正则：无灾难性回溯；136 条嵌套量词 = 130 条 `(?:[^#?&]+&)*` + 9 条有界重复；任意 host 首位 80 条；未锚定 25 条；明文 http 18 条；12 条原子组 pattern 在 JS 下无法编译（ICU 下合法，Node 测试覆盖缺口）。
- 脚本触发面：24 条逐条列出；17 条有 `max-size=2 MiB + timeout=5`——**协调员纠正：实为 16 条**（淘宝 2＋京东 1＋拼多多 1＋小红书 12；grep 复核 `max-size=2097152` 恰为 16 次）；7 条无体积上限（抖音 `max-size=0`、油管 3 条 `max-size=-1`、微博 4 条无字段）；9 个脚本文件内均无响应体大小守卫。
- 等价性：build.py 3 次 exit 0、字节一致；check.py 9 项全过、1 warning（合集头携程 3 个开关无引用，预期内）。
- 协调员复核：L3669–L3671 三行、`http?` 孪生行 L2518、原子组 12 条、KEYWORD 118 条、max-size 分布均已 grep 核实，与报告一致（除 17→16 这一处）。

### 1.2 Worker 2 — 容错审计（agent 86e61dbf，完成 2026-12-10 05:47 UTC）

- 交付：`Audit/phase9-failopen.md`＋Mock harness `Audit/phase9-proposals/failopen-harness/`（`runner.js` + `cases.js` 95 用例 + `run.js` 入口 + `README.md` + `results.json`）。
- 方法：node `vm` 沙箱桩 Shadowrocket 全局量（`$task`/`$loon`/`$prefs` 不定义，走 Surge 分支，与 Shadowrocket 一致）；vm 超时 5000 ms 与模块 `timeout=5` 对齐；每个用例跑后等 30 ms 捕迟到 `$done`。
- 结果：**76/95 PASS，19 FAIL**（见 §3）。协调员独立重跑 `node run.js`，结果完全一致（76/95，失败用例 ID 相同）。
- 协调员复核：weibo_launch.js 全文件 0 个 try/catch；weibo_main.js 第 8、42 行顶层 `JSON.parse` 无兜底、`eval(method)` 在第 714 行；youtube.request.js 末尾 `Et();` 无 try/catch 包裹；pinduoduo.js 第 27 行确为 div 扫描 `while (tags.exec(body))` 循环。全部与报告一致。

### 1.3 Worker 3 — 降级矩阵与真机方案（agent a770919c，完成 2026-12-10 05:47 UTC）

- 交付：`Audit/phase9-degradation.md`（253 行）、`Audit/phase9-device-plan.md`（324 行）、复核脚本 `Audit/phase9-verify.py`、`Audit/phase9-verify-mask.py`。
- 已按 Van 13:40 决定调整口径：合集为 live 形态、拆分三模块为备选形态；真机方案以合集为验收对象，拆分验收冻结为 §5；“合集何时下线”已从待定清单删除。
- 协调员复核：302 共 56 条（Base 54 + App 2）grep 确认；代驾网关配对确在 Base 内（URL Rewrite 第 2549 行＋Map Local 第 3040–3044 行）；pangolin 两 host 确在 App MITM 内、Base 确有 `DOMAIN-KEYWORD,pangolin-sdk-toutiao,REJECT` 掩盖；复核脚本重跑输出与报告一致（§8 逐段等价 6/6、302: 56、未锚定 25、明文 http 开头 0、MITM `*.` 前缀 41 个）。

## 2. 性能测量结果（合集为主口径）

| 段 | 合集实测 | 第七阶段 | 变化 |
|---|---|---|---|
| 总行数 / 字节 | 3,887 行 / 258,395 B | 4,047 行 / 274,691 B | −160 行（−3.95%）/ −16,296 B（−5.93%） |
| [Rule] | 2,227（SUFFIX 1,674、DOMAIN 347、KEYWORD 118、IP-CIDR 55、URL-REGEX 21、AND 12） | 2,291 | −64 |
| [URL Rewrite] | 1,441（reject-200 599、reject 409、reject-dict 297、reject-img 80、302 56） | 1,530 | −89（含恒电 1 行） |
| [Script] | 24（22 响应 + 2 请求） | 24 | 0 |
| [Map Local] | 111；[Header] 1；[Body] 50 | 111 / 1 / 57 | 0 / 0 / −7 |
| MITM | 875（874 正 host + 1 排除项） | 1,154 | −279（−24.2%） |

- **正则成本**：Node V8 实测全部线性/平坦，无灾难性回溯。最坏一段：5,000 段查询串、57.8 KB URL，单次 0.28 ms；1,441 条全量扫一个 URL 中位 0.27–0.41 ms（**相对数，非 iOS 耗时**；Shadowrocket 在 iOS 上不用 V8）。12 条原子组 pattern 在 JS 下无法编译（ICU 下合法），Node 侧测试覆盖有 12 条缺口。
- **解析/加载代价估算**（静态，方法已标注）：合集相对第七阶段代价下降；拆分合计比合集多 28 行（+0.72%）/ 608 B（+0.24%），静态代价无实质差别。**无任何设备 CPU/内存/耗电数字**。
- **等价性覆盖缺口**（build.py/check.py 不验证）：段内顺序、跨模块首-match 顺序、正则语法、[Rule] 动作拼写、max-size 合理性、脚本 JS 语法、Body jq 语法、性能阈值、mitm-dropped.txt 一致性、arguments 取值合法性、Map Local×URL Rewrite 执行顺序。其中「段内顺序」与「正则语法」建议后续补进 check.py（纯静态可做）。

## 3. 容错审计结果（Mock，95 用例）

| 脚本 | PASS | FAIL | 结论 |
|---|---|---|---|
| douyin-adblock.js | 11/11 | — | 全部通过，fail-open 完整 |
| jd.js | 10/10 | — | 全部通过，含 base64 三态与嵌套 |
| pinduoduo.js | 7/8 | pdd-07 | 大体量下超时（高） |
| taobao.js | 9/9 | — | 全部通过 |
| weibo_launch.js | 5/8 | wbl-03/04/08 | **无任何 try/catch**（高） |
| weibo_main.js | 6/16 | 10 项 | **入口与多分支无兜底**（高） |
| xiaohongshu.js | 11/12 | xhs-07 | 字符串 data 被改坏（中） |
| youtube.request.js | 7/11 | ytr-06/07/08/09 | 入口 `Et()` 无 try/catch（高） |
| youtube.response.js | 10/10 | — | 全部通过（顶层 try/catch 兜底；冻结逻辑未动） |

- **$done 恰好一次**：77/95 用例恰好一次；18 个用例 0 次（未捕获异常或超时）；**无任何用例调用 2 次及以上**。
- **高风险问题**：
  1. weibo_main.js 顶层解析损坏的持久化配置（第 8、42 行）：值一坏则挂载的 20+ 条微博接口全部同时挂起、无自愈。
  2. weibo_main.js 匹配 URL 下任何解析/类型异常都使请求挂起：入口 `JSON.parse(body)`（第 715 行）及 `removeTimeLine`、`removeHome`、`skinPreviewHandler`、`removePage`、`removeSearchMain`、`topicHandler` 均无兜底，全程只有一个 `$done` 出口（第 720 行），异常时到不了。
  3. weibo_launch.js 全文件无任何 try/catch：sdkad.php 花括号内 JSON 畸形、wbpullad.lua 非 JSON、body 缺失均致 `$done` 0 次；挂载的是微博开屏链路，挂起即 App 启动受阻。
  4. youtube.request.js 入口 `Et()` 无 try/catch：缺 user-agent、损坏的 YouTubeConfig、畸形 `$argument` 均致 `$done` 0 次；`initplayback` 分支挂起直接影响视频起播。
  5. pinduoduo.js 大体量下超线性耗时：1.52MB HTML / 2 万 div 在 mock 中耗时 25.9 秒，远超模块 `timeout=5`（0.15MB→131ms、0.37MB→1.5s、0.75MB→6.3s、1.52MB→25.9s，约平方级）；1.52MB 在模块 `max-size=2MB` 之内，即允许进入脚本的体量本身就足以超时。
- **中风险**：xiaohongshu.js `/v6/homefeed` 分支 `data` 为字符串时被逐字符拆成数组返回，响应被改坏而非放行（第 338 行缺 `Array.isArray` 守卫）；youtube.response.js 未匹配路由时发一条“脚本需要更新”系统通知（当前模块 pattern 已收窄到 10 条已知路径，与脚本路由表完全对应，故当前不可达，放宽 pattern 后会通知刷屏）。
- **低**：weibo_main.js `eval(method)`（第 714 行），参数只来自内部固定路由表，非外部输入，实测无风险，记一笔。
- **youtube.request.js 专项确认**：Worker 重定向确认无残留（全文唯一 `worker` 出现是 Phase 4 注释；无任何第三方 URL；`initplayback` 是本地空 200，不是重定向）；热路径出站调用 0 次（`$httpClient`/`$task.fetch` 只存在于 Env 类定义中，11 个用例全程记录为 0）。
- **其余**：无无限循环/无界递归（jd.js 递归深度上限 2）；无 `new Function`/动态代码加载；9 脚本热路径出站调用全为 0；`$notification` 仅 youtube.response.js 未匹配路由一处。观察项：weibo_main.js Env 类中 `runScript`/`getScript`/`fetch` 从未被调用，但 `runScript` 内含 BoxJS httpapi 地址模板，构成潜在远程执行面，建议后续专项评估是否删除；weibo_launch.js 正常路径在 JSON 体后追加字面 `'OK'`（上游原样行为）；xiaohongshu.js `live_photo/save` 会用缓存伪造成功响应（功能设计）。
- **未覆盖**：真实 protobuf 响应体（无合法 player/browse 样本）、真机行为（JSC 与 V8 的异常文案、耗时存在差异，结论以“是否调 `$done` / 是否放行”为准，不以毫秒数断言真机）。

## 4. 降级矩阵与真机方案

### 4.1 降级矩阵（拆分形态 8 种组合，备选形态分析；合集为 live 形态）

| 组合 | 通用广告层 | App 专项净化 | YouTube 增强 | 302 | MITM |
|---|---|---|---|---|---|
| 000（无模块） | ○ | ○ | ○ | ○ | 0 |
| B only | ● | ○ | ○ | ●（54 条） | 749 |
| A only | ○ | ● | ○ | ◐（仅 2 条同域） | 124 |
| Y only | ○ | ○ | ● | ○ | 2 |
| B+A | ● | ● | ○ | ●（56 条） | 873 |
| B+Y | ● | ○ | ● | ●（54 条） | 751 |
| A+Y | ○ | ● | ● | ◐（仅 2 条同域） | 126 |
| B+A+Y | ● | ● | ● | ●（56 条） | 875 |

- **唯一已确认的跨模块行为变化**：A-only / A+Y 下，2 个 MITM host（`*.pangolin-sdk-toutiao.*`、`api-access.pangolin-sdk-toutiao.*com`）由“被 Base Rule REJECT”变为“由 App MITM 解密”，新增 TLS 解密面 2 个；App 的 URL Rewrite token 则 0 个仅由 Base 掩盖（无复活）。其余掩盖关系均为模块内自掩盖或双重掩盖。
- **合集形态降级**：单文件只有启用/停用两种状态；停用即退回对照组 A（仅场景主配置），主配置网络行为不受影响；合集文件损坏时的 Shadowrocket 处理（整列表失败 vs 仅跳过该模块 vs 报错但网络直通）**静态无法断言**，列为已知未知项，真机验收中不主动在主力机上做损坏测试。
- **回滚（三条路径，已按 Van 13:40 决定改写）**：路径一合集版本回退（去重后合集 → `1c3b5ee8` 4,052 行版，临时回退件，含恒电行与未去重冗余）；路径二形态回退（拆分三模块 → 合集）；路径三全停（仅主配置）。“合集何时下线”已不成立，从待定清单删除。

### 4.2 真机验收方案（`Audit/phase9-device-plan.md`，45 项编号、44 项可执行）

- D-01~D-20（第八阶段遗留）：Map Local×URL Rewrite 执行顺序 6 项、Body/Script×Body 链式执行 6 项、MITM 语义 5 项、清理 4 组首条匹配前提 3 项。
- P-01~P-07（§8.8 对照组 A–D 规程，含 16 项指标的采集方法与局限说明，其中 CPU/内存明确不采集、不编造；P-05 为合集形态下 C/D 同文件的暂缓项，不执行）。
- R-01~R-18（§15.5 合集验收：加载、MITM、开屏/内置/信息流/油管广告、弹窗、通知、登录、支付（仅到确认页不付款）、视频播放、NAS、Tailscale、EasyTier、场景切换、响应速度、电池/发热、72 小时稳定性）。
- §5 拆分三模块验收冻结为非执行项（Van 13:40 决定）；每项含目的、步骤、预期结果（判定标准，非结论）、记录方式，**全部标注“未验证”**。

## 5. 与第八阶段报告的出入（数字纠正 / 未复现清单）

以下均已逐项写入 worker 报告（`phase9-performance.md` §8、`phase9-degradation.md` §5），本次**不擅自改动第八阶段报告原文**，只在本报告记录出入与建议口径：

| 项 | 第八阶段说法 | 本次实测 | 结论 |
|---|---|---|---|
| 302 总数 57 条 | 报告 §6 / dedup §5：57 条 | 去重后 56 条（Base 54 + App 2） | 57 是去重前数（含已删恒电行）；Base 54 = translate.google.cn 1 + 其余 53（dedup“54 条盗版站”把 translate.google.cn 也算了进去，口径差 1） |
| [Rule] REJECT 掩盖 45 条 URL Rewrite host | dedup §5：45 | 本次三种口径：token 101 / 行 128 / 精确完整域名 72；worker 3 复核脚本另得 21（host 去重口径） | **未复现**；审计底稿已失，无法还原口径 |
| [Rule] REJECT 掩盖 62 个 MITM host | dedup §5：62 | worker 1 重算 78（精确 68 + 通配 10）；worker 3 报告 82–83；worker 3 脚本 95 | **未复现**；口径不同导致 62/78/82–83/95 四个数字并存。建议第十阶段固定一种定义（推荐 worker 1 的定义：host 落在 [Rule] REJECT DOMAIN/DOMAIN-SUFFIX 覆盖范围内），以 78 为准 |
| Map Local×URL Rewrite 61 对 | 报告 §4 / dedup §5：61 对 | 严格端点口径 20 个共享端点 / 29 对；宽松 21 键 / 30 对；host 级组合数 1,092 | **未复现**；可能为去重前基线或更宽的端点定义；审计底稿已失。另：decoupling §4“61 对全部在 AppCleanup 内”不准确——代驾网关 1 对在 Base 内（URL Rewrite 第 2549 行＋Map Local 第 3040–3044 行），但“同模块内”性质仍成立 |
| http:// 明文行 16 条 | dedup §5：16 条 | [Rule] 13 条 URL-REGEX 明文 http 行；[URL Rewrite] 0 条明文 pattern（仅 2 条 302 目标为 http://）；全量明文 18 条（16 锚定 + 2 未锚定） | 16 是锚定口径；全量为 18 |
| MITM 通配符冗余 76 / mid-`*` 46 | dedup §5 | `*.` 前缀 41 个；被另一 `*.` 覆盖 70 个；mid-`*` 32 个（报告口径）/ 27 个（复核脚本口径） | 口径不同，不得直接比较；能否删除取决于 `*.x` 是否含裸 `x`、mid-`*` 语义，须真机验证 |
| https token 无 MITM 覆盖 175 个 | dedup §5：175 | 本次 164 个（usage token 993 个），且提取含 IP/日期型假 token | 双方口径均有噪声；175 未复现 |
| DOMAIN-KEYWORD 121 条 | dedup §6：121 条 | 独立规则 118 条（+2 处嵌在 AND 内） | 121 是去重前数；去重后 118 |
| Base MITM 749 vs 748 | 报告 §4：749；dedup §3：748 | 749 条目 = 748 正 host + 1 排除项 | 口径差，两者都对 |
| 2 MiB 上限脚本 17 条 | worker 1 报告 §5.1：17 条 | grep 复核 `max-size=2097152` 恰为 16 次（淘宝 2＋京东 1＋拼多多 1＋小红书 12） | **协调员纠正：16 条**（worker 报告内表与文字不一致，以实测为准） |
| mid-`*` 32 vs 27 | worker 3 报告 §5.5：32；复核脚本输出：27 | 报告的 32 含 `*.x.*` 形（如 `*.pangolin-sdk-toutiao.*`）与 `103.41.167.*`，脚本的 27 不含这两类 | worker 3 自身 deliverable 内的口径差，第十阶段统一定 |
| 任意 host 正则 79 条 | dedup §6：79 条 | 首位 80 条（`https?` 78 + `http?` 1 + 纯 `http` 1）；中段另 14 条 | 已闭环：79 = 排除纯 http 行后的口径 |
| [Body] 61→54 | 报告 §7：61→54 | 现文件规则 50 条；段总行数 55（50 规则 + 4 注释 + 1 空行） | 口径差：61→54 是含注释行的段总行数，一致 |

复核通过的断言：build.py 重跑字节一致（合集 SHA256 `a84fa422…`）、check.py 9 项全过（1 条预期内 warning）、script-path 48 条全仓库 raw（0 例外）、MITM 两两不交且并集 == 合集 875、逐段多重集 6/6 一致、Body 5 组/14 行、未锚定 25 行、4 条跨模块 KEYWORD 保留行、AND 12 行、死 host 0。

## 6. 需 Van 定的事项

本阶段新增（其余见 §10 承接）：
1. **fail-open 修复是否做、怎么做**（只作提案，未实施）：P0——weibo_main.js 入口加 try/catch（失败时原样返回）＋顶层两处 `JSON.parse` 改为“损坏回退默认配置”；weibo_launch.js 的 `modifyMain` 加 try/catch；youtube.request.js 的 `Et()` 加 try/catch 兜底。P1——重写 pinduoduo.js 的 div 扫描为线性算法，或超大体直接放行。P2——xiaohongshu.js homefeed 分支加 `Array.isArray(obj.data)` 守卫；youtube.response.js 未匹配路由时静默退出、不发通知（触及冻结逻辑，须另批）。P3——评估删除 weibo_main.js Env 类中从未调用的 `runScript` / `getScript` / `fetch`（远程执行面清理）；`eval` 改查表。
2. **max-size**：抖音（`max-size=0`）、微博 4 条（无字段）是否补 `max-size=2097152,timeout=5`（与其他 16 条一致）；油管 3 条（`max-size=-1`）是否补上限——player 响应可能超 2 MiB，贸然加会截断正常处理，须 Van 定。
3. **L3669/L3670/L3671 三条 `http?` 行**：L3669（wallpaper.soutushenqi）建议删（L2518 有同动作 `https?` 孪生行，零行为变化）；L3670（tianqi.2345）疑似笔误，建议与上游核对后改为 `https?`，或确认该端点确为明文；L3671（pglstatp-toutiao）有 Rule 兜底，一并核对。
4. **check.py 补项**：把「段内顺序」与「正则语法」补进 check.py（纯静态可做）；其余缺口（跨模块首-match、动作拼写、max-size、脚本/js 语法、jq 语法、性能阈值）是否补。
5. **掩盖数口径**：62/78/82–83/95 四个数字并存，第十阶段固定一种定义（推荐 worker 1 定义，以 78 为准）。
6. **真机验证**：D-01~D-20、P-01~P-07、R-01~R-18 共 44 项可执行，须 Van 在 iPhone 上按 `Audit/phase9-device-plan.md` 执行并记录；拆分验收已冻结，不执行。
7. **拆分形态后续**：Van 13:40 定目前只更新合集；拆分三模块何时上机，等他后续决定，不设时间表、不催。

## 7. 测试结果

- build.py：运行 3 次，输出字节一致（SHA256 跨次比对）；最终构建 exit 0。合集 3,887 行 / 258,395 B；Base 3,047 行；AppCleanup 821 行；YouTube 47 行；`mitm-dropped.txt` 一致。生产模块 SHA256 与阶段开始时完全一致（零改动）。
- check.py：9 项检查全部通过，1 条 warning（合集头携程 3 个开关无引用，预期内）。
- fail-open harness：`node run.js` 两次运行结果一致（76/95 PASS，19 FAIL），协调员独立重跑复现一致；`node --version` v24.22.1。
- 正则计时：Node V8 实测全部线性/平坦（见 §2）；12 条原子组 pattern 在 JS 下无法编译（ICU 下合法），Node 侧测试覆盖有 12 条缺口。
- 复核脚本：`Audit/phase9-verify.py`、`Audit/phase9-verify-mask.py` 重跑，输出与 `phase9-degradation.md` 一致（§8 逐段等价 6/6、302: 56、未锚定 25、MITM `*.` 前缀 41 个）。
- 真机验证：全部未做。Van 的试用反馈（现为去重后合集 3,887 行）未到；反馈到了纳入第十阶段考量。

## 8. 交付文件清单

| 文件 | 说明 |
|---|---|
| `Audit/phase9-performance.md` | 新增：性能测量报告（320 行，合集为主口径） |
| `Audit/phase9-measure.py` / `.json` | 新增：规模表测量脚本与原始数据 |
| `Audit/phase9-order.py` / `.json` | 新增：顺序依赖复测脚本与原始数据 |
| `Audit/phase9-mitm.py` / `.json` / `.txt` | 新增：MITM 复测脚本与原始数据 |
| `Audit/phase9-regex.py` / `.json` | 新增：正则分类脚本与原始数据 |
| `Audit/phase9-hostclass.json` | 新增：host 分类复核数据 |
| `Audit/phase9-regex-timing.js` / `.json` | 新增：Node V8 计时脚本与原始数据 |
| `Audit/phase9-scripts.py` / `.json` / `.txt` | 新增：脚本触发面测量脚本与原始数据 |
| `Audit/phase9-failopen.md` | 新增：容错审计报告（95 用例结论表、高风险问题、修复优先级 P0–P3） |
| `Audit/phase9-proposals/failopen-harness/` | 新增：Mock harness（`runner.js` + `cases.js` 95 用例 + `run.js` + `README.md` + `results.json`），`node run.js` 可重复运行 |
| `Audit/phase9-degradation.md` | 新增：降级与故障隔离矩阵（253 行） |
| `Audit/phase9-device-plan.md` | 新增：真机验收方案与清单（324 行，44 项可执行） |
| `Audit/phase9-verify.py` / `Audit/phase9-verify-mask.py` | 新增：降级复核脚本（只读，可重跑） |
| `Audit/coverage-matrix.json` | 更新：8 个条目 notes 追加 phase9 结论（基础/广告域名过滤、YouTube、小红书、抖音、微博、淘宝、京东、拼多多）；总数 52、状态计数不变 |
| `Audit/Reports/phase9-report-2026-12-10.md` | 本文件 |
| 未推送（本地）：`Audit/phase9-build-run{1,2,3}.log`、`Audit/phase9-build-before.txt` | 构建过程记录；run 日志含本地绝对路径（`/home/hatch/workspace/...`），不进公开仓库 |

## 9. 推送记录

- 内容 commit：见同步记录（本次推送的 commit SHA 见本地同步记录，不在正文内自引）
- 报告 commit：见同步记录（本报告的推送 commit SHA 见本地同步记录，不在正文内自引）
- 分支：`dev/v2-rebuild`（推送前 HEAD `4f2bb6f8`，已核实；无 Mac 侧写入、无冲突、无 force push、无合并）
- 协作：云端在 `dev/v2-rebuild` 上直接写；Mac 本地 agent 从 `dev/v2-rebuild` 另开分支、走 PR 给 Van 审（Van 2026-12-10 11:37 定）。本次推送前已查远端 HEAD，无 Mac 侧写入。

## 10. 限制与未做（承接第四至八阶段的待定项）

- 第四阶段 12 项：ads.google.com 是否继续拦；滴滴 carmate / bottom_items 并集 3 还是收紧 2 / /common/v5 / U-3~U-6；微博 W-1；§5.4 九条是否补回；Apple 遥测 2 条是否保留；privacy 4 条删除已执行（Van 反对可回滚）；e.crashlytics.com；play.googleapis.com 定性 + iOS 保留；滴滴小桔充电页 rewrite 立项；真机验证。
- 第五阶段：滴滴 4 项 + U-1/U-2；微博 W-1 放弃 / W-2 后缀形式；携程 R-1~R-5 抓包授权；小红书 RuCu6 维持 vs 重写专项 + jq→JS 立项/范围/F5 保留/抓包授权；仓库自包含。
- 第六阶段：YouTube G1/G2 并入（含 G1 GPL-3.0 授权口径三选一）；`ctier` 规则须真机命中才保留；S1 漂移检测立项；Bilibili P0 立项（含两项原型验证 + 抓包基线授权）；§5.4 九条按“补回 4、暂缓 2、不补 3”；腾讯视频是否做；喜马拉雅是否单独立项。
- 第七阶段：双语字幕是否要（+ 真机验证 + 2 个新增 MITM 域 + Cookie/Token 红线）；URL 清理 Tier 2 逐域 MITM 批准 + Tier 1 V-1 单条规则真机验证；京东 `lite_SmartPush` 抓包立项；S1 工具每周跑 + Actions 草案是否安装；G1/G2 授权三选一（原文并入注 GPL-3.0 / 自行重写 / 不要这层兜底）。
- 第八阶段：拆分粒度后续（Van 13:40 定目前只更新合集，拆分上机等后续决定）；54 条盗版软件站 302 是否保留；Bilibili 8 行（留、删、或立项做 Bilibili P0）；175 个 https token 无 MITM 覆盖；Map Local×URL Rewrite 顺序与多 jq 链式执行的真机验证；`*.x` 裸域与 mid-`*` 的 MITM 语义；恒电行删除已执行（§10.1 合规），报告备查。
- 真机验证：全部未做。Van 的试用反馈（去重后合集 3,887 行）未到；反馈到了纳入第十阶段考量。
