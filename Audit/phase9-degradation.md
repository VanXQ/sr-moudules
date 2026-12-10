# 第九阶段 · 降级与故障隔离矩阵（phase9-degradation.md）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第九阶段（性能与容错测试）——降级矩阵与故障隔离部分
- 权威依据：项目执行任务书 §7（低耦合）、§8.8（性能基准）、§9（防报错/故障降级）、§15.3（模块组合测试）、§15.4（场景回归）
- 基线：`Van-ADBlock.sgmodule`（合集，3,887 行 / 258,395 字节，SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`）；拆分三模块 `Van-Base.sgmodule`（3,047 行）、`Van-AppCleanup.sgmodule`（821 行）、`Van-YouTube.sgmodule`（47 行），分支 `dev/v2-rebuild` 顶端 `dce17799`
- **口径声明（Van 2026-12-10 13:40 决定）**：目前只更新合集，不上拆分三模块。Van 手机上现在是去重后的合集新版（3,887 行），此前试用的 `1c3b5ee8` 已被替代。**合集是当前在用（live）形态，拆分三模块是备选形态。**本文件的 8 种开关组合分析针对拆分形态（分析本身有效，仓库里仍有这三个文件），结论口径按此区分；合集形态的降级见 §4；回滚见 §7。“合集何时下线”已不成立（Van 还在用合集），已从待定清单删除，见 §7.4。
- **验证状态**：本文件全部结论为**静态推断，未经真机验证**。其中“复核通过”的断言指 build.py / check.py / 本阶段复核脚本在静态层面重现通过；凡涉及 Shadowrocket 客户端实际行为（加载顺序求值、损坏模块处理、MITM 语义、执行顺序）之处，均已标注“未验证”，以 `Audit/phase9-device-plan.md` 的真机项为准。**绝不编造真机测试结果。**

## 0. 复核方法与基线结果

复核脚本：`Audit/phase9-verify.py`、`Audit/phase9-verify-mask.py`（只读分析，不改生产文件；`_hosts_from_line` / `_mitm_covers` 逐字复用 build.py 的 token 提取语义）。

| 复核项 | 方法 | 结果 |
|---|---|---|
| build.py 重跑 | `python3 build.py`，与磁盘文件比 SHA256 | 4 文件字节一致；合集 SHA256 与第八阶段报告一致（`a84fa422…`）；等价性断言 OK（`split union == single module`） |
| check.py 重跑 | `python3 check.py` | 9 项全部通过，1 条 warning（合集头携程 3 个开关 `开屏广告/弹窗广告/瀑布广告` 已无引用，预期内） |
| script-path | 全文件 grep + 逐条核对 | 48 条（四文件合计；拆分三模块 24 条、合集 24 条），**0 条非仓库 raw**；去重后 10 个 URL，全为 `https://raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/…`；无跨模块引用（不指向其它模块文件） |
| Script 名唯一性 | 拆分三模块内计数 | 24 个名唯一，无重名（若把合集与拆分模块放一起计数，每个名出现 2 次——这是合集与拆分并存的正常现象，不是重名） |
| MITM 两两不交 | 集合运算 | Base∩App = 0、Base∩YT = 0、App∩YT = 0；三模块并集 == 合集 875 个 host |
| 逐段多重集等价 | Counter 比对 | [Rule] 2,227、[URL Rewrite] 1,441、[Header Rewrite] 1、[Body Rewrite] 50、[Script] 24、[Map Local] 111，拆分并集 == 合集，6/6 一致 |
| Body 重复 pattern | pattern 归一化分组 | 5 组 / 14 行，与第八阶段报告一致（见 §5.4） |
| 未锚定 URL Rewrite | `^` 锚定检查 | 25 行，与报告一致 |
| 跨模块 KEYWORD 保留 4 行 | 逐行定位 | 4 行均在 AppCleanup 内（`-be-pack-sign.pglstatp-toutiao.com` 等），与报告一致 |
| AND 复合行 | 计数 | 12 行，与报告一致 |

## 1. 三模块内容速览（实测数）

| 模块 | 行数 | [Rule] | [URL Rewrite] | [Header] | [Body] | [Script] | [Map Local] | MITM | arguments |
|---|---|---|---|---|---|---|---|---|---|
| 合集 Van-ADBlock（live） | 3,887 | 2,227 | 1,441 | 1 | 50 | 24 | 111 | 875（含 1 排除项） | 8（5 个 YouTube + 3 个携程无引用） |
| Base | 3,047 | 1,817 | 1,208 | 1 | — | — | 5 | 749（含 1 排除项） | 无 |
| AppCleanup | 821 | 386 | 230 | — | 50 | 21 | 106 | 124 | 无 |
| YouTube | 47 | 24 | 3 | — | — | 3 | — | 2 | 5 个 YouTube 开关 |

职责边界（静态归属，见 `Audit/phase8-decoupling.md` §3）：

- **Base**：通用层——广告域名/广告平台/HTTPDNS/隐私过滤；54 条 302 重定向全在此（含 54 条盗版软件站域名 → 官网，见 §5.2）；5 条 [Map Local] 全是滴滴代驾网关（`daijia.kuaidadi.com/gateway`，见 §3 注）；无脚本、无 Body。
- **AppCleanup**：10 个 App 专项（抖音、微博、淘宝、京东、拼多多、小红书、美团、滴滴、携程、闲鱼；Bilibili 残留 8 行 `manga.bilibili.com` 在内）；全部 [Body Rewrite]（50 行）与 21 个脚本在此；同域 302 仅 2 条（淘宝、京东）。
- **YouTube**：独立——24 条 Rule（油管广告域）+ 3 条 URL Rewrite（`*.googleapis.com` 的 adsmeasurement / log_event / ad_break，`reject-img`）+ 3 个脚本（`youtube.response`、`youtube.request.init`、`youtube.request.log_event`）；MITM 仅 `*.googlevideo.com`、`youtubei.googleapis.com`；5 个 arguments（屏蔽上传/选段/Shorts 按钮、字幕翻译语言、调试模式）；`youtube.response.js` 冻结，只读。

## 2. 启用顺序说明

拆分形态的推荐启用顺序为 **Base → AppCleanup → YouTube**（README 与各模块 desc 已注明）。静态核查：

- 47 组 [URL Rewrite] 首-match 依赖（首行 `reject-200` 对尾行 `reject`）全部在同一模块内部；跨模块同 pattern 组为 0（build.py 实测）。
- 27 条 [Rule] 子→父顺序依赖全部在同一模块内部。
- Map Local×URL Rewrite 同端点配对：严格端点口径（同 host + 同路径字面头部）下为 20 个共享端点 / 29 对（见 §5.3）；其中代驾网关 1 对在 Base 内，其余在 AppCleanup 内；**跨模块配对 0 对**（未发现一端在 Base、一端在 AppCleanup 的配对）。
- 小红书 Script×Body 重叠（9 脚本 × 17 行 Body）全部在 AppCleanup 内。
- 结论：**跨模块顺序依赖为 0**——三个模块以任何顺序启用，静态规则集合的求值结果相同。模块列表顺序 Base → AppCleanup → YouTube 仍建议遵守（与合集内 adlite 在前、ultra 在后的历史顺序一致，且 MITM 集合合并的可读性更好），但顺序颠倒不改变静态等价性。客户端实际求值顺序是否确如静态假设，**未验证**（真机项见 device-plan D-01~D-06 的执行顺序观测）。

## 3. 降级矩阵：拆分形态 8 种开关组合（备选形态分析）

图例：● 生效　◐ 部分生效 / 行为变化　○ 不生效。组合记法：B = Base、A = AppCleanup、Y = YouTube。

| 组合 | 通用广告层 | App 专项净化 | YouTube 增强 | 302 重定向 | MITM 规模 | 备注 |
|---|---|---|---|---|---|---|
| 000（无模块） | ○ | ○ | ○ | ○ | 0 | 对照组 A（仅场景主配置）；网络行为不受影响 |
| B only | ● | ○ | ○ | ●（54 条，全在 Base） | 749 | §3.1 |
| A only | ○ | ● | ○ | ◐（仅 2 条同域） | 124 | §3.2；2 个 MITM host 新解密面 |
| Y only | ○ | ○ | ● | ○ | 2 | §3.3 |
| B+A | ● | ● | ○ | ●（56 条全量） | 873 | §3.4；等于合集减 YouTube |
| B+Y | ● | ○ | ● | ●（54 条） | 751 | §3.5 |
| A+Y | ○ | ● | ● | ◐（仅 2 条同域） | 126 | §3.6；2 个 MITM host 新解密面 |
| B+A+Y | ● | ● | ● | ●（56 条全量） | 875 | §3.7；与合集逐段多重集等价 |

### 3.1 B only（仅 Base）

- **生效**：通用广告域名/平台/HTTPDNS/隐私拦截（[Rule] 1,817 + [URL Rewrite] 1,208 + [Header Rewrite] 1）；54 条 302（含 54 条盗版站 → 官网）；5 条代驾网关 Map Local（返回 `{}` 空 JSON，status 200）；MITM 749 个 host。
- **降级**：10 个 App 的专项净化全部缺失——开屏广告（各 App 开屏接口的 URL Rewrite / Map Local / 脚本）、信息流广告、营销弹窗、评论区/详情页净化均不生效；App 内广告只剩通用域名层拦截，效果大幅下降。
- **YouTube**：仅剩通用层对 Google 广告域的拦截；油管 24 条 Rule、3 条 URL Rewrite、3 个脚本全部缺失——视频贴片/中插广告、首页/Shorts 广告、界面增强（屏蔽上传/选段/Shorts 按钮、字幕翻译）均不生效；音乐后台播放增强无。
- **注意**：Base 的 59 个 MITM host 被 Base 自身 [Rule] REJECT 掩盖（见 §5.1），这些 host 的请求在规则层即被拒绝，不会走到 MITM——这是全量组合下也存在的双保险，无行为变化。

### 3.2 A only（仅 AppCleanup）

- **生效**：10 个 App 专项净化完整生效（[Rule] 386 + [URL Rewrite] 230 + [Body] 50 + [Script] 21 + [Map Local] 106 + MITM 124）；4 条跨模块 KEYWORD 保留行仍在 App 内，覆盖有效；2 条同域 302（淘宝、京东）生效。
- **降级**：通用广告域名层缺失——App 专项只覆盖本 App 的业务接口，大量通用广告域名（广告平台、HTTPDNS、隐私追踪）不再被拦截，直通；54 条盗版站 302 缺失（盗版站域名不再重定向到官网）。
- **行为变化（已复核，见 §5.1）**：App 的 19 个被掩盖 URL Rewrite token 中，11 个由 App 自身 Rule 掩盖、8 个由 Base 与 App 同时掩盖、**0 个仅由 Base 掩盖**——因此 A-only 下**没有 URL Rewrite token 被“复活”**，App 专项的拦截集合与全量组合一致。
- **行为变化（已复核，见 §5.1）**：App 的 23 个被掩盖 MITM host 中，2 个**仅由 Base 的 [Rule] 掩盖**——`*.pangolin-sdk-toutiao.*`、`api-access.pangolin-sdk-toutiao.*com`。全量组合下发往这两个 host 的请求在规则层即被 REJECT，永不解密；A-only 下 REJECT 消失，这两个 host 改由 App MITM 解密（新增 TLS 解密面 2 个），其对应的 URL Rewrite / 脚本处理变为可达。最终结果仍是被拦截（MITM 后由 App 的规则处理），但多一次 TLS 握手与解密开销，且解密面扩大——这是 A-only 组合唯一已确认的跨模块行为变化。
- **其余**：YouTube 全部缺失。

### 3.3 Y only（仅 YouTube）

- **生效**：油管 24 条 Rule（`ads.youtube.com`、`pagead*.google.com`、`ads.google.com` 等广告域 REJECT）+ 3 条 URL Rewrite（`*.googleapis.com` 的 adsmeasurement / log_event / ad_break，`reject-img`）+ 3 个脚本（响应改写 + 2 个请求脚本）+ MITM 2 个 host + 5 个 arguments。油管 3 条 URL Rewrite 未被任何 [Rule] 掩盖（已复核），独立启用时行为与全量组合一致。
- **降级**：通用广告层与 10 个 App 专项全部缺失；除油管外的所有 App 均无净化。
- **注意**：Y-only 下 `youtube.response.js` 的 MITM 需求（`youtubei.googleapis.com`、`*.googlevideo.com`）由 YT 自身 MITM 满足，不依赖其它模块。

### 3.4 B+A（Base + AppCleanup，无 YouTube）

- **生效**：通用层 + App 专项全部生效；302 全量 56 条；MITM 873 个 host（749 + 124，两两不交）。
- **降级**：仅缺 YouTube 增强（24 条 Rule + 3 条 URL Rewrite + 3 个脚本 + 5 个 arguments）。油管退化为通用层拦截水平（见 §3.1 的 YouTube 段）。
- **掩盖关系**：与全量组合一致——App 的 19 个被掩盖 URL Rewrite token 与 23 个被掩盖 MITM host 的掩盖方分布不变（含 Base 掩盖的 2 个 MITM host 仍被 REJECT，不解密）。即 B+A 是“无油管的完整净化”，无额外行为变化。

### 3.5 B+Y（Base + YouTube，无 AppCleanup）

- **生效**：通用层完整 + 油管完整；54 条 302；MITM 751 个 host。
- **降级**：10 个 App 专项全部缺失（同 §3.1 的 App 段）；滴滴代驾 5 条 Map Local 在 Base 内，仍生效（与 §3.1 相同）。
- **注意**：无 AppCleanup 即无那 2 个 MITM host 的新解密面问题（host 本身不在 MITM 集合里）。

### 3.6 A+Y（AppCleanup + YouTube，无 Base）

- **生效**：App 专项完整 + 油管完整；MITM 126 个 host；2 条同域 302。
- **降级**：通用广告域名层缺失（同 §3.2）；54 条盗版站 302 缺失。
- **行为变化**：与 §3.2 相同——2 个 MITM host（`*.pangolin-sdk-toutiao.*`、`api-access.pangolin-sdk-toutiao.*com`）由“被 Base REJECT”变为“由 App MITM 解密”，新增 TLS 解密面 2 个。油管部分无行为变化（YT 不依赖 Base，见 §3.3）。

### 3.7 B+A+Y（三模块全开，备选形态全量）

- **生效**：与合集逐段多重集等价（[Rule] 2,227、[URL Rewrite] 1,441、[Header] 1、[Body] 50、[Script] 24、[Map Local] 111、MITM 875），build.py 等价性断言与 check.py 第 9 项均已复现通过。
- **注意**：等价是**规则集合**等价，不是客户端加载行为的保证。以下三点仍须真机验证后才能宣称“与合集行为一致”：(1) 三模块的加载/求值顺序在 Shadowrocket 下是否确如静态假设；(2) Map Local×URL Rewrite 同端点配对的胜者（§5.3）；(3) 小红书 Script×Body 的链式执行语义（§5.4）。在真机验证完成前，B+A+Y 只能表述为“静态等价”，不能表述为“行为一致”。
- **与合集的差异**：合集是单文件（1 次加载、1 份 MITM 集合）；三模块是 3 次加载、3 份 MITM 集合（并集相等）。静态上无差异；客户端的加载开销差异（3 个模块头解析、3 次 MITM 集合合并）无真机数据，不得宣称孰优孰劣。

## 4. 合集形态的降级分析（当前 live 形态）

合集是单文件模块，开关只有两种状态，不存在 8 种组合；降级分析按“整件”与“段”两层写。

| 状态 | 生效 | 降级 / 影响 |
|---|---|---|
| 合集启用（当前） | 全部：通用层 + App 专项 + 油管增强 + 56 条 302 + MITM 875 | 无降级（以静态等价为准；真机行为待验收，见 device-plan） |
| 合集停用 | 全部净化失效，退回对照组 A（仅场景主配置） | 广告恢复；但主配置的网络行为（分流、节点、Tailscale、EasyTier、DNS、IPv6、局域网、NAS 访问）不受影响——合集不含任何 [General] / DNS / 策略组 / FINAL / Host 映射，不碰主配置职责（任务书 §7.5） |
| 合集文件损坏（截断/语法错误） | 未知 | Shadowrocket 对损坏模块的处理（整列表加载失败 vs 仅跳过该模块）**未验证**，属客户端行为，不得静态断言。真机验收中不主动在主力机上做损坏测试；若偶发损坏，优先按 §7 回滚。损坏时的隔离能力是本阶段的已知未知项，见 §6.3 |
| 合集内某段失效（如某脚本抛错） | 其余段继续工作（段间无依赖） | 单脚本异常的影响面限于该脚本的 pattern 命中范围；任务书 §9.1 要求 fail-open（异常时返回原始响应）。各脚本是否逐一实现 fail-open，本次未逐脚本审计，属第十阶段脚本审计范围；矩阵中不假定全部脚本都已 fail-open |

## 5. 掩盖关系与未删冗余的复核（与第八阶段报告的出入）

### 5.1 [Rule] REJECT 的掩盖关系——报告数字未复现

第八阶段报告 / dedup §5 称：[Rule] REJECT 掩盖 45 条 URL Rewrite host 与 62 个 MITM host。本次用 build.py 的 token 提取语义（`_hosts_from_line` + `_mitm_covers`，含 alternation 展开）重算，**未能复现这两个数字**。审计底稿（analyze.py）在 /tmp，已随 VM 换机清除，无法还原审计的计数口径；以下给出本次三种口径的结果，供第十阶段定口径，不定性报告错误。

| 被掩盖对象 | 本次复核（合集口径） | 报告数字 | 说明 |
|---|---|---|---|
| URL Rewrite host token | **101 个**（其中 100 个 scheme 含 https；通配 token 27 个） | 45 | token 级计数；含 alternation 展开产物（如 `api-access.pangolin-sdk-toutiao`、`api-access.pangolin-sdk-toutiao1` 等截断型 token，系正则 alternation 的提取副产物） |
| URL Rewrite 行 | **128 行**（行内至少一个 token 被掩盖） | — | 行级计数 |
| URL Rewrite 精确完整域名 token | **72 个**（非通配、以常见后缀结尾） | — | 最严格口径；仍不等于 45 |
| MITM host | **82–83 个**（字面后缀口径 82；按覆盖类型分：SUFFIX 61 / DOMAIN 19 / KEYWORD-only 3，合计 83） | 62 | 两种口径差 1，源于 mid-`*` host 的字面候选集取法不同；均不等于 62 |

可能导致差异的原因（待第十阶段确认）：(1) 审计在**去重前基线**（4,047 行）上计数，去重删了 64 条 Rule 与 88 条 URL Rewrite 行，掩盖关系随之变化；(2) 计数单位不同（行 / token / host / 注册域）；(3) KEYWORD 子串覆盖是否计入（本次计入；若排除 KEYWORD-only，MITM 数为 79–80，仍不等于 62）；(4) 通配 token / alternation 展开是否计入。**结论：45 / 62 这两个数字目前不可复现，降级分析不以其为准；改用本节给出的分模块数据（§5.1 下表）**。

分模块掩盖数据（本次复核，build.py 口径，可复现）：

| 模块 | URL Rewrite token 被掩盖 | 其中仅由 Base 掩盖 | MITM host 被掩盖 | 其中仅由 Base 掩盖 |
|---|---|---|---|---|
| Base | 82 / 881 | 82（自掩盖） | 59 / 749 | 59（自掩盖） |
| AppCleanup | 19 / 104 | **0** | 23 / 124 | **2**（`*.pangolin-sdk-toutiao.*`、`api-access.pangolin-sdk-toutiao.*com`） |
| YouTube | 0 / 1 | 0 | 0 / 2 | 0 |

关键推论（已复核）：App 的 URL Rewrite token **没有**仅由 Base 掩盖的——A-only / A+Y 下无 URL Rewrite 复活；App 的 MITM host 有 2 个仅由 Base 掩盖——A-only / A+Y 下新增 TLS 解密面 2 个（见 §3.2、§3.6）。其余掩盖关系均为模块内自掩盖或双重掩盖，开关组合不改变其被掩盖状态。

### 5.2 302 重定向——总数过期 1 条

- 报告 §5 称“57 条 302 重定向（54 条盗版软件站域名 → 官网）”。实测当前合集 **56 条**：54 条模式域与目标域不同（盗版站 → 官网，全在 Base 内）+ 2 条同域（`(www.)?taobao.com`、` (www.)?jd.com`，在 AppCleanup 内）。差 1 条即第八阶段合规删除的恒电行（重定向到第三方仓库 raw 脚本，违反 §10.1）。**54 条盗版站 302 的数字仍成立，总数应为 56 条。**是否保留 54 条盗版站 302，仍待 Van 定（与去广告无关的既有行为）。
- 模块分布：Base 54 条、AppCleanup 2 条、YouTube 0 条。B-only / B+Y 下 54 条生效；A-only / A+Y 下仅 2 条同域生效。

### 5.3 Map Local×URL Rewrite 同端点配对——61 对未复现

- 报告称 61 对。本次三种口径：严格端点（同 host + 同路径字面头部）**20 个共享端点 / 29 对**；宽松（同注册域 + 同路径字面头部）21 键 / 30 对；host 级组合数 1,092 对；行级覆盖：98/111 行 Map Local 的 host 在 URL Rewrite 中出现过。**61 对未复现**，可能为去重前基线（1,530 行 URL Rewrite）或更宽的端点定义；审计底稿已失，无法还原。降级分析改用已复核的 20 端点 / 29 对。
- 29 对的分布（代表性端点）：淘宝 `acs.m.taobao.com` 的 mtop 接口 10 对、京东 `api.m.jd.com/client.action` 1 对（URL Rewrite 侧 6 行）、拼多多 `api.pinduoduo.com` 首页 1 对、滴滴代驾 `daijia.kuaidadi.com/gateway` 1 对（Map Local 侧 5 行）、美团 `mall.meituan.com` 开屏/气泡 2 对、抖音 `webcast-open.douyin.com` 1 对、微博 `weibointl.api.weibo.cn/portal.php` 1 对、小红书相关 2 对等。全部配对均为**同模块内**（代驾 1 对在 Base 内，其余在 AppCleanup 内），跨模块配对 0 对。
- 胜者取决于 Shadowrocket 的请求阶段执行顺序（Map Local 与 URL Rewrite 谁先命中），**未知，须真机验证**（device-plan D-01~D-06）。两边都返回 stub（Map Local 返回 `{}` 空 JSON / status 200；URL Rewrite 返回 `reject` / `reject-200` / `reject-dict`），胜者不同则 App 侧观感可能不同（空白内容 vs 请求失败），但均不至于导致 App 崩溃。
- 另：decoupling §4 称“61 对全部在 AppCleanup 内”——实测代驾网关 1 对在 Base 内（URL Rewrite 第 2549 行 + Map Local 第 3040–3044 行），该表述不准确；但“同模块内”这一关键性质仍成立。

### 5.4 Body 重复 pattern 与 Script×Body——复现通过，语义待真机

- Body 5 组重复 pattern / 14 行，**完全复现**（pattern 归一化分组）：小红书 `note/videofeed` ×4、`homefeed` ×3、`note/widgets` ×3、`localfeed` ×2、`search/trending` ×2。jq 载荷各不相同，不可直接删。
- Script×Body 小红书重叠（9 脚本 × 17 行 Body）仍在 AppCleanup 内，未变。
- 待真机确认：多条 `http-response-jq` 是否链式执行（若只取首条，9 行是死代码；若链式，是有意的多遍清洗）、Script 与 Body 的执行顺序（jq 多为裸 `if` 无 `try`，第二遍可能整体失败）。真机项见 device-plan D-07~D-12。**在真机结论出来前，不得删除其中任何一边。**

### 5.5 MITM 通配符与 mid-`*`——报告数字未直接复现

- 报告：通配符冗余“其余 76 个”+ mid-`*` 46 个（去重前审计口径；本次只删了已核实的 1 个 `*.uve.weibo.com`）。
- 本次实测（当前合集 875 个 host）：`*.` 前缀通配符 **41 个**；被另一 `*.` 通配符覆盖的 MITM host **70 个**（其中裸域 65 个、通配符 5 个）；裸域同时被 `*.` 同域覆盖 **65 个**；mid-`*`（`*` 不在首位、或首位 `*` 后不跟 `.`）**32 个**（含 `*.pangolin-sdk-toutiao.*`、`*.feidee.*`、`*.api.weibo.*`、`api*.futunn.com`、`api-access.pangolin-sdk-toutiao.*com`、`103.41.167.*` 等）。
- 差异说明：报告的 76 / 46 是审计在去重前 1,154 个 host 上的计数口径（“被 `*.` 父级覆盖”的定义含裸域被 `*.` 覆盖的情形，且未区分 `*.x` 是否含裸 `x`）；本次 70 / 32 是当前 875 个 host 上按 build.py `_mitm_covers` 语义的计数。两者口径不同，**不得直接比较**；能否删除其余通配符，取决于 `*.x` 是否含裸 `x`、mid-`*` 的实际语义，**须真机验证**（device-plan D-13~D-17）。本次不删、不改。
- 排除项 `-i.vip.iqiyi.com` 保留原样（前导 `-` 疑似片段，不擅动）。

### 5.6 https token 无 MITM 覆盖——175 未复现

- 报告称 175 个。本次按 build.py usage token 口径（`_hosts_from_line` + `_mitm_covers`，仅 https scheme，四段合计）重算：usage token 993 个，无 MITM 覆盖 **164 个**。其中含提取副产物（IP 片段 `119.29.29`、`124.70.194.16`，日期型 `2026.08.29`，截断 token `api-access.pangolin-sdk-toutiao`）与银行类 host（`adv.ccb.com`、`creditcard.bankcomm.cn`、`ms.jd.com` 等，多来自 302 目标或 URL-REGEX 行的 token 提取）。双方口径均有噪声；175 未复现，原因可能为去重前基线或段集合不同。补 MITM 是新增解密面，仍另案定，不在本阶段处理。完整 164 个清单见复核脚本输出（`Audit/phase9-verify-mask.py` 重跑可得）。

### 5.7 其余未删项现况（与报告一致）

- [URL Rewrite] 未锚定行 **25 行**（复现）；明文 `http://` 行：报告称 16 条，本次实测 **[Rule] 13 条 URL-REGEX 明文 http 行**（如 `^http:\/\/go.babytree.com…`，含 2 条 AND 行内嵌），**[URL Rewrite] 0 条明文 pattern**（仅 2 条 302 目标为 `http://`，如 `http://www.kingdee.com/`）。13（或计入目标 15）≠ 16，**未复现**，审计口径不明，列为待核对。
- Script 死分支 3 处（油管 `log_event`、淘宝开屏、京东 6 个 functionId）仍在脚本文件内部，不动条目。
- [Rule] 4 条跨模块 KEYWORD 保留行仍在 AppCleanup 内（见 §0 表）。

## 6. 故障隔离

### 6.1 任一模块停用（disable）

Shadowrocket 模块列表支持逐个开关。静态推断：停用任一模块等价于 §3 矩阵中去掉该模块的组合行；其余模块的规则集合不受影响（无跨模块引用：script-path 全仓库 raw、MITM 两两不交、Script 名唯一、顺序依赖全在模块内）。停用任一模块**不影响**主配置的网络行为（分流、Tailscale、EasyTier、DNS、NAS 访问均不在模块职责内）。唯一已确认的跨模块行为变化是 §3.2 / §3.6 的 2 个 MITM host 解密面变化（A-only / A+Y 下由 REJECT 变 MITM 解密），其余组合无行为变化。

### 6.2 任一模块缺失（未安装）

等价于 §3 矩阵的对应组合行。缺失 Base 时 AppCleanup 与 YouTube 仍可独立加载（MITM 集合不交、无共享依赖）；缺失 AppCleanup 时 Base 与 YouTube 不受影响；缺失 YouTube 时其余两者不受影响。**模块间无必需的公共依赖**——任务书 §7.1 要求的“依赖关系、缺失时处理”在此的答案是：无公共依赖，缺失即按矩阵降级，无连锁失效。

### 6.3 任一模块文件损坏（截断 / 语法错误 / 下载不完整）

- **静态无法断言**。decoupling §5 称“Shadowrocket 按模块列表顺序独立求值”，这是基于模块机制的推断，**未真机验证**。损坏模块是否导致 (a) 仅该模块加载失败、其余模块正常，或 (b) 整个模块列表加载失败、净化全停，或 (c) Shadowrocket 报错但网络直通，**三种可能均未排除**。
- 因此本文件**不宣称**“任一模块损坏不影响其余模块加载”。该项列为已知未知项：真机验收中不主动在主力机上做损坏测试（风险收益不成比例）；若日常使用中偶发损坏，按 §7 回滚处理，并记录实际表现。
- 与之对比：**停用**是安全的、可逆的、已在矩阵中覆盖的操作；**损坏**不是，两者不得混为一谈。

### 6.4 脚本异常（单个 Script 抛错 / 响应格式变化）

- 影响面限于该脚本的 pattern 命中范围（24 个脚本各有独立 pattern；YouTube 3 个、AppCleanup 21 个）。任务书 §9.1 的 fail-open 原则要求脚本异常时返回原始响应、App 继续工作。
- 本次未逐脚本审计 fail-open 实现（try/catch、提前返回、回调结束），属第十阶段脚本审计范围。矩阵中不假定全部脚本都已 fail-open；若某 App 出现加载异常，排查时先停用对应模块（§6.1），再按 §7 回滚。

### 6.5 场景切换时的隔离

模块与场景配置职责分离（任务书 §2.3、§7.5）：模块不含 [General] / DNS / 策略组 / FINAL / Host 映射；切换场景（在家 ↔ 出门 ↔ 境外）只改变网络连接行为，不改变模块启用状态与净化行为。场景切换本身不构成模块故障；若切换后某 App 净化表现变化，优先排查场景配置的分流/DNS 变化，而非模块。场景回归真机项见 device-plan R-15。

## 7. 回滚（按 Van 2026-12-10 13:40 决定改写）

**当前 live 形态是合集**（Van 手机上已装去重后合集新版，3,887 行，SHA256 `a84fa422…`）。拆分三模块是备选形态，尚未上机。回滚按以下三条路径，优先级从上到下：

### 7.1 路径一：合集版本回退（合集新版 → 上一版合集）

适用：合集新版（去重后）出现问题，且问题疑似由去重/清理引入。

1. Shadowrocket → 配置 → 模块，停用当前合集 `Van-ADBlock.sgmodule`（不停用场景主配置）。
2. 从仓库 `dev/v2-rebuild` 分支历史取上一版合集（commit `1c3b5ee8`，4,052 行 / 275,073 字节，去重前、拆分前，Van 此前试用的版本），按同一安装方式装回。
3. 确认 MITM 证书仍为信任状态（证书未变，无需重装；若提示未信任，按 device-plan R-02 检查）。
4. 按 device-plan R-01~R-18 做最小回归抽查（重点：R-03 开屏、R-06 油管、R-09 登录、R-11 视频播放、R-12 NAS 访问）。
5. 注意：`1c3b5ee8` 是临时回退件，不是长期形态——它含恒电行（第三方 raw 脚本引用，违反 §10.1）与 64 + 88 + 7 行未去重冗余；回退后须记录问题现象，待修复后重新升级到去重后合集。

### 7.2 路径二：形态回退（拆分三模块 → 合集）

适用：未来某天拆分三模块上机试用后出现问题。

1. 停用三个拆分模块（Base、AppCleanup、YouTube）。
2. 启用合集新版（同一仓库 `dev/v2-rebuild` 分支的 `Van-ADBlock.sgmodule`，3,887 行）。
3. 三模块并集与合集逐段多重集等价、MITM 集合等价已静态验证（§0），回退后行为与合集一致（真机行为等价性的三点保留见 §3.7）。
4. 按 device-plan R-01~R-18 做最小回归抽查。

### 7.3 路径三：全停（任意形态 → 仅主配置）

适用：问题定位不清、或需快速恢复网络时。

1. 停用全部模块（合集或三个拆分模块）。
2. 网络即退回对照组 A（仅场景主配置）；分流、Tailscale、EasyTier、NAS 访问均不受影响。
3. 定位清楚后再按路径一或路径二恢复。

### 7.4 已撤销的待定项

- **“合集何时下线”不再是待定项**（Van 2026-12-10 13:40：目前只更新合集，不上拆分三模块；他还在用合集）。合集保留为 live 形态，拆分三模块保留为备选形态；何时启用拆分形态，等 Van 后续决定，不设时间表、不催。
- 回滚验证的最小清单固定为 device-plan R-01~R-18 中的抽查项，不另设新表。

## 8. 附录：复核脚本与数字总表

- 复核脚本：`Audit/phase9-verify.py`（段计数、script-path、Script 名、MITM 集合、逐段等价、Body pattern、302/http 行）、`Audit/phase9-verify-mask.py`（掩盖关系、MITM 通配符、https token 缺口；`_hosts_from_line` / `_mitm_covers` 逐字复用 build.py 语义）。两脚本只读，不改生产文件；重跑即得本文件全部复核数字。
- 数字总表（当前合集口径，2026-12-10 实测）：[Rule] 2,227（DOMAIN 347 / DOMAIN-SUFFIX 1,674 / DOMAIN-KEYWORD 118 / IP-CIDR 55 / URL-REGEX 21 / AND 12；动作：REJECT 2,152 / REJECT-DICT 6 / REJECT-DROP 6 / REJECT-IMG 3 / DIRECT 3 / PROXY 2 / NO-RESOLVE 55）、[URL Rewrite] 1,441（302 行 56、未锚定 25、任意 host 正则 79 条沿用第八阶段静态数）、[Header Rewrite] 1、[Body Rewrite] 50、[Script] 24、[Map Local] 111、MITM 875（含排除项 `-i.vip.iqiyi.com` 1 个）、script-path 48 条（去重 10 个 URL）、`$1` 捕获引用 0 行（沿用第八阶段静态数，未重算）。

## 9. 本文件的未做与承接

- 未做真机验证（全部静态推断）；真机方案见 `Audit/phase9-device-plan.md`。
- 未逐脚本审计 fail-open 实现（第十阶段）。
- 未复现的数字（§5.1 的 45/62、§5.3 的 61 对、§5.5 的 76/46、§5.6 的 175、§5.7 的 16）已逐项列出原因与建议口径，待第十阶段用审计方法重算或以真机结论为准；本次不擅自改动第八阶段报告的原文数字，只在本文件记录出入。
