# 第十阶段 · 规则冲突与耦合报告（phase10-conflict-coupling.md）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第十阶段（安全审计、回归测试、更新机制、维护文档及 GitHub PR）之「冲突/耦合整合」部分
- 权威依据：项目执行任务书 §7（低耦合与冲突控制）、§17.3（规则冲突与耦合报告）、§19（第十阶段）
- 基线（本阶段开始，已核实）：分支 `dev/v2-rebuild` 顶端 `951f496d`（第九阶段终态）；合集 `Van-ADBlock.sgmodule` SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`（3,887 行 / 258,395 字节）；Base `4a2c20b1…`（3,047 行）、AppCleanup `8fb4d5ef…`（821 行）、YouTube `3bd92c3b…`（47 行）；`scripts/` 9 个脚本
- 本报告性质：**整合与核查文档，只读，不改任何生产模块**。整合来源：`Audit/phase8-dedup.md`（去重与冲突审计）、`Audit/phase8-decoupling.md`（拆分设计）、`Audit/phase9-degradation.md`（降级矩阵）、`Audit/phase9-performance.md`（性能测量）、`Audit/phase9-failopen.md`（容错审计）
- 数字口径：**全部以第九阶段实测为准**。合集：[Rule] 2,227、[URL Rewrite] 1,441、[Header Rewrite] 1、[Body Rewrite] 50、[Script] 24、[Map Local] 111、MITM 875（含 1 排除项 `-i.vip.iqiyi.com`；正 host 874）、302 共 **56** 条。凡与第八阶段报告数字不一致处，见 §11「出入总表」，以第九阶段实测为准，不擅自改动第八阶段报告原文。
- 真机验证：**全部未做**。本报告所有“通过/等价”均为静态/构建验证；凡涉及 Shadowrocket 客户端实际行为（执行顺序、MITM 语义、损坏处理）之处均已标注“未验证”，以 `Audit/phase9-device-plan.md` 的真机项（D-01~D-20、P-01~P-07、R-01~R-18，共 44 项可执行）为准。

## 0. 结论先行

- **去重全部零行为变化**（第八阶段实施，第九阶段复核通过）：[Rule] −64、[URL Rewrite] −88 + 恒电 1 行合规删除、[Body Rewrite] −7、MITM 净 −279（删 290、增 11）；与 phase7 合集的 diff 核对（逐段多重集差 + 顺序子序列检查）通过；build.py 3 次运行字节一致，check.py 9 项全过（1 条预期内 warning：合集头携程 3 个开关无引用）。
- **[Rule] 内部真冲突为 0**；[URL Rewrite] 47 组不同动作重叠属良性（首行先命中，尾行永不触发）；**跨模块顺序依赖为 0**（47 组首-match、27 条 Rule 子→父、Map Local×URL Rewrite 配对、小红书 Script×Body 全部在同一模块内）；三模块 MITM 两两不交、并集 == 合集；script-path 48 条（四文件合计）全部指向自有仓库 raw，无跨模块引用。
- **唯一已确认的跨模块行为变化**：A-only / A+Y 组合下，2 个 MITM host（`*.pangolin-sdk-toutiao.*`、`api-access.pangolin-sdk-toutiao.*com`）由“被 Base Rule REJECT”变为“由 App MITM 解密”，新增 TLS 解密面 2 个；App 的 URL Rewrite token 则 0 个仅由 Base 掩盖（无复活）。
- **尚未解决的冲突全部集中在客户端语义未知项**：Map Local×URL Rewrite 胜者（29 对，严格口径）、Body 5 组重复 pattern 与 Script×Body 链式执行（小红书 9+17）、`*.x` 是否含裸 `x` 与 mid-`*` 的 MITM 语义、175→164 个 https token 无 MITM 覆盖的反向缺口、54 条盗版站 302 的去留、fail-open 高风险 5 项（见 §10）。其中 Map Local×URL Rewrite、Body/Script×Body、`*.x`/mid-`*` 三项须真机验证后才能定删哪边，**在真机结论出来前不得删除其中任何一边**。
- **数字出入**：第八阶段报告的 5 个数字未复现（45/62 掩盖数、61 对 Map Local 配对、57 条 302、175 个 https token、16 条明文行），原因与建议口径见 §11；审计底稿已随 /tmp 清除，无法还原原口径，第十阶段以第九阶段重算值为准。

## 1. 重复规则（§17.3 第一项）

### 1.1 已删除的精确/归一化重复（第八阶段实施，零行为变化）

| 段 | 删除 | 方法与证明 |
|---|---|---|
| [Rule] | 64 行 | 父级覆盖删除：DOMAIN-SUFFIX 被父级 SUFFIX 覆盖 27 行、DOMAIN 被 DOMAIN-SUFFIX 覆盖 34 行、DOMAIN-KEYWORD 子串冗余 3 行（7 行中的 3 行链式覆盖）。实施条件：同模块内、同动作（REJECT）、覆盖行在合集内始终存在；删除后被删行的匹配集合仍被覆盖行完整包含。精确重复 0、同值不同动作 0、IP-CIDR 重复/重叠 0/0、AND 重复 0 |
| [URL Rewrite] | 88 行 | 归一化去重：去 `^`/`(?i)`、统一 `https?://`→`https://`、`\/`→`/` 后，85 组 / 88 条多余行（同动作 37 组、不同动作 48 组，其中 1 组动作因 build.log 截断无法辨认，见 §11；另有 3 组三重组）。保留每组首行，first-match 语义不变；不同动作组中首行 `reject-200` 与尾行 `reject` 拦截效果相同（仅响应体不同），尾行本就永不触发。精确重复 0。跨模块组 0 组、顺序受阻组 0 组 |
| [Body Rewrite] | 7 行 | 死代码删除：URL Rewrite 在请求阶段已拦截，jq 永收不到响应（闲鱼 2、携程 1、小红书 4）。build.py 按正则断言每条恰好匹配 1 行 |
| MITM | 净 −279（删 290、增 11） | `host_used` 改为 token 匹配 + http-only 行不产生用量；删的 290 = 283（注册域 fallback 误判）+ 7（http-only 产物 6 个 + 通配符清扫 1 个 `*.uve.weibo.com`）；增的 11 个为 alternation 展开漏网。875 = 870 − 7 + 11（正 host 874 + 1 排除项） |

### 1.2 审计数字纠正（第八阶段报告内已记录，第九阶段复核一致）

1. [URL Rewrite] 审计原文“88 组 / 91 行”→ 85 组 / 88 行（3 个三重组双重计数）。
2. MITM 冗余 78 → 本次实删 1（`*.uve.weibo.com`），其余 77 待真机确认 `*.x` 语义后处理（见 §5、§10）。
3. 审计 used 集 870 → 本次 874（−7 http-only 产物 +11 alternation 漏网），差额已逐项闭环。
4. 审计“[Rule] 冗余 68”→ 本次实删 64（4 条跨模块保留，见 §2.2）。

### 1.3 仍存在的重复（未删，原因见 §10）

- [Rule] 4 条跨模块 KEYWORD 保留行（§2.2）。
- Body 5 组重复 pattern / 14 行（§4.2）：jq 载荷各不相同，不可直接删。
- MITM 通配符冗余其余 76 个 + mid-`*` 46 个（第八阶段口径，去重前 1,154 host 基线；第九阶段重算见 §5.3）。
- 57→56 条 302（§7）：与去广告无关的既有行为，须 Van 定。

## 2. 语义冗余规则（§17.3 第二项）

### 2.1 [Rule] 语义冗余：已删与保留的边界

- **已删 64 行**（见 §1.1）：全部满足“同动作、同模块、父级覆盖完整”。
- **保留 30 行“看起来冗余”的 KEYWORD**：DOMAIN-KEYWORD 是子串匹配、严格宽于 SUFFIX（如 `uop.umeng.com.cn` 被 KEYWORD 命中、不被 SUFFIX `umeng.com` 命中），删了会改行为。另 3 行 KEYWORD 链（`push-dc.51y5.net` → `dc.51y5.net` → `c.51y5.net`）同模块，已删前两行，`c.51y5.net` 覆盖仍在。
- **保留 4 行跨模块 KEYWORD**（AppCleanup 内，父行在 Base）：
  - `-be-pack-sign.pglstatp-toutiao.com`
  - `api-access.pangolin-sdk-toutiao.com`
  - `log-api.pangolin-sdk-toutiao-b.com`
  - `log-api.pangolin-sdk-toutiao.com`
  - 原因：删子行会使 AppCleanup 单独启用时失去这 4 条覆盖（Base 未装时无父行可覆盖）。这是**有意保留的跨模块覆盖关系**（保 AppCleanup 单独可用），不是顺序依赖——同动作 REJECT，顺序不影响结果。

### 2.2 [URL Rewrite] 语义冗余：47 组不同动作重叠

- 去重前 47 组不同动作组（可确认数；另 1 组因 build.log 截断无法辨认动作，见 §11）：动作序列按文件顺序为 `(reject-200, reject)` 29 组、`(reject, reject-200)` 10 组、`(reject-200, reject-dict)` 3 组、`(reject, reject-dict)` 1 组、`(reject-200, reject-img)` 1 组、三重组 3 组（`(reject, reject-200, reject)` 1 组、`(reject-dict, reject-200, reject-dict)` 2 组）。
- **注意**：任务书所说的「reject-200 在前、reject 在后」只占 29/47，另有 10 组顺序相反。去重已删 88 行、保留每组首行后，现文件归一化多行组为 **0 组**；保留的首行即原首-match 行，first-match 语义不变。
- 未删的 3 对“同 pattern 不同动作”精确对（美团、anythinktech、zol 各 1 对）已包含在 88 行内。

### 2.3 [Rule] REJECT 对 URL Rewrite / MITM 的掩盖（双保险，有意保留）

掩盖定义（第九阶段 worker 1 口径，建议第十阶段固定采用）：MITM host / URL Rewrite host token 落在一条 [Rule] REJECT（DOMAIN / DOMAIN-SUFFIX）的覆盖范围内。连接层先被 Rule 拒掉，MITM/改写实际不起作用——是双保险，不是死代码。

- **掩盖数口径出入（见 §11）**：第八阶段报告称 45 条 URL Rewrite host / 62 个 MITM host，第九阶段三种口径均未复现。worker 1 重算：MITM 被掩盖 **78 个**（精确 68 + 通配 10；SUFFIX 规则掩盖 59、DOMAIN 规则掩盖 19）；URL Rewrite token 被掩盖 101 个（行级 128 行、精确完整域名 72 个）。worker 3 复核脚本另得 MITM 82–83 / 95（口径差）。**建议口径：worker 1 定义，以 78 为准**（见第九阶段报告 §6 第 5 项，待 Van 定）。
- 分模块掩盖数据（第九阶段复核，build.py 口径，可复现）：

| 模块 | URL Rewrite token 被掩盖 | 其中仅由 Base 掩盖 | MITM host 被掩盖 | 其中仅由 Base 掩盖 |
|---|---|---|---|---|
| Base | 82 / 881 | 82（自掩盖） | 59 / 749 | 59（自掩盖） |
| AppCleanup | 19 / 104 | **0** | 23 / 124 | **2**（`*.pangolin-sdk-toutiao.*`、`api-access.pangolin-sdk-toutiao.*com`） |
| YouTube | 0 / 1 | 0 | 0 / 2 | 0 |

- 关键推论（已复核）：App 的 URL Rewrite token **没有**仅由 Base 掩盖的——A-only / A+Y 下无 URL Rewrite 复活；App 的 MITM host 有 2 个仅由 Base 掩盖——A-only / A+Y 下新增 TLS 解密面 2 个（见 §8.2）。其余掩盖关系均为模块内自掩盖或双重掩盖，开关组合不改变其被掩盖状态。
- **联动风险**：78 个被掩盖 MITM host 是有意保留的双保险，不建议删；但若日后删除对应的 [Rule]，这些 host 的 MITM 会突然生效（新增 TLS 失败面），改动时须联动检查（phase9-performance.md §9 第 6 项）。

### 2.4 其余语义冗余（未删）

- [URL Rewrite] 25 条未锚定行（不以 `^` 开头；23 条 `https://…` + 2 条 `http://…`）与 18 条 `http://` 明文行（16 条锚定 + 2 条未锚定；其中 4 条是 HTTP-DNS 拦截的 IP 直连行，属有意为之）：未锚定是匹配面问题不是重复，明文行是历史遗留，均不属去重范围。另有合集 L3669/L3670/L3671 三条 `http?` 行（见 §10.3）。
- Script 死分支 3 处（油管 `log_event`、淘宝开屏、京东 6 个 functionId）：死的是共享脚本文件内部的分支，不是模块条目；条目本身仍触发脚本的其余分支，改脚本文件是另一项工作，不借拆分动。

## 3. 规则优先级冲突（§17.3 第三项）

### 3.1 [Rule] 内部：真冲突 0

- [Rule] 内部真冲突 **0**（第八阶段审计）。动作分布（合集）：REJECT 2,152、no-resolve 55（即 IP-CIDR 行）、REJECT-DICT 6、REJECT-DROP 6、REJECT-IMG 3、DIRECT 3、PROXY 2。DIRECT 3 行与 PROXY 2 行无冲突（各自域名互不相交，见 phase8 审计）。
- 现文件复核（第九阶段）：子行动作 ≠ 覆盖父行动作的顺序敏感对 **0 对**；残留多行组 0、顺序敏感 Rule 对 0。

### 3.2 [URL Rewrite] 内部：47 组不同动作重叠，良性

- 见 §2.2。首行先命中（first-match），尾行永不触发；去重后现文件归一化多行组 0 组。**但须注意**：去重的正确性依赖“首条匹配胜出”（first-match）的前提——即同 pattern 的多条中只有首条生效。phase 6 构建期清理 4 组（京东/拼多多/滴滴/闲鱼，统一归一到 `reject-200`，净减 5 行）同样依赖该前提；若 Shadowrocket 不是首条胜出，归一后的单条可能行为不同。真机验证 D-18~D-20（京东 `routerAppSplash`、拼多多/滴滴同端点、闲鱼 `splash.ads`，各冷启动 2–3 次）即为该前提的验证项，**全部未做**。

### 3.3 [Rule] 子→父顺序依赖：27 条，全部同模块内

- 64 条被删 [Rule] 按（子类型，父类型，模块）分：DOMAIN 子 34 条（Base 30、App 4）、DOMAIN-SUFFIX 子 **27 条**（Base 22、App 5）、DOMAIN-KEYWORD 子 3 条（Base）。第九阶段独立重验：64/64 均在同一模块内找到同动作的覆盖父行；0 条的覆盖父行在另一模块。
- 4 条跨模块保留 KEYWORD（§2.1）同动作 REJECT，顺序不影响结果，不是顺序依赖。

### 3.4 主配置与模块规则冲突

- 模块不含 [General] / DNS / 策略组 / FINAL / Host 映射，不碰主配置职责（任务书 §7.5）；切换场景（在家 ↔ 出门 ↔ 境外）只改变网络连接行为，不改变模块启用状态与净化行为。场景回归真机项见 device-plan R-15，**未验证**。
- 配置侧残留（phase4 审计线索，待 Van 定）：`play.googleapis.com` 仍在配置（定性待定 + iOS 保留）、`e.crashlytics.com`、Apple 遥测 2 条是否保留、ads.google.com 是否继续拦。模块侧 `metrics.icloud.com` / `metrics-config.icloud.com` 已迁入模块（DOMAIN,REJECT），配置侧同动作保留，两处一致，无冲突。

## 4. 脚本触发冲突（§17.3 第四项）

### 4.1 脚本触发面（合集，第九阶段实测）

- 24 条 [Script]：http-response 22、http-request 2；对应 9 个脚本文件。分布：AppCleanup 21 条（抖音 1、淘宝 2、京东 1、拼多多 1、小红书 12、微博 4）、YouTube 3 条（`youtube.response` + 2 条 request）、Base 0 条。
- 体积守卫（模块级）：16 条有 `max-size=2097152` + `timeout=5`（淘宝 2＋京东 1＋拼多多 1＋小红书 12）；**7 条无有效上限**：抖音 `max-size=0`（1 条）、油管 3 条 `max-size=-1`、微博 4 条无 `max-size` 字段。**文件级**：9 个脚本逐一 grep，**没有任何一个含响应体大小守卫**（无 `body.length` 比较、无 MAX 常量、无截断逻辑）。最大暴露面是油管 player 响应（`binary-body-mode=1` + `max-size=-1`）与微博时间线响应（可达 MB 级）。是否补上限见 §10.2（油管 player 响应可能超 2 MiB，贸然加会截断正常处理，须 Van 定）。
- 脚本触发面与 URL Rewrite / Map Local / Body 的重叠见 §4.2–§4.4。

### 4.2 Script×URL Rewrite：5 对

- 5 对重叠，其中 3 处良性重叠（死分支在脚本文件内，不动条目）。其余 2 对未在报告中单独展开，属“脚本与 URL Rewrite 对同一请求的不同处理阶段”——URL Rewrite 在请求阶段、脚本在响应阶段，阶段不同，不直接冲突；但若 URL Rewrite 已拦截请求，脚本永收不到响应（即 §1.1 的 Body 死代码同类情形），属冗余而非冲突。

### 4.3 Script×Body：小红书 9+17（双重改写风险，未解决）

- 小红书 9 个脚本 × 17 行 Body Rewrite 重叠，全部在 AppCleanup 内。jq 多为裸 `if` 无 `try`，第二遍可能整体失败。
- 待真机确认：多条 `http-response-jq` 是否链式执行、Script 与 Body 的执行顺序。真机项 D-12（小红书 Script×Body 综合：首页刷新、笔记、视频、搜索 5 个动作逐个判定），**未验证**。**在真机结论出来前，不得删除其中任何一边。**

### 4.4 Script×Map Local：京东 1 处，良性子集

- 京东 1 处 Script×Map Local 重叠，属良性子集（Map Local 返回 stub 在先，脚本处理的是另一分支），无冲突。

### 4.5 Body×URL Rewrite：9 对，7 条已删

- 9 对 Body×URL Rewrite 配对中，7 条 Body jq 行是死代码（URL Rewrite 请求阶段已拦截），已删（§1.1）。剩余 2 对未单独展开，属同端点不同阶段处理，无冲突记录。

### 4.6 Body×Map Local：0 对；携程 1 处近似

- Body×Map Local 0 对。携程 1 处近似配对（`/json/` 段差异），须核实（未验证）。

### 4.7 脚本 fail-open 冲突（第九阶段 Mock 审计，95 用例 76/95）

- **高风险（请求挂起，即“异常即不调 `$done`”）**：weibo_main.js（6/16，顶层 `JSON.parse` 第 8、42 行损坏持久化配置致 20+ 接口同时挂起；入口 `JSON.parse(body)` 第 715 行及 `removeTimeLine`、`removeHome`、`skinPreviewHandler`、`removePage`、`removeSearchMain`、`topicHandler` 均无兜底，全程只有一个 `$done` 出口第 720 行）、weibo_launch.js（5/8，全文件 0 个 try/catch；挂载微博开屏链路，挂起即 App 启动受阻）、youtube.request.js（7/11，入口 `Et()` 无 try/catch；`initplayback` 分支挂起直接影响视频起播）。18 个 FAIL 用例为 `$done` 0 次，1 个为改坏响应（xhs-07）。
- **中风险**：xiaohongshu.js `/v6/homefeed` 分支 `data` 为字符串时被逐字符拆成数组返回（第 338 行缺 `Array.isArray` 守卫）；pinduoduo.js 1.52MB HTML 超线性耗时 25.9 秒（超 timeout=5；0.15MB→131ms、0.37MB→1.5s、0.75MB→6.3s、1.52MB→25.9s，约平方级；1.52MB 在模块 `max-size=2MB` 之内，即允许进入脚本的体量本身就足以超时）。
- **通过**：douyin-adblock.js 11/11、jd.js 10/10、taobao.js 9/9、youtube.response.js 10/10（冻结逻辑，顶层 try/catch 兜底，未动）。
- **无无限循环/无界递归**（jd.js 递归深度上限 2）；无 `new Function`/动态代码加载；9 脚本热路径出站调用全为 0；`$notification` 仅 youtube.response.js 未匹配路由一处（当前 pattern 已收窄到 10 条已知路径，与脚本路由表完全对应，故当前不可达，放宽 pattern 后会通知刷屏）。观察项：weibo_main.js Env 类中 `runScript`/`getScript`/`fetch` 从未被调用，但 `runScript` 内含 BoxJS httpapi 地址模板，构成潜在远程执行面，建议后续专项评估是否删除；weibo_main.js `eval(method)` 第 714 行，参数只来自内部固定路由表，非外部输入，实测无风险，记一笔。
- 修复建议 P0–P3 只作提案，未实施，见 §10.1。

## 5. MITM 重复（§17.3 第五项）

### 5.1 MITM 总量与死 host

- 合集 MITM **875**（874 正 host + 1 排除项 `-i.vip.iqiyi.com`，前导 `-` 疑似片段，原样保留）。分模块：Base 749（748 正 host + 1 排除项）、AppCleanup 124、YouTube 2。三模块 MITM 两两不交，并集 == 合集 875。
- **死 host 为 0**（第九阶段独立复测与 check.py 第 7 项一致：每个 host 都被本模块 ≥1 行引用）。精确重复 0。
- 取并集口径：上面所有内容实际需要的 hostname，且至少被一条规则/脚本/rewrite 用到；用不到的 464 个 host 已剔除（多为 adlite/adultramax 其它 App 的脚本才用的域名，以及裸 IP 段）。76 个银行/支付/金融/微信安全域名已从 MITM 剔除（即使上游模块里有），一个没回来。

### 5.2 MITM 被 [Rule] REJECT 掩盖：78 个（建议口径）

- 见 §2.3。78 个 = Base 57 + AppCleanup 21（YouTube 0）；构成：精确 host 68 个 + 通配 host 10 个；按掩盖规则分：DOMAIN-SUFFIX 规则掩盖 59 个、DOMAIN 规则掩盖 19 个。掩盖全部是同模块内的（AppCleanup 的 21 个全由 AppCleanup 自己的 Rule 掩盖，Base 的 57 个全由 Base 自己的 Rule 掩盖）——拆分后单独启用时双保险关系不变。
- 第八阶段报告的 62 个未复现（worker 1：78；worker 3 报告：82–83；worker 3 脚本：95），见 §11。

### 5.3 通配符冗余与 mid-`*`（未解决，须真机验证）

- 第八阶段口径（去重前 1,154 host 基线）：被 `*.` 父级覆盖 78 个，本次实删 1 个（`*.uve.weibo.com`，被 `*.weibo.com` 覆盖，同模块 AppCleanup）；其余 76 个的“裸域是否被 `*.x` 覆盖”在 Shadowrocket 下未实测（`*.x` 是否含裸 `x`），且 3 个裸域（`amemv.com`、`snssdk.com`、`weibo.com`）须先确认；另 46 个 mid-`*` 条目语义未明。
- 第九阶段重算（当前合集 875 host）：`*.` 前缀通配符 **41 个**；被另一 `*.` 覆盖的 MITM host **70 个**（其中裸域 65 个、通配符 5 个）；裸域同时被 `*.` 同域覆盖 **65 个**；mid-`*`（`*` 不在首位、或首位 `*` 后不跟 `.`）**32 个**（报告口径，含 `*.pangolin-sdk-toutiao.*`、`*.feidee.*`、`*.api.weibo.*`、`api*.futunn.com`、`api-access.pangolin-sdk-toutiao.*com`、`103.41.167.*` 等）/ **27 个**（复核脚本口径，不含 `*.x.*` 形与 `103.41.167.*`）——worker 3 自身 deliverable 内的口径差，第十阶段统一定。
- **口径说明**：报告的 76 / 46 与本次的 70 / 32 口径不同，**不得直接比较**；能否删除其余通配符，取决于 `*.x` 是否含裸 `x`、mid-`*` 的实际语义，**须真机验证**（device-plan D-13~D-17：`*.weibo.com` 是否含裸 `weibo.com`、`*.amemv.com` 与子域条目、尾通配 `*.pangolin-sdk-toutiao.*`、前缀 `api*.futunn.com`、双通配 `*.feidee.*` / `*.api.weibo.*`）。本次不删、不改。
- 另：MITM 列表里仍有 12 个裸 IP + 2 个 IP 通配 + 1 个 IPv6 字面量，原样保留。

### 5.4 https token 无 MITM 覆盖（反向缺口，未解决）

- 第八阶段称 175 个；第九阶段按 build.py usage token 口径重算为 **164 个**（usage token 993 个），且提取含 IP/日期型假 token（`119.29.29`、`124.70.194.16`、`2026.08.29`，截断 token `api-access.pangolin-sdk-toutiao`）与银行类 host（`adv.ccb.com`、`creditcard.bankcomm.cn`、`ms.jd.com` 等，多来自 302 目标或 URL-REGEX 行的 token 提取）。双方口径均有噪声；175 未复现，原因可能为去重前基线或段集合不同。
- 例：`acs-m.taobao.com`、`api.yangkeduo.com`、`*.byteimg.com`、`*.amemv.ly`、小红书 rnote 三域、美团 `*.d.meituan.net`、京东 `ms.jr.jd.com`、`googleapis.com`。**补 MITM 是新增解密面，另案定**，不在本阶段处理。

## 6. 模块依赖关系（§17.3 第六项）

### 6.1 依赖总表

| 依赖 | 方向 | 性质 | 缺失时处理 |
|---|---|---|---|
| Base → 无 | — | Base 无外部依赖 | — |
| AppCleanup → 无（必需） | — | **模块间无必需的公共依赖** | 缺失 Base 时 AppCleanup 仍可独立加载（MITM 集合不交、无共享依赖），按 §8 矩阵降级，无连锁失效 |
| YouTube → 无（必需） | — | YouTube 的 MITM 需求（`youtubei.googleapis.com`、`*.googlevideo.com`）由 YT 自身 MITM 满足，不依赖其它模块 | 缺失其它模块时 YT 不受影响 |
| 全部模块 → `scripts/`（仓库 raw） | 模块 → 脚本 | script-path 48 条（四文件合计；拆分三模块 24 条、合集 24 条），去重 10 个 URL，全为 `https://raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/…`；无跨模块引用（不指向其它模块文件） | 脚本缺失时对应 Script 条目失效，不影响其余段（段间无依赖） |
| 全部模块 → Shadowrocket 根证书（MITM） | 模块 → 客户端 | MITM 875 host 须证书信任 | 证书未信任时 MITM 相关净化不生效，[Rule] 层拦截仍生效（见 device-plan R-02） |
| AppCleanup → Base（可选覆盖） | AppCleanup → Base | 仅 4 条跨模块 KEYWORD 保留行（§2.1）：父行在 Base，子行在 AppCleanup；同动作 REJECT，顺序不影响结果 | Base 未装时这 4 条子行仍在 AppCleanup 内独立生效（覆盖有效），无行为损失 |
| 合集 → 拆分三模块 | — | **无依赖**：合集是三模块的并集（逐段多重集等价、MITM 集合等价），不是对三模块的引用；两者是平行形态，不可同时启用（同时启用会双倍求值） | — |

### 6.2 启用顺序

- 拆分形态推荐启用顺序：**Base → AppCleanup → YouTube**（README 与各模块 desc 已注明）。顺序依据：合集内 adlite 行在前、ultra 行在后；Base 主要承载 adlite 侧，AppCleanup 主要承载 ultra 侧，顺序一致。
- 静态核查：跨模块顺序依赖为 **0**——三个模块以任何顺序启用，静态规则集合的求值结果相同。模块列表顺序仍建议遵守（与合集内历史顺序一致，且 MITM 集合合并的可读性更好），但顺序颠倒不改变静态等价性。客户端实际求值顺序是否确如静态假设，**未验证**（真机项 D-01~D-06 的执行顺序观测）。
- **当前 live 形态是合集**（Van 2026-12-10 13:40 定：目前只更新合集，不上拆分三模块）。合集是单文件，只有启用/停用两种状态，不存在 8 种组合；拆分三模块是备选形态。

## 7. 循环依赖（§17.3 第七项）

- **循环依赖：0**。模块间无互相引用：script-path 全部指向仓库 `scripts/`，不指向其它模块；MITM 两两不交；Script 名在拆分模块间唯一（合集为并集故每个名出现 2 次，是合集与拆分并存的正常现象，不是重名）；顺序依赖全部在模块内部。
- 构建层面：build.py 一次构建产出 4 个文件，等价性断言（逐段多重集并集 == 合集、MITM 集合并集 == 合集、三模块 MITM 两两不交、Script 名不交）全部通过；check.py 第 9 项独立复核通过。

## 8. 跨模块状态共享（§17.3 第八项）

- **跨模块状态共享：0**。无共享变量、无共享持久化、无跨模块 arguments：Base 无 arguments；AppCleanup 无 arguments（携程 3 个开关随死代码行删除而不再声明）；YouTube 5 个 arguments（屏蔽上传按钮/屏蔽选段按钮/屏蔽Shorts按钮/字幕翻译语言/启用调试模式）仅作用于 YouTube 3 条脚本；合集 8 个 arguments（5 个 YouTube + 3 个携程无引用开关）仅作用于合集自身。
- **例外说明（有意保留，非状态共享）**：4 条跨模块 KEYWORD 保留行（§2.1）是“父行在 Base、子行在 AppCleanup”的覆盖关系，不是运行时状态共享——两行都是静态规则，加载时各自求值，无互相读写。
- 脚本层面：9 个脚本文件各自独立，无共享存储键的交叉读写记录（weibo_main.js 的 `$persistentStore` 只读本脚本的配置键；未做跨脚本键名审计，见 §10.5 的第十阶段脚本审计范围）。

## 9. 故障隔离情况（§17.3 第九项）

### 9.1 降级矩阵（拆分形态，8 种组合，备选形态分析）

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

- B only：App 专项与油管增强全部缺失；54 条 302 生效；5 条代驾网关 Map Local 生效。
- A only：通用层缺失、54 条盗版站 302 缺失；**唯一已确认的跨模块行为变化**：2 个 MITM host（§2.3）由 REJECT 变 MITM 解密，新增 TLS 解密面 2 个；URL Rewrite token 0 复活。
- Y only：仅油管生效；油管 3 条 URL Rewrite 未被任何 [Rule] 掩盖，独立启用时行为与全量组合一致。
- B+A：等于合集减 YouTube，无额外行为变化。
- B+Y：无 AppCleanup 即无那 2 个 MITM host 的新解密面问题（host 本身不在 MITM 集合里）。
- A+Y：与 A only 相同的 2 个 MITM host 行为变化；油管部分无行为变化。
- B+A+Y：与合集逐段多重集等价（静态等价）；**不是客户端加载行为的保证**，三点保留须真机验证后才能宣称“与合集行为一致”：(1) 三模块的加载/求值顺序；(2) Map Local×URL Rewrite 同端点配对的胜者；(3) 小红书 Script×Body 的链式执行语义。

### 9.2 合集形态的降级（当前 live 形态）

| 状态 | 生效 | 降级 / 影响 |
|---|---|---|
| 合集启用（当前） | 全部：通用层 + App 专项 + 油管增强 + 56 条 302 + MITM 875 | 无降级（以静态等价为准；真机行为待验收） |
| 合集停用 | 全部净化失效，退回对照组 A（仅场景主配置） | 广告恢复；但主配置的网络行为（分流、节点、Tailscale、EasyTier、DNS、IPv6、局域网、NAS 访问）不受影响——合集不含任何 [General] / DNS / 策略组 / FINAL / Host 映射 |
| 合集文件损坏（截断/语法错误） | 未知 | Shadowrocket 对损坏模块的处理（整列表加载失败 vs 仅跳过该模块 vs 报错但网络直通）**静态无法断言**，列为已知未知项；真机验收中不主动在主力机上做损坏测试；若偶发损坏，优先按 §9.4 回滚 |
| 合集内某段失效（如某脚本抛错） | 其余段继续工作（段间无依赖） | 单脚本异常的影响面限于该脚本的 pattern 命中范围；任务书 §9.1 要求 fail-open。各脚本是否逐一实现 fail-open，见 §4.7（Mock 76/95）；未逐脚本审计真机行为，属第十阶段脚本审计范围；矩阵中不假定全部脚本都已 fail-open |

### 9.3 任一模块停用 / 缺失

- 停用任一模块等价于 §9.1 矩阵中去掉该模块的组合行；其余模块的规则集合不受影响（无跨模块引用、MITM 两两不交、Script 名唯一、顺序依赖全在模块内）。停用任一模块**不影响**主配置的网络行为。唯一已确认的跨模块行为变化是 §9.1 的 2 个 MITM host 解密面变化（A-only / A+Y）。
- 缺失任一模块等价于矩阵的对应组合行；缺失 Base 时 AppCleanup 与 YouTube 仍可独立加载；缺失 AppCleanup 时 Base 与 YouTube 不受影响；缺失 YouTube 时其余两者不受影响。

### 9.4 回滚（三条路径，按 Van 2026-12-10 13:40 决定改写）

1. **路径一：合集版本回退**（合集新版 → 上一版合集）：停用当前合集 → 从仓库 `dev/v2-rebuild` 分支历史取上一版合集（commit `1c3b5ee8`，4,052 行 / 275,073 字节，去重前、拆分前，Van 此前试用的版本）装回 → 确认 MITM 证书仍信任 → 按 device-plan R-01~R-18 做最小回归抽查（重点 R-03 开屏、R-06 油管、R-09 登录、R-11 视频播放、R-12 NAS 访问）。注意：`1c3b5ee8` 是临时回退件，不是长期形态——它含恒电行（第三方 raw 脚本引用，违反 §10.1）与 64 + 88 + 7 行未去重冗余；回退后须记录问题现象，待修复后重新升级到去重后合集。
2. **路径二：形态回退**（拆分三模块 → 合集）：停用三个拆分模块 → 启用合集新版（同一仓库 `dev/v2-rebuild` 分支的 `Van-ADBlock.sgmodule`，3,887 行）→ 按 R-01~R-18 做最小回归抽查。
3. **路径三：全停**（任意形态 → 仅主配置）：停用全部模块 → 网络退回对照组 A；分流、Tailscale、EasyTier、NAS 访问均不受影响；定位清楚后再按路径一或路径二恢复。
- **已撤销**：“合集何时下线”不再是待定项（Van 还在用合集）。合集保留为 live 形态，拆分三模块保留为备选形态；何时启用拆分形态，等 Van 后续决定，不设时间表、不催。

## 10. 删除与合并规则的原因（§17.3 第十项）

### 10.1 已执行的删除与合并（第八阶段，全部零行为变化）

| 删除/合并 | 数量 | 原因 |
|---|---|---|
| [Rule] 父级覆盖删除 | 64 行 | 同动作、同模块、父级覆盖完整；被删行的匹配集合仍被覆盖行完整包含（§2.1） |
| [URL Rewrite] 归一化去重 | 88 行 | 归一化等价、首行先命中（first-match 不变）；不同动作组中尾行本就永不触发（§2.2） |
| 恒电行删除 | 1 行 | **合规删除，与去重无关**：重定向到第三方仓库 raw 脚本（`https://raw.githubusercontent.com/fmz200/wool_scripts/main/Scripts/hengdian.json`），违反任务书 §10.1（不得引用未托管进自己仓库的第三方动态脚本） |
| [Body Rewrite] 死代码删除 | 7 行 | URL Rewrite 请求阶段已拦截，jq 永收不到响应（§1.1） |
| MITM 净减 | 279 个 host | `host_used` 改为 token 匹配（修注册域 fallback 误判）+ http-only 行不计用量；通配符清扫实删 1 个（`*.uve.weibo.com` 被 `*.weibo.com` 覆盖） |
| 携程 3 个 arguments 移除（AppCleanup 头） | 3 个开关 | 唯一使用它们的携程 Body 行已删（死代码）；合集头保留 8 个 arguments，其中 3 个成无引用开关——无害，仅 UI 显示；check.py 报 1 条 warning，已记录 |
| 构建期清理 4 组（第六阶段） | 净 −5 行 | 京东/拼多多/滴滴/闲鱼的近重复行统一归一到 `reject-200`；正确性依赖 first-match 前提，须真机验证 D-18~D-20 |

### 10.2 未执行的删除（留待 Van 定或真机验证）

- 54 条盗版站 302（实为 53 条 + `translate.google.cn → translate.google.com` 1 条，见 §11）：与去广告无关的既有行为；删是行为变化，须 Van 定。
- Bilibili 8 行（`manga.bilibili.com` 的 [Rule] 2 + [URL Rewrite] 6，adultramax 残留）：留 AppCleanup、删、或立项做 Bilibili P0（phase 6 提案），待 Van 定。
- MITM 通配符其余 76 个 + mid-`*` 46 个（第八阶段口径）：`*.x` 是否含裸 `x`、mid-`*` 语义均未实测，须真机验证 D-13~D-17。
- Body 5 组重复 pattern（14 行）与 Script×Body 小红书 9+17：须真机确认多条 http-response-jq 是否链式执行、Script 与 Body 的执行顺序（D-07~D-12），才能定删哪边。
- Map Local×URL Rewrite 29 对（严格口径）：胜者取决于客户端执行顺序，须真机验证 D-01~D-06。
- [Rule] 4 条跨模块 KEYWORD 保留行：删了破 AppCleanup 独立可用（§2.1）。
- 78 个被掩盖 MITM host：有意保留的双保险（§2.3），不建议删；删对应 [Rule] 时须联动检查。

### 10.3 低严重度问题（第九阶段性能测量发现，未修）

1. 合集 L3670 `^http?:\/\/tianqi\.2345\.com\/api\/content\/getContentFeeds\.php - reject-dict`：scheme 写成 `http?`（正则语义只匹配 `http://`，不匹配 `https://`），且无 `https?` 版孪生行。若该 App 走 HTTPS，此规则永不触发，属疑似笔误。建议：与上游（adlite）核对后改为 `https?`，或确认该端点确为明文。
2. 合集 L3669 `^http?:\/\/wallpaper\.soutushenqi\.com\/v\d\/home\/dialog - reject-200`：同动作 `https?` 孪生行在 L2518，匹配集被完全包含，是去重漏网的死行。建议：删 L3669（零行为变化；归一化去重时 `http?` 与 `https?` 未被视作等价，build.py `_urlrw_norm` 可补这一归一）。
3. 合集 L3671 `^http?:\/\/.*\.pglstatp-toutiao\.com - reject-200`：虽有 `DOMAIN-SUFFIX,pglstatp-toutiao.com,REJECT` 兜底（连接层已拒），但行本身对 HTTPS 无效；与 L3669 同批，建议一并核对（若上游本意是 `https?`，应改；若本意仅 http，则留）。
4. 7 条脚本无体积上限（§4.1）：抖音（`max-size=0`）、油管 3 条（`max-size=-1`）、微博 4 条（无字段）；且 9 个脚本文件内均无响应体大小守卫。建议：给抖音/微博补 `max-size=2097152,timeout=5`（与其他 16 条一致）；油管是否补上限须 Van 定（player 响应可能超 2 MiB，贸然加会截断正常处理）。

## 11. 尚未解决的冲突（§17.3 第十一项）

### 11.1 须真机验证的冲突（全部未做，见 device-plan）

| # | 冲突 | 真机项 | 判定标准 |
|---|---|---|---|
| 1 | Map Local×URL Rewrite 执行顺序（29 对，严格口径；宽松 21 键 / 30 对；host 级组合数 1,092） | D-01~D-06 | 两边都返回 stub（`{}` / 空 200 / dict），胜者取决于请求阶段执行顺序；日志无标志时记“无法判定”，不得猜 |
| 2 | Body 5 组重复 pattern（14 行）与 Script×Body 小红书 9+17：多条 http-response-jq 是否链式执行、Script 与 Body 的执行顺序 | D-07~D-12 | 若只取首条，9 行是死代码；若链式，是有意的多遍清洗；jq 多为裸 `if` 无 `try`，第二遍可能整体失败 |
| 3 | `*.x` 是否含裸 `x`、mid-`*` 的 MITM 语义（决定其余通配符冗余能否删、3 个裸域是否保留） | D-13~D-17 | 日志无“是否解密”标志时记“无法判定”；不得为本组测试修改模块或临时加规则；抓包另立授权 |
| 4 | 构建期清理 4 组的 first-match 前提 | D-18~D-20 | 京东/拼多多/滴滴/闲鱼各冷启动 2–3 次，开屏广告不出现且启动正常则前提成立 |
| 5 | `max-size=0`（抖音）与“无 `max-size` 字段”（微博）在 Shadowrocket 客户端的实际语义（是否等于不限） | phase9-performance §10 第 5 项 | 须真机或文档确认，本报告只报实测值，不代断语义 |
| 6 | 油管 player 响应实际体积与 `youtube.response.js` 在无上限下的执行耗时；`max-size` 补不补、补多少 | phase9-performance §10 第 6 项 | 须真机测 |
| 7 | `weibo_launch.js` 异常时是否 fail-open（返回原始响应） | phase9-performance §10 第 7 项 | Mock 已判 FAIL（5/8）；真机行为待确认 |
| 8 | L3670（天气 2345 行）`http?` 是否确为笔误 | phase9-performance §10 第 8 项 | 看该 App 是否对该端点发 HTTPS 请求 |
| 9 | 拆分三模块的加载顺序语义（Base → AppCleanup → YouTube）与合集内顺序是否等价 | phase9-performance §10 第 10 项 | 须真机上以拆分形态跑同一组广告请求对照；拆分验收已冻结（Van 13:40 决定），等后续决定 |

### 11.2 须 Van 定的冲突（只作提案，未实施）

- fail-open 修复 P0–P3（§11.3）；max-size（§10.3 第 4 项）；L3669/L3670/L3671（§10.3）；check.py 补项（段内顺序与正则语法，纯静态可做）；掩盖数口径（推荐 worker 1 定义，以 78 为准）；54 条盗版站 302 是否保留；Bilibili 8 行（留、删、或立项做 Bilibili P0）；175→164 个 https token 无 MITM 覆盖（补 MITM 是新增解密面）；拆分粒度后续（Van 13:40 定目前只更新合集，拆分上机等后续决定）；第四至七阶段全部待定项（见 `Audit/phase10-pr-description.md` §6 完整清单）。

### 11.3 fail-open 修复提案 P0–P3（第九阶段，只作提案，未实施）

- **P0**：weibo_main.js 入口加 try/catch（失败时原样返回）＋顶层两处 `JSON.parse` 改为“损坏回退默认配置”；weibo_launch.js 的 `modifyMain` 加 try/catch；youtube.request.js 的 `Et()` 加 try/catch 兜底。
- **P1**：重写 pinduoduo.js 的 div 扫描为线性算法，或超大体直接放行。
- **P2**：xiaohongshu.js homefeed 分支加 `Array.isArray(obj.data)` 守卫；youtube.response.js 未匹配路由时静默退出、不发通知（触及冻结逻辑，须另批）。
- **P3**：评估删除 weibo_main.js Env 类中从未调用的 `runScript` / `getScript` / `fetch`（远程执行面清理）；`eval` 改查表。

### 11.4 等价性覆盖缺口（build.py / check.py 不验证）

段内顺序、跨模块首-match 顺序、正则语法、[Rule] 动作拼写、max-size 合理性、脚本 JS 语法、Body jq 语法、性能阈值、mitm-dropped.txt 一致性、arguments 取值合法性、Map Local×URL Rewrite 执行顺序。其中「段内顺序」与「正则语法」建议后续补进 check.py（纯静态可做）。

### 11.5 数字出入总表（第八阶段 vs 第九阶段实测）

| 项 | 第八阶段说法 | 第九阶段实测 | 结论 |
|---|---|---|---|
| 302 总数 57 条 | 报告 §6 / dedup §5：57 条 | 去重后 **56 条**（Base 54 + App 2） | 57 是去重前数（含已删恒电行）；Base 54 = translate.google.cn 1 + 其余 53（dedup“54 条盗版站”把 translate.google.cn 也算了进去，口径差 1） |
| [Rule] REJECT 掩盖 45 条 URL Rewrite host | dedup §5：45 | 三种口径：token 101 / 行 128 / 精确完整域名 72；worker 3 复核脚本另得 21（host 去重口径） | **未复现**；审计底稿已失，无法还原口径 |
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
| 47 组不同动作 | 报告 §4：47 组 | 可确认 47 组；另 1 组因 build.log 截断无法辨认动作 | 基本一致，1 组方法缺口（淘宝 `guide-acs.m.taobao.com` 的 `volvo.secondfloor.getconfig\|wireless.home.newface.awesome.get`，被删行在 build.log 里被截断为 `… - re`） |

## 附录：方法与产物

- 整合来源：`Audit/phase8-dedup.md`、`Audit/phase8-decoupling.md`、`Audit/phase9-degradation.md`、`Audit/phase9-performance.md`、`Audit/phase9-failopen.md`、`Audit/Reports/phase8-report-2026-12-10.md`、`Audit/Reports/phase9-report-2026-12-10.md`。
- 复核脚本（只读，可重跑）：`Audit/phase9-verify.py`、`Audit/phase9-verify-mask.py`（掩盖关系、MITM 通配符、https token 缺口；`_hosts_from_line` / `_mitm_covers` 逐字复用 build.py 语义）。
- 本阶段核查复核（第十阶段核查员独立实测）：合集逐段计数 [Rule] 2,227 / [URL Rewrite] 1,441 / [Header] 1 / [Body] 50 / [Script] 24 / [Map Local] 111；MITM host 875；302 行 56；`max-size=2097152` 恰 16 次、`max-size=-1` 3 次、`max-size=0` 1 次；build.py 运行 exit 0、check.py `ALL CHECKS PASSED (1 warning(s))`；4 模块 SHA256 与第九阶段基线一致。
- 本报告不改动第八/九阶段报告原文；出入只记录在本报告 §11.5 与 `Audit/phase10-deliverables-check.md`。
