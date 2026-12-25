# 第十阶段 · 交付物核查（phase10-deliverables-check.md）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第十阶段（安全审计、回归测试、更新机制、维护文档及 GitHub PR）之「交付物核查」部分
- 权威依据：项目执行任务书 §17（必须交付的研究及工程成果）、§18（GitHub 实际操作要求）、§20（最终汇报要求）
- 核查基线：分支 `dev/v2-rebuild` 顶端 `951f496d`（第九阶段终态）；工作区 `~/workspace/shadowrocket-module/`（staging 目录，非 git 仓库；推送走连接器快照）
- 核查方法：**逐项实测，不凭印象**。模块文件逐段计数、SHA256、grep 复核由本核查员独立执行；build.py / check.py 本阶段重跑一次（build exit 0、check.py `ALL CHECKS PASSED (1 warning(s))`）；其余数字以第八/九阶段报告与原始测量文件为准，凡与第八阶段报告不一致处逐项列出，不擅自改动原报告。
- 本报告性质：**只做核查与文档整理，不改生产模块**（Van-ADBlock/Base/AppCleanup/YouTube/scripts/ 下的模块与脚本均未动）。缺项只列出，不擅自改 README（改不改由协调员定）。

## 0. 核查结论先行

- **§17.1 上游报告：基本齐全，2 处缺口**。phase2 合成报告 + 4 份 research 文件（kelee/adrules/video/compat，约 211 KB）+ `Audit/Sources.json`（40 条）+ `THIRD_PARTY_NOTICES.md` 构成上游报告主体；缺口：(1) §17.1 要求的“资源开销”未按上游逐项量化（只有定性描述）；(2) `Sources.json` 中 12 个条目的原始文件路径未核实（记 unknown，LOWERTOP 为 README 索引仓，模块实体不在仓内）。
- **§17.2 覆盖矩阵：存在，状态诚实，但 2 处数据不一致**。`Audit/coverage-matrix.json` 52 条目，状态分布以 entries 数组实测为准：已实现 13、部分实现 10、暂不支持 26、因授权问题放弃 2、因安全问题放弃 1；**文件头的 `counts` 字段（22/4/2/1）与 entries 数组不一致，是过期数字**；“已失效”状态在词汇表里有、但无任何条目使用（YouTube 音乐后台播放的失效折进 YouTube 条目的 notes，未单独成条）；4 个条目 notes 为空；50/52 条目 device 为“未验证”，仅 2 条“部分验证”——**未把“上游宣称支持”计入已验证能力**，诚实性通过。
- **§17.3 冲突/耦合报告：本阶段补齐**。见 `Audit/phase10-conflict-coupling.md`（整合 phase8 去重/解耦与 phase9 降级矩阵，按 §17.3 十一项结构）。
- **§17.4 性能审计：齐全（静态测量部分），真机部分全部未验证**。见本报告 §2 摘要；原始报告 `Audit/phase9-performance.md`（320 行）+ 测量脚本与原始数据齐全；**无任何真实设备 CPU/内存/耗电/发热数字**（明确标注未验证，符合任务书 §8.8“不得伪造”的要求）。
- **§17.5 安全审计：不存在**。由另一位审计员并行在做，本核查员只核对存在性与结构，不替它写结论。**本报告撰写时，`Audit/` 下无任何安全审计文件**（grep `*security*` / `*10-*` 均为空）。
- **§17.6 真实模块：存在且为最新构建**。4 个模块文件 + `scripts/` 9 个脚本，SHA256 与第九阶段基线一致，build.py 重跑字节一致，check.py 全过（1 warning）。
- **§17.7 使用维护说明：README 基本齐全，但缺 6 项**（见 §3）：CA 证书要求、故障排查、性能异常处理、独立禁用、版本回滚、后续维护流程均无；另有 2 处与 Van 2026-12-10 13:40 决定不一致（README 以拆分三模块为主口径，未写明 Van 目前只用合集；main 分支仍是 2026-12-09 均衡版 3,873 行，未含第八/九阶段内容）。

## 1. §17 逐项核查表

### 1.1 §17.1 上游资源调研报告

| §17.1 要求字段 | 交付物 | 核查结果 |
|---|---|---|
| 官方网址 | `Audit/Reports/phase2-synthesis-2026-12-10.md` + `research/*.md` + `Audit/Sources.json`（40 条，含来源网址） | ✅ 有 |
| 项目定位 | phase2 合成报告 §1–§4（可莉/广告库/视频/兼容性四节） | ✅ 有 |
| 维护状态 | phase2 §2：13/15 活跃（最近推送 2026-12-02～12-09）；blackmatrix7 已归档停更（最后推送 2026-10-27）、cynizy 停滞 fork（2026-05-12 后无更新） | ✅ 有 |
| 最近有效更新 | 同上；Maasea 2026/7/19 后无更新、Biliverse v0.7.5（2026-10-17）等逐项有 | ✅ 有 |
| 原始作者 | `Sources.json` 40 条逐项有；`THIRD_PARTY_NOTICES.md` 逐项有 | ✅ 有 |
| 许可证 | `Sources.json` license 字段（SPDX / none / unknown）；`THIRD_PARTY_NOTICES.md` 逐项有；Van 2026-12-10 10:59 定版口径：GPL/AGPL 代码一律不并入、重写代替 | ✅ 有 |
| 功能覆盖 | phase2 §1–§4 + `coverage-matrix.json` 52 条目 | ✅ 有 |
| 实现技术 | research 四文件（kelee 638 行 / adrules 358 行 / video 271 行 / compat 648 行） | ✅ 有 |
| Shadowrocket 兼容性 | `research/compat.md`（18 个典型转换坑 + 28 项转换检查清单；证据等级分官方/社区/推断/待实测） | ✅ 有 |
| 依赖 | `Sources.json` + `THIRD_PARTY_NOTICES.md`；依赖树递归检查见 §17.5（安全审计，并行在做） | ⚠️ 部分：依赖树递归检查属 §17.5 范围，本核查不代断 |
| 资源开销 | — | ❌ **缺**：phase2 合成报告只有定性描述（如“SponsorBlock 不进模块”“MITM 范围大”），**未按上游逐项量化资源开销**（无规则数/脚本体积/请求量的逐项表） |
| 安全风险 | phase2 §1 授权红线、§3 Maasea Worker 第三方数据流、Biliverse Workers 重定向、§4 许可证提醒；`THIRD_PARTY_NOTICES.md` 逐项“注意” | ✅ 有（定性）；逐项的完整安全审计见 §17.5（并行在做） |
| 可吸收价值 | phase2 §1–§4 每节有“结论/推荐增量方向” | ✅ 有 |
| 推荐实现方式 | phase2 §2 推荐增量方向、§3 路线（域名→URL Rewrite→新写 iqiyi.js 等）、§4 定性 | ✅ 有 |
| 不建议集成的原因 | phase2 §1（可莉只记需求、全部自研）、§3（SponsorBlock/ProxyRules 不采用）、§4（Sub-Store AGPL-3.0、Script-Hub GPL-3.0 不可并入） | ✅ 有 |
| 溯源完整性 | `Sources.json`：40 条，含原始作者、原始仓库、原始文件路径、上游 Commit SHA、文件 SHA256、许可证、改动说明与已知限制 | ⚠️ 部分：12 个条目的原始文件路径未核实（记 unknown：CtripAdBlock、DiDiClean、Xiangwan-Xiaohongshu、YouTube.Enhance、YouTubeAd、adlite、weiboad、adultramax、AdvertisingLite.list、AWAvenue.list、BlockHttpDNS.list 及全部 ukix-*.sgmodule）；LOWERTOP/Shadowrocket-First 为 README 索引仓，模块实体不在该仓内，需逐项向原作者仓库溯源；RuCu6/Loon 2026-12-10 核查返回 404（不可达），ukix-xiaohongshu.js 头部引用链记 unverified；`sources/` 实际文件数 23 个（非任务书转述的 25 个） |

**§17.1 结论**：基本齐全，2 处缺口——(1) 资源开销未按上游逐项量化；(2) 12 个条目原始文件路径未核实（记 unknown）。其余字段齐全。

### 1.2 §17.2 功能覆盖矩阵

- 交付物：`Audit/coverage-matrix.json`（52 条目）+ `Audit/Reports/phase2-synthesis-2026-12-10.md` §5 + `research/kelee.md`（可莉目录 275 条快照，2026-11-15）。
- 机器可读字段：app / area / upstream / impl / js / mitm / auth / status / test / device / verified / notes，覆盖 §17.2 要求的 App、广告类型、功能类型、上游来源、实现方式、MITM 需求、JavaScript 需求、安全等级（隐含于 auth/notes，未单列字段）、性能风险（隐含于 notes，未单列字段）、授权状态、实现状态、测试状态、真机验证状态、最后验证日期、已知问题。**缺 2 个单列字段**：安全等级、性能风险未作为独立字段，只有 notes 文字。
- 状态词汇：`meta.status_vocabulary` 含 11 个状态（上游宣称 / 已研究 / 已实现 / 静态测试通过 / 模拟测试通过 / 真机测试通过 / 部分实现 / 已失效 / 暂不支持 / 因安全问题放弃 / 因授权问题放弃），与 §17.2 要求的区分一致。
- **诚实性核查（本核查员独立重算 entries 数组）**：

| 状态 | 文件头 `counts` 宣称 | entries 数组实测 | 结论 |
|---|---|---|---|
| 已实现 | 13 | 13 | 一致 |
| 部分实现 | 10 | 10 | 一致 |
| 暂不支持 | 22 | **26** | ❌ **不一致**：头字段过期 |
| 因授权问题放弃 | 4 | **2**（订阅管理 Sub-Store AGPL-3.0、网络诊断/脚本转换 Script-Hub GPL-3.0） | ❌ **不一致**：头字段过期；phase2 合成报告 §5 亦写 4（含合并项），与数组不符 |
| 因安全问题放弃 | 2 | **1**（支付宝/银行类 SSL Pinning） | ❌ **不一致**：头字段过期；Bilibili Workers 版原样采用在 phase2 §5 计为第 2 项，但矩阵中 Bilibili 条目状态为“暂不支持”，未单列“因安全问题放弃” |
| 已失效 | 1 | **0** | ❌ **不一致**：无任何条目状态为“已失效”；YouTube 音乐后台播放的失效折进 YouTube 条目的 notes（“音乐后台播放：已失效（机制无解，建议移出验收标准）”），未单独成条 |
| 总计 | 52 | 52 | 一致 |

- 真机状态诚实性：**50/52 条目 device 为“未验证”，仅 2 条“部分验证”**（基础·视频贴片/中插广告、YouTube；注：YouTube 的“部分验证”指 iPad 播放正常，非完整真机验收）；test 字段：23 条“静态测试通过”、29 条“未验证”；**无任何条目 test/device 写“真机测试通过”**。未把“上游宣称支持”计入已验证能力——诚实性通过，符合 §17.2“不得将上游宣称支持直接计入项目已验证能力”。
- notes 更新到第九阶段：**是**。8 个条目 notes 追加 phase9 结论（基础·广告域名过滤、YouTube、小红书、抖音、微博、淘宝、京东、拼多多；phase9-report §8），含 fail-open 审计结果（76/95 分项）、max-size、MITM 掩盖数出入；其余条目 notes 仍为 phase2–phase7 口径。**4 个条目 notes 为空**：基础·广告 SDK、基础·信息流/搜索推广、基础·广告自动跳转、隐私·跨应用追踪/用户画像。
- 授权状态：27/52 条目 auth 含“待核查”/“无许可证”/“-”（如抖音“原作者许可待核查”、微博“RuCu6 无 LICENSE；现有脚本来源 zmqcherish，许可待核查”、知乎/高德/百度地图等“待核查”）。属实记录，非虚构。
- **§17.2 结论**：存在、结构对得上 §17.2、状态诚实；**3 处缺口**：(1) 文件头 `counts` 字段过期（22/4/2/1 与数组实测 26/2/1/0 不符），须以 entries 数组为准或更新头字段；(2) “已失效”无条目使用，YouTube 音乐后台播放未单独成条；(3) 安全等级、性能风险未单列字段；(4) 4 个条目 notes 为空。

### 1.3 §17.3 规则冲突与耦合报告

- 交付物：`Audit/phase10-conflict-coupling.md`（本阶段新增，整合 `Audit/phase8-dedup.md`、`Audit/phase8-decoupling.md`、`Audit/phase9-degradation.md`）。
- 结构核对（§17.3 要求十一项全有）：重复规则（§1）、语义冗余规则（§2）、规则优先级冲突（§3）、脚本触发冲突（§4）、MITM 重复（§5）、模块依赖关系（§6）、循环依赖（§7）、跨模块状态共享（§8）、故障隔离情况（§9）、删除与合并规则的原因（§10）、尚未解决的冲突（§11）。✅ 十一项齐全。
- 数字口径：以第九阶段实测为准（302 共 56 条、MITM 875、[Rule] 2,227、[URL Rewrite] 1,441、[Script] 24、[Map Local] 111、[Body] 50）；与第八阶段报告的出入逐项列在该文件 §11.5（45/62 掩盖数、61 对、57 条 302、175 token、16 明文行未复现，原因与建议口径已写）。

### 1.4 §17.4 性能审计报告

- 交付物：`Audit/phase9-performance.md`（320 行）+ 测量脚本与原始数据（`phase9-measure.py/.json`、`phase9-order.py/.json`、`phase9-mitm.py/.json/.txt`、`phase9-regex.py/.json`、`phase9-hostclass.json`、`phase9-regex-timing.js/.json`、`phase9-scripts.py/.json/.txt`、`phase9-build-run{1,2,3}.log`、`phase9-build-before.txt`）。摘要见本报告 §2。
- 结构核对（§17.4 要求十一项全有，见 §2 逐项映射）。✅ 齐全（静态测量部分）；真机部分全部未验证，明确标注。

### 1.5 §17.5 安全审计报告

- **不存在**。本核查员在 `Audit/` 下 grep `*security*` / `*10-*` 均为空；`Audit/Reports/` 下只有 phase1–phase9 报告，无安全审计报告。
- 由另一位审计员并行在做，本核查员只核对存在性与结构，不替它写结论。**结构要求**（§17.5 十项，供并行审计员对照）：所有外部依赖、所有主动网络请求、所有 MITM hostname、所有 JavaScript、所有动态加载行为、所有持久化行为、敏感数据访问、潜在数据泄露风险、拒绝集成的资源、尚未解决的安全问题。
- 已知的安全相关事实（本核查员只转述已有报告，不下新结论）：恒电行已删（§10.1 合规）；script-path 48 条全仓库 raw；MITM 银行/支付 76 个已剔除；`youtube.response.js` 为 132 KB 压缩 bundle、原样拿来用、没逐行审过（README 诚实说明）；weibo_main.js `eval(method)` 第 714 行（参数只来自内部固定路由表，非外部输入，实测无风险）；weibo_main.js Env 类 `runScript`/`getScript`/`fetch` 从未调用但 `runScript` 内含 BoxJS httpapi 地址模板（潜在远程执行面，建议后续专项评估）。

### 1.6 §17.6 实际可用模块

- 交付物核实（本核查员独立实测，2026-12-10）：

| 文件 | 行数 | 字节 | SHA256（前 16 位） | 与第九阶段基线 |
|---|---|---|---|---|
| `Van-ADBlock.sgmodule`（合集） | 3,887 | 258,395 | `a84fa422b78370a2…` | 一致 |
| `Van-Base.sgmodule` | 3,047 | 179,092 | `4a2c20b181805425…` | 一致 |
| `Van-AppCleanup.sgmodule` | 821 | 76,938 | `8fb4d5ef8ab81e87…` | 一致 |
| `Van-YouTube.sgmodule` | 47 | 2,973 | `3bd92c3b7567aed9…` | 一致 |
| `scripts/`（9 个 .js） | — | — | — | 9 个文件齐全（douyin-adblock、jd、pinduoduo、taobao、weibo_launch、weibo_main、xiaohongshu、youtube.request、youtube.response） |

- 逐段计数（合集，本核查员独立实测）：[Rule] 2,227、[URL Rewrite] 1,441、[Header Rewrite] 1、[Body Rewrite] 50、[Script] 24、[Map Local] 111；MITM host 875；302 行 56；script-path 行 24 条（合集）；`max-size=2097152` 恰 16 次、`max-size=-1` 3 次、`max-size=0` 1 次。✅ 与第九阶段报告一致。
- 构建验证（本阶段重跑）：build.py exit 0；check.py `ALL CHECKS PASSED (1 warning(s))`（唯一 warning：合集头 3 个携程 arguments 无引用，预期内）；等价性断言 `split union == single module, MITM sets disjoint` 通过。
- **最新构建**：是。build.py 重跑输出与磁盘文件字节一致（SHA256 不变），即磁盘上的 4 个模块就是最新构建产物。**注意**：`build.py` / `check.py` / `sources/` / `reference/` / `scripts/` / `build.log` 按 phases 4–7 的推送惯例**不进仓库**（仓库自包含问题待 phase 10 决定，见 phase8-report §8）；`Audit/phase9-build-run{1,2,3}.log` 与 `phase9-build-before.txt` 含本地绝对路径（`/home/hatch/workspace/...`），不进公开仓库（phase9-report §8）。
- 模块头：合集 `#!name=Van 去广告`（8 个 arguments：5 个 YouTube + 3 个携程无引用）；Base `#!name=Van 基础去广告`（无 arguments，desc 注明启用顺序）；AppCleanup `#!name=Van App 净化`（无 arguments）；YouTube `#!name=Van YouTube`（5 个 arguments）。✅

### 1.7 §17.7 使用及维护说明

- 交付物：`README.md`。逐项核查见本报告 §3。结论：基本齐全，**缺 6 项**（CA 证书要求、故障排查、性能异常处理、独立禁用、版本回滚、后续维护流程），另有 2 处与 Van 2026-12-10 13:40 决定不一致。

## 2. 性能审计摘要（§17.4 结构）

> 来源：`Audit/phase9-performance.md`（第九阶段性能测量，320 行）+ `Audit/phase9-failopen.md` + `Audit/phase9-degradation.md`。**本节只浓缩已有测量，不编造任何数字；没有的写“未验证”。**全部数字均为静态测量（文件计数、模式分析、Node v24.22.1 Linux 下 V8 相对计时），**没有任何真机数据**。

### 2.1 优化前后规则数量

| 段 | 第七阶段合集 | 第八/九阶段合集（去重后） | 变化 |
|---|---|---|---|
| 总行数 / 字节 | 4,047 行 / 274,691 B | 3,887 行 / 258,395 B | −160 行（−3.95%）/ −16,296 B（−5.93%） |
| [Rule] | 2,291 | 2,227（SUFFIX 1,674、DOMAIN 347、KEYWORD 118、IP-CIDR 55、URL-REGEX 21、AND 12；动作：REJECT 2,152、no-resolve 55、REJECT-DICT 6、REJECT-DROP 6、REJECT-IMG 3、DIRECT 3、PROXY 2） | −64（−2.79%） |
| [URL Rewrite] | 1,530 | 1,441（reject-200 599、reject 409、reject-dict 297、reject-img 80、302 56） | −89（−5.82%，含恒电 1 行合规删除） |
| [Header Rewrite] | 1 | 1 | 0 |
| [Body Rewrite] | 57 | 50 | −7 |
| [Script] | 24 | 24（22 响应 + 2 请求） | 0 |
| [Map Local] | 111 | 111 | 0 |
| MITM host | 1,154 | 875（874 正 host + 1 排除项） | −279（−24.2%） |
| DOMAIN-KEYWORD | 121 | 118 条独立规则（另 2 处嵌在 AND 规则内） | −3 |

- 拆分三模块对照：Base 3,047 行 / 179,092 B（[Rule] 1,817、[URL Rewrite] 1,208、[Header] 1、[Map Local] 5、MITM 749）；AppCleanup 821 行 / 76,938 B（386 / 230 / — / 50 / 21 / 106 / 124）；YouTube 47 行 / 2,973 B（24 / 3 / — / — / 3 / — / 2）。拆分合计 3,915 行 / 259,003 B，比合集多 28 行（+0.72%）/ 608 B（+0.24%），全是模块头重复开销，静态代价上与合集无实质差别。

### 2.2 JavaScript 数量

- 24 条 [Script] 条目，对应 **9 个脚本文件**：douyin-adblock.js（2,031 B）、youtube.response.js（132,973 B）、youtube.request.js（43,442 B）、taobao.js（3,022 B）、jd.js（7,118 B）、pinduoduo.js（3,373 B）、xiaohongshu.js（16,579 B）、weibo_main.js（24,568 B）、weibo_launch.js（989 B）。
- 触发面：http-response 22 条、http-request 2 条。拆分对照：AppCleanup 21 条、YouTube 3 条、Base 0 条。
- 优化前后 JavaScript 数量变化：**0**（第七阶段 24 条 → 去重后 24 条，未增减）。

### 2.3 MITM 域名数量

- 合集 875 → 第七阶段 1,154，−279（−24.2%）。构成：874 正 host + 1 排除项 `-i.vip.iqiyi.com`。
- 死 host 为 **0**（独立复测与 check.py 第 7 项一致）。
- 被 [Rule] REJECT 掩盖的 MITM host：**78 个**（worker 1 口径，建议口径；第八阶段报告的 62 个未复现，另有 worker 3 的 82–83 / 95 并存，见 `Audit/phase10-conflict-coupling.md` §11.5）。
- MITM 通配符：`*.` 前缀 41 个；被另一 `*.` 覆盖 70 个；mid-`*` 32 个（报告口径）/ 27 个（复核脚本口径）；裸 IP 12 个 + IP 通配 2 个 + IPv6 字面量 1 个。

### 2.4 正则复杂度

- **无灾难性回溯**（Node V8 实测全部线性/平坦）。被测模式与对抗输入（中位耗时，单次匹配，相对数，非 iOS 耗时）：
  - P1 `(?:[^#?&]+&)*position=[^2]+`（整条 URL Rewrite 行）：查询串 10 / 100 / 1,000 / 5,000 段（URL 长 0.1 / 0.8 / 9.8 / 57.8 KB）→ 0.0006 / 0.0040 / 0.0469 / 0.2762 ms（约线性）。
  - P2 `.+?\.tc\.qq\.com` 任意 host：host 长 10 / 100 / 1,000 / 5,000 段 → 0.0003 / 0.0013 / 0.0051 / 0.0291 ms（线性）。
  - P3 `.*\.xima.*\.com`：host+路径长 48 / 318 / 3,018 / 15,018 字符 → 0.0005 / 0.0013 / 0.0120 / 0.0621 ms（线性）。
  - P4 `(\.[a-zA-Z0-9_-]+){1,4}` 有界重复：均为 0.0003 ms（平坦）。
  - P5 对照字面 host：0.0001 ms。
  - P6 微博 `/\{.*\}/`（响应体）：体 1 KB / 10 KB / 100 KB / 1 MB（含闭合 `}`）→ 0.0012 / 0.0107 / 0.1056 / 1.0870 ms（线性）；无闭合 `}` 时 1 MB 为 3.9783 ms（仍线性）。
  - P7 拼多多 `__NEXT_DATA__`（响应体，无标记）：HTML 1.5 KB / 15 KB / 150 KB → 0.0017 / 0.0159 / 0.1584 ms（线性）。
- 1,441 条 URL Rewrite pattern 全量编译后，扫一个普通 URL 的中位耗时 **0.27–0.41 ms**（V8，4 个样本 URL；1,429 条可编译，12 条原子组除外）。这是全集串行扫描的相对数，客户端实际可能首-match 短路、引擎也不同，仅作量级参考。按 pattern 数等比外推，第七阶段 1,530 条约 0.29–0.44 ms——即去重约省 6% 的扫描量（外推值，仅作方向参考，未实测第七阶段文件）。
- [URL Rewrite] pattern 分类（合集 1,441 条）：字面 host 1,166、其他正则 host 181、任意 host 正则（首位 `.*`/`.+`）80、中段任意 host 14。未锚定 pattern 25 条；`http://` 明文行 18 条（16 锚定 + 2 未锚定，其中 4 条是 HTTP-DNS 拦截的 IP 直连行，属有意为之）。嵌套量词 136 条（130 条 `(?:[^#?&]+&)*` 段重复 + 9 条有界重复，3 条同时含两种）；**没有** `(x+)+` / `(x*)*` 形的无界嵌套。原子组 `(?>...)` 12 条（防回溯写法；JS 正则里不合法，见下）。
- [Rule] DOMAIN-KEYWORD 118 条：最短 5 字符，无重复值；每连接最多 118 次子串匹配（另有 2 处嵌在 AND 规则内，grep 命中 120 次即由此来）。无单字符/双字符关键字。
- 脚本内正则：9 个脚本共约 90 个正则字面量（提取有噪音，含注释内斜杠，数字为约数），经逐个筛查**无嵌套量词**。
- **12 条原子组 pattern 在 JS 下无法编译**（`Invalid group`）：全部含 `(?>...)`。这是 JS 正则不支持原子组所致，**不是模块缺陷**——Shadowrocket 用 ICU/NSRegularExpression flavor，原子组合法；且原子组本身是防回溯的优选写法。但后果是：这 12 条无法用 Node 做计时/等价测试，Node 侧的测试覆盖有 12 条缺口。
- `$1` 捕获引用全模块 **0 行**（第八阶段静态数，第九阶段沿用，未重算）。

### 2.5 脚本触发条件

- 24 条 [Script] 逐条列于 `Audit/phase9-scripts.txt`（pattern 全文）。触发条件均为精确域名 + 接口路径（如抖音信息流、淘宝开屏、京东 `client.action`、小红书 12 条、微博 4 条、油管 player/browse/next）。
- 体积守卫（模块级）：16 条有 `max-size=2097152` + `timeout=5`（淘宝 2＋京东 1＋拼多多 1＋小红书 12）；7 条无有效上限：抖音 `max-size=0`（1 条）、油管 3 条 `max-size=-1`、微博 4 条无 `max-size` 字段。`max-size=0` 与“无字段”的语义未在任务书/客户端文档里核实——只报实测值，不代断语义（须真机或文档确认）。
- 文件级：9 个脚本逐一 grep，**没有任何一个含响应体大小守卫**（无 `body.length` 比较、无 MAX 常量、无截断逻辑）。
- 会在大响应体上运行的脚本：`youtube.response.js`（player / browse / next / search 等响应，YouTube 的 player 响应常在数百 KB 量级，`binary-body-mode=1` + `max-size=-1`，无上限）、`douyin-adblock.js`（aweme feed 流响应，`max-size=0`）、`weibo_main.js`（cardlist / timeline 等时间线响应，卡片多时可达 MB 级，无 `max-size`）、`xiaohongshu.js`（homefeed / videofeed 等信息流响应，但有 2 MiB 上限 + 5 s 超时兜底）。其余（淘宝/京东/拼多多开屏类）触发的是小配置响应，2 MiB 上限足够。

### 2.6 脚本测试执行时间

- **Mock 容错审计**（`Audit/phase9-failopen.md`，node v24.22.1 `vm` 沙箱，`vm` 超时 5000 ms 与模块 `timeout=5` 对齐）：95 用例 **76 PASS / 19 FAIL**；`$done` 恰好一次 77/95 用例，18 个用例 0 次，无任何用例调用 2 次及以上。协调员独立重跑 `node run.js`，结果完全一致（76/95，失败用例 ID 相同）。
- 分脚本：douyin-adblock.js 11/11、jd.js 10/10、taobao.js 9/9、youtube.response.js 10/10、pinduoduo.js 7/8（pdd-07 超时）、xiaohongshu.js 11/12（xhs-07 改坏响应）、weibo_launch.js 5/8、weibo_main.js 6/16、youtube.request.js 7/11。
- **唯一性能失控**：pinduoduo.js 1.52MB HTML / 2 万 div 在 mock 中耗时 **25.9 秒**，远超模块 `timeout=5`（0.15MB→131ms、0.37MB→1.5s、0.75MB→6.3s、1.52MB→25.9s，约平方级）；1.52MB 在模块 `max-size=2MB` 之内，即允许进入脚本的体量本身就足以超时。**JSC 与 V8 的耗时存在差异，结论以“是否调 `$done` / 是否放行”为准，不以毫秒数断言真机**。
- 其余脚本大体量用例：douyin-adblock.js 约 4.32MB 约 60 ms、jd.js 约 4.51MB 约 90 ms（Mock 环境相对数）。
- **未覆盖**：真实 protobuf 响应体（无合法 player/browse 样本）、真机行为。

### 2.7 响应体处理范围

- 处理范围按触发面判断（§2.5）：开屏类为小配置响应；信息流/时间线类为分页 JSON（可达数百 KB 至 MB 级）；油管 player/browse/next/search 等响应（数百 KB 量级）；拼多多扫码取件页为 HTML（实测 1.52MB 超线性，见 §2.6）。
- **不处理大型音视频流**：无任何脚本对媒体流执行处理；任务书 §5.4“不得为了视频广告过滤而处理全部媒体流量”得到遵守（油管只处理控制接口与广告元数据）。

### 2.8 额外网络请求

- **正式模块默认不主动向第三方发起额外网络请求**。9 个脚本热路径出站调用全为 **0**（`$httpClient`/`$task.fetch` 只存在于 Env 类定义中，11 个 YouTube 用例全程记录为 0）。
- 例外与观察项：youtube.response.js 未匹配路由时发一条“脚本需要更新”系统通知（`$notification`，当前 pattern 已收窄到 10 条已知路径，与脚本路由表完全对应，故当前不可达，放宽 pattern 后会通知刷屏）；weibo_main.js Env 类中 `runScript`/`getScript`/`fetch` 从未被调用，但 `runScript` 内含 BoxJS httpapi 地址模板，构成潜在远程执行面，建议后续专项评估是否删除；weibo_launch.js 正常路径在 JSON 体后追加字面 `'OK'`（上游原样行为）；xiaohongshu.js `live_photo/save` 会用缓存伪造成功响应（功能设计）。
- 恒电行（重定向到第三方仓库 raw 脚本）已于第八阶段合规删除；当前 script-path 48 条全为自有仓库 raw，无第三方动态脚本引用。

### 2.9 已优化的性能热点

| 热点 | 优化 | 效果（静态） |
|---|---|---|
| [Rule] 父级覆盖 | 删 64 行（§1.1） | [Rule] −2.79% |
| [URL Rewrite] 归一化重复 | 删 88 行 | [URL Rewrite] −5.82% |
| MITM 死 host / 误判 | `host_used` 改 token 匹配 + http-only 不计用量 | MITM −279（−24.2%），死 host 0 |
| Body 死代码 | 删 7 行 | [Body] 57→50 |
| 构建期清理 4 组（第六阶段） | 京东/拼多多/滴滴/闲鱼近重复行统一归一到 `reject-200` | 净 −5 行（正确性依赖 first-match 前提，须真机验证 D-18~D-20） |
| 正则 | 无灾难性回溯；原子组 12 条为防回溯写法 | 全部线性/平坦（V8 相对数） |
| 拆分 | 三模块合计只比合集多 28 行 / 608 B | 静态代价无实质差别；单个模块更小，利于按需加载与故障隔离 |

- **解析/加载代价估算**（静态，方法已标注：以行数/字节数与规则总数为代价代理变量，假设解析与加载代价与规模大致成正比；不假设具体系数）：合集相对第七阶段代价下降；MITM 降幅最大（−279 host），每 TLS 握手的 MITM 判定与证书开销随 host 数下降（方向性判断，无设备数）。**以下全是静态估算，不是设备实测**；不含任何 CPU / 内存 / 耗电 / 发热数字。

### 2.10 尚待验证的 CPU、内存、电池及发热问题（明确写：无真实设备数字）

- **CPU 占用 / 内存占用：未验证，不采集、不编造**。iPhone 上无系统级 CPU/内存精确读数（device-plan P-06 已明确）；任务书 §8.8 要求对照组比较，但**无任何设备 CPU/内存数字**。
- **电池消耗：未验证**。无真机数据；采集方法已定（device-plan P-06：设置 → 电池中 Shadowrocket 的耗电占比 + 测试前后电池百分比；R-17：日常使用 1 天记录），**尚未执行**。
- **设备发热：未验证**。无真机数据；采集方法已定（P-06：体感三档 不烫 / 温热 / 烫手 + 室温记录；R-17：每 4 小时一次），**尚未执行**。
- **请求延迟 / 额外网络请求：未验证**（无直接读数；以 App 启动耗时秒表与加载失败次数作代理，见 §2.11）。
- **脚本触发频率 / 脚本执行时间 / 响应体处理规模：未验证**（无 iPhone 端直接读数；以“广告出现次数 + 卡顿次数”作代理指标，不得写成毫秒级实测）。
- **错误率：未验证**（Shadowrocket 请求记录中的失败请求数，如日志提供；否则记为无法采集）。
- **App 启动时间 / 视频播放稳定性：未验证**（采集方法已定：秒表计时，人工误差约 ±0.5 秒；YouTube 5 分钟视频广告次数、卡顿次数、是否闪退）。
- **全部性能方向性判断**（§2.9）：规则数下降是否体现在启动/加载时间、每连接延迟、耗电与发热上——须任务书 §8.8 的 A/B/C/D 对照组，同设备、同系统、同 App 版本、同网络、同亮度、相似负载下测，**尚未执行**。

### 2.11 真机性能测试方法（对照组 A–D 规程）

> 来源：`Audit/phase9-device-plan.md` §3（P-01~P-07）。**全部未执行**，只写规程，不写结论。

- **P-01 对照组搭建与基线记录**：按 §1 记录基线（设备、系统、Shadowrocket 版本、亮度固定值、网络）；列出受测 App 清单与版本号，全程不升级 App、不升级系统；每个对照组测试前重启 Shadowrocket（不断网），并记录切换时间。产出一份对照条件记录表，四个组共用；任一条件变化即在表中注明。
- **P-02 对照组 A：仅场景主配置，无通用模块**：停用全部模块（合集停用；不卸载）；按 P-06 跑一轮指标采集；恢复模块后继续。得到 A 组基线数据。
- **P-03 对照组 B：当前仓库已有模块（去重前合集 `1c3b5ee8`）**：停用当前合集 → 装回 `1c3b5ee8` 版合集（4,052 行）→ 按 P-06 跑一轮 → 装回合集新版。注意 `1c3b5ee8` 含恒电行与未去重冗余，仅作对照用，测完即换回新版。
- **P-04 对照组 C：优化后的通用模块（合集新版，3,887 行）**：启用合集新版 → 按 P-06 跑一轮。得到 C 组数据（即当前日常状态的性能）。
- **P-05 对照组 D：优化后的全部常驻模块与专项模块组合**：**合集形态下 C 与 D 是同一文件，无法区分——本项不执行对照测试**，记录为“暂缓”：待拆分三模块启用后，D 组改为 Base + AppCleanup + YouTube 三模块全开，与 C 组对照；在此之前，D 组数据空缺，不拿 C 组数据冒充。
- **P-06 指标采集方法（A/B/C 三组共用，每组一轮约 30 分钟，操作脚本固定）**：(1) 冷启动淘宝、京东、拼多多、抖音、小红书、微博、YouTube 各 1 次，秒表计时启动耗时（点击图标到首页可交互为止）；(2) 每个 App 内滑动/刷新约 2 分钟，记录广告出现次数（开屏/信息流/视频贴片分开计）；(3) YouTube 播放 1 条 5 分钟视频，记录贴片/中插广告次数与卡顿次数；(4) 测试前后各记录一次“设置 → 电池”中 Shadowrocket 的耗电占比与电池百分比；(5) 测试中每 10 分钟记录一次机身发热体感（三档）与室温；(6) 记录 Shadowrocket 请求记录中的错误/失败请求数（如日志提供）。指标与数据来源对照表见 device-plan §3 P-06（含 16 项指标的采集方法与局限说明，其中 CPU/内存明确不采集、不编造）。
- **P-07 数据汇总与结论规则**：三组数据齐后逐项对比；差异小于测量误差（启动时间 ±0.5 秒、电池百分比 ±1%）的记为“无显著差异”；广告出现次数、卡顿次数按实记录；结论只写“观测到 / 未观测到”，不写“证明 / 优化 X%”之类超出数据的表述；CPU/内存两项保持空缺，不得补填。
- 控制要求（任务书 §8.8）：对照组之间尽量使用同一设备、同一系统版本、同一 App 版本、同一网络、同一亮度、相似的使用负载；记录测试时长、测试条件和数据来源。

## 3. 使用文档核查（§17.7，README 逐项）

核查对象：`README.md`（当前版本，含第八阶段更新）。核查方法：全文通读 + 关键词计数（证书 0、CA 0、回滚 0、回退 0、故障 0、排查 0、异常 0、性能 0、禁用 0、维护 0、更新 2、依赖 1、启用顺序 2）。

| §17.7 要求 | README 现状 | 核查结果 |
|---|---|---|
| 自有 GitHub 模块链接 | 有：dev 分支 4 个模块链接（Base / AppCleanup / YouTube / 合集），`https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/…`；仓库必须是公开的，否则拉不到 raw；main 分支仍是 2026-12-09 均衡版（3,873 行），未含第八阶段的去重与拆分 | ✅ 有 |
| 推荐常驻模块 | 有（隐含）：安装节先列拆分三模块、再列合集（兼容件）；文件表列出 4 个文件与 `scripts/` | ⚠️ 部分：未明确写“推荐常驻”清单；且**与 Van 2026-12-10 13:40 决定不一致**——README 以拆分三模块为主口径，未写明 Van 目前只用合集（去重后 3,887 行版）、拆分三模块暂不上机 |
| 可选模块 | 有（隐含）：“不覆盖的”一节（Telegram / X / Instagram / 支付宝银行类 / 养基宝 / 抖省省 / 豆包）与“v1 没收的”一节 | ⚠️ 部分：未明确列出“可选模块”清单（如双语字幕候选、Bilibili 专项候选均未并入，README 未提） |
| 启用顺序 | 有：文首“启用顺序：Base → AppCleanup → YouTube”；Base 与 YouTube 模块 desc 内亦注明 | ✅ 有（但只写拆分形态；合集单文件无顺序问题，未单独说明） |
| 依赖关系 | 有（部分）：文件表写 `scripts/` 全部 9 个 `.js`，模块里的 script-path 全部指向这里；“已知外部依赖”一节写 kelee.one Map Local 已删 | ⚠️ 部分：未写模块间依赖关系（Base/AppCleanup/YouTube 之间无必需公共依赖、缺失时按矩阵降级）、未写 MITM 对证书的依赖、未写 4 条跨模块 KEYWORD 覆盖关系 |
| MITM 设置 | 有：MITM 共 875 个 host（含 1 条排除项），全部带 `%APPEND%`；取并集口径；76 个银行/支付/金融/微信安全域名剔除清单全文；`*.bcebos.com` 不在剔除之列的说明 | ✅ 有 |
| CA 证书要求 | — | ❌ **缺**：全文无“证书”/“CA”一词；未写 Shadowrocket 根证书的安装、信任路径（设置 → 通用 → VPN 与设备管理 → 描述文件 / 证书信任设置）、未信任时的表现（MITM 相关净化不生效、[Rule] 层仍生效）、证书与模块版本的关系 |
| 故障排查 | — | ❌ **缺**：全文无“故障”/“排查”/“异常”一词；未写模块加载失败、MITM 不生效、开屏广告复现、App 打不开、登录/支付异常时的排查步骤；未写 Shadowrocket 请求记录/日志的查看方法（device-plan D-01~D-06 的判定方法只在真机方案里，未进 README） |
| 性能异常处理 | — | ❌ **缺**：全文无“性能”一词；未写耗电/发热/卡顿/启动变慢时的处理（停用模块对照、回滚路径三选一、记录方法）；未写 7 条脚本无体积上限与 pinduoduo 超线性耗时的已知风险 |
| 独立禁用 | — | ❌ **缺**：全文无“禁用”一词；未写逐个模块停用/启用的方法、停用后的降级表现（8 种组合矩阵只在 `phase9-degradation.md`，未进 README）；未写“停用是安全的、可逆的”与“损坏不是停用”的区分 |
| 版本更新 | 有（部分）：“上游同步规矩”一节（拉新版源文件 → diff → 只合广告相关改动 → 重新跑构建核对 MITM 与脚本 → 再推仓库；来路不明的改动不合；银行/支付类域名永远不进 MITM） | ⚠️ 部分：只有上游同步规矩，**无用户侧的版本更新步骤**（如何从 dev 分支拉新版模块、如何确认 SHA256/行数、更新后如何回归抽查）；无版本号/CHANGELOG（任务书 §16 要求正式发布资源应有版本号、Commit SHA、SHA256、来源记录、变更记录、审计记录、测试结果、回滚方案——README 未提供） |
| 版本回滚 | — | ❌ **缺**：全文无“回滚”/“回退”一词；三条回滚路径（合集版本回退 → `1c3b5ee8` 临时回退件；形态回退 拆分 → 合集；全停 → 仅主配置）只在 `phase9-degradation.md` §7，未进 README；未写回滚后的最小回归抽查（R-01~R-18 抽查项） |
| 后续维护流程 | — | ❌ **缺**：全文无“维护”一词；未写长期更新维护机制（任务书 §16 的检测 → 候选 → 固定 SHA → diff → 授权核查 → 安全审计 → 适配 → 去重 → 测试 → 候选 PR → 人工审核 → 真机验收 → 发布流程）；未写 GitHub Actions 的最小权限与不自动合并要求；未写仓库自包含问题（build.py/check.py/sources/reference/scripts 是否进仓库，待 phase 10 决定） |

**§17.7 缺项清单（共 6 项缺 + 3 项部分 + 2 处与 Van 决定不一致）**：

缺项：
1. CA 证书要求（安装、信任路径、未信任时的表现）。
2. 故障排查（加载失败、MITM 不生效、广告复现、App 异常、日志查看方法）。
3. 性能异常处理（耗电/发热/卡顿/启动变慢的处理与记录方法）。
4. 独立禁用（逐模块停用方法、停用后的降级表现、停用与损坏的区分）。
5. 版本回滚（三条路径 + 回滚后的最小回归抽查）。
6. 后续维护流程（长期更新维护机制、Actions 规则、仓库自包含问题）。

部分：
7. 推荐常驻模块：未明确写清单；主口径与 Van 13:40 决定不一致（见下）。
8. 可选模块：未明确列出可选模块清单。
9. 依赖关系：未写模块间依赖与缺失时处理、MITM 对证书的依赖、4 条跨模块 KEYWORD 覆盖关系。
10. 版本更新：只有上游同步规矩，无用户侧更新步骤与版本号/CHANGELOG。

与 Van 决定不一致：
11. README 以拆分三模块为主口径，未写明 Van 目前只用合集（去重后 3,887 行版）、拆分三模块暂不上机（Van 2026-12-10 13:40 定）。
12. README 写 main 分支仍是 2026-12-09 均衡版（3,873 行），未含第八/九阶段内容——与 dev 分支现状的差距未在安装节醒目提示（只在文件表下方一行提及）。

**处理**：以上缺项只列出，**不擅自改 README**（改不改由协调员定）。README 其余内容核查无误：覆盖表（11 个 App）、轻量说明（均衡版数据表）、第八阶段数据表（与 phase8-report §4 一致）、MITM 说明（875 host、76 个剔除域名清单）、诚实说明（`youtube.response.js` 132 KB 压缩 bundle 原样拿来用、没逐行审过）、“v1 没收的”清单均与阶段报告一致；未发现 README 数字与模块实测不符（行数、MITM 数、脚本数均与本核查员实测一致）。

## 4. 其他核查发现（不属于 §17 但影响交付质量）

1. **coverage-matrix.json 头字段过期**（见 §1.2）：`counts`（22/4/2/1）与 entries 数组实测（26/2/1/0）不符；phase2 合成报告 §5 亦沿用旧数。建议：以 entries 数组为准，或更新头字段；YouTube 音乐后台播放建议单独成条（状态“已失效”）。
2. **第八阶段报告的 5 个数字未复现**（见 `Audit/phase10-conflict-coupling.md` §11.5）：45/62 掩盖数、61 对、57 条 302、175 token、16 明文行。审计底稿已随 /tmp 清除，无法还原原口径；第九阶段重算值已逐项记录，建议第十阶段固定口径（掩盖数推荐 worker 1 定义，以 78 为准）。
3. **仓库自包含问题未定**（phase8-report §8）：build.py、check.py、sources/、reference/、scripts/、build.log 按惯例不进仓库；是否纳入待 phase 10 决定。本核查未见决定记录，仍为待定项。
4. **phase9-build-run 日志含本地绝对路径**（`/home/hatch/workspace/...`），不进公开仓库（phase9-report §8 已注明）。本核查确认 staging 下的 `Audit/phase9-build-run{1,2,3}.log` 与 `phase9-build-before.txt` 存在，推送时须排除。
5. **§17.5 安全审计缺失**（见 §1.5）：由另一位审计员并行在做；本 PR 若在安全审计交付前开出，须在 PR 描述中明确标注 §17.5 待补（见 `Audit/phase10-pr-description.md`）。

## 附录：核查方法与复核记录

- 独立实测（本核查员，2026-12-10）：4 模块逐段计数、MITM host 数、302 行数、script-path 数、max-size 分布、SHA256；build.py 重跑（exit 0）、check.py 重跑（ALL CHECKS PASSED，1 warning）；README 关键词计数；coverage-matrix.json entries 数组重算；`Audit/` 下安全审计文件 grep（空）。
- 引用文件：任务书 §17/§18/§20；`Audit/Reports/phase2-synthesis-2026-12-10.md`；`research/kelee.md`、`research/adrules.md`、`research/video.md`、`research/compat.md`；`Audit/Sources.json`；`THIRD_PARTY_NOTICES.md`；`LICENSE`（MIT，Copyright (c) 2026 VanXQ）；`Audit/coverage-matrix.json`；`Audit/phase8-dedup.md`；`Audit/phase8-decoupling.md`；`Audit/phase9-performance.md`；`Audit/phase9-failopen.md`；`Audit/phase9-degradation.md`；`Audit/phase9-device-plan.md`；`Audit/Reports/phase8-report-2026-12-10.md`；`Audit/Reports/phase9-report-2026-12-10.md`；`README.md`。
- 本报告未修改任何生产模块文件；未修改 README（缺项只列出）。
