# 第九阶段 · 性能测量报告（静态测量）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第九阶段（性能与容错测试）之「性能测量」部分
- 测量对象（按 Van 2026-12-10 13:40 补充决定）：**合集 `Van-ADBlock.sgmodule` 为主**；拆分三模块（Base / AppCleanup / YouTube）仅作对照。Van 手机上现为去重后合集新版（3,887 行），此前试用的 1c3b5ee8 已被替代；拆分三模块不上机。
- 基线（实测 SHA256）：合集 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`；Base `4a2c20b181805425b542c6d949ca9dbff994fcd07462a3defd00d012ef2c8308`；AppCleanup `8fb4d5ef8ab81e87d47c0b3b75d5abd3d31234891764b5fb47185e305c14e451`；YouTube `3bd92c3b7567aed91ddf92e3ce3997d99eee925477673e28bc262b04f7ad858b`（与第八阶段报告一致）。
- 权威依据：项目执行任务书 §7（低耦合与冲突控制）、§8（性能、电池及发热优化）、§15（自动化测试与验收）；第八阶段报告 `Audit/Reports/phase8-report-2026-12-10.md`。
- 方法声明（重要）：**本报告全部为静态测量**——文件计数、模式分析、V8（Node 24，Linux）相对计时。**没有任何真机数据**：不含任何 iPhone / iPad / Mac 的 CPU、内存、耗电、发热、延迟数字；凡写「估算」处均已标注方法；V8 计时仅用于判断正则是否超线性增长，绝不是 iOS 耗时（Shadowrocket 在 iOS 上用的不是 V8）。
- 只读：本阶段未修改任何生产模块、build.py、check.py，未向 GitHub 推送。

## 0. 结论先行

**总体判断：合集的静态性能面是健康的。** 去重后规模比第七阶段合集缩小约 4–6%；未发现灾难性回溯的正则（全部被测模式呈线性或平坦缩放）；MITM 死 host 为 0；构建 3 次字节一致、check.py 9 项全过。拆分三模块相对合集只有 +0.72% 行 / +0.24% 字节的头开销，静态代价上无差别。

**核心数字（合集，实测）**

| 段 | 数量 | 第七阶段合集 | 变化 |
|---|---|---|---|
| 总行数 / 字节 | 3,887 行 / 258,395 B | 4,047 行 / 274,691 B | −160 行（−3.95%）/ −16,296 B（−5.93%） |
| [Rule] | 2,227 | 2,291 | −64（−2.79%） |
| [URL Rewrite] | 1,441 | 1,530 | −89（−5.82%，含恒电 1 行合规删除） |
| [Header Rewrite] | 1 | 1 | 0 |
| [Body Rewrite] | 50 | 57 | −7 |
| [Script] | 24（22 响应 + 2 请求） | 24 | 0 |
| [Map Local] | 111 | 111 | 0 |
| MITM host | 875（含 1 个排除项 `-i.vip.iqiyi.com`；正 host 874） | 1,154 | −279（−24.2%） |
| DOMAIN-KEYWORD | 118 条独立规则（另 2 处嵌在 AND 规则内） | 121 | −3 |
| V8 全量扫描 | 1,441 条 pattern 扫一个 URL 中位 0.27–0.41 ms（相对数，见 §6） | — | 未测（估算约高 6%，见 §6） |

**发现的问题（按严重程度，详见 §9）**

1. （低）`^http?:\/\/tianqi\.2345\.com\/api\/content\/getContentFeeds\.php - reject-dict`（合集 L3670）：scheme 写成 `http?`（正则语义只匹配 `http://`，不匹配 `https://`），且无 `https?` 版孪生行。若该 App 走 HTTPS，此规则永不触发，属疑似笔误。
2. （低）`^http?:\/\/wallpaper\.soutushenqi\.com\/v\d\/home\/dialog - reject-200`（合集 L3669）：同动作 `https?` 孪生行在 L2518，匹配集被完全包含，是去重漏网的死行。
3. （低）7 条 [Script] 无模块级体积上限（抖音 `max-size=0`、油管 3 条 `max-size=-1`、微博 4 条无 `max-size` 字段）；9 个脚本文件内均无响应体大小守卫。其中油管 `youtube.response.js`（132,973 字节，处理 player/browse/next 等响应）与抖音、微博时间线响应都可能很大。
4. （信息）78 个 MITM host 被同模块 [Rule] REJECT 掩盖（运行期 MITM 实际不起作用，双保险设计，有意保留，见 §3）。
5. （信息）等价性断言与 check.py 不覆盖：段内顺序、跨模块首-match 顺序、正则语法、[Rule] 动作拼写、max-size 合理性、脚本 JS 语法（见 §7）。

## 1. 规则规模表

### 1.1 合集逐段实测（主要对象）

| 段 | 合集 | 按动作 / 类型分 |
|---|---|---|
| [Rule] | 2,227 | 类型：DOMAIN-SUFFIX 1,674、DOMAIN 347、DOMAIN-KEYWORD 118、IP-CIDR 55、URL-REGEX 21、AND 12；动作：REJECT 2,152、no-resolve 55（即 IP-CIDR 行）、REJECT-DICT 6、REJECT-DROP 6、REJECT-IMG 3、DIRECT 3、PROXY 2 |
| [URL Rewrite] | 1,441 | reject-200 599、reject 409、reject-dict 297、reject-img 80、302（带目标）56 |
| [Header Rewrite] | 1 | 1 条：`gw.xiaocantech.com/rpc` 的 `methodname` 头改写（把 5 个广告方法名替换为 `null`） |
| [Body Rewrite] | 50 | 全在 AppCleanup 内；小红书系为主 |
| [Script] | 24 | http-response 22、http-request 2；脚本文件 9 个（见 §5） |
| [Map Local] | 111 | 5 条在 Base（均为 `daijia.kuaidadi.com` 滴滴代驾网关，返回 `{}`），106 条在 AppCleanup |
| MITM | 875 | 874 正 host + 1 排除项 `-i.vip.iqiyi.com` |
| 文件 | 3,887 行 / 258,395 B | SHA256 见文件头 |

注：[Rule] 的 `no-resolve` 55 条与 IP-CIDR 55 条一一对应（`IP-CIDR,x.x.x.x/y,no-resolve` 写法）。

### 1.2 拆分三模块对照（次要比较）

| 段 | Base（3,047 行 / 179,092 B） | AppCleanup（821 行 / 76,938 B） | YouTube（47 行 / 2,973 B） |
|---|---|---|---|
| [Rule] | 1,817（SUFFIX 1,409、DOMAIN 222、KEYWORD 101、IP-CIDR 55、URL-REGEX 21、AND 9；REJECT 1,744、no-resolve 55、REJECT-DICT 6、REJECT-DROP 6、REJECT-IMG 3、DIRECT 1、PROXY 2） | 386（SUFFIX 248、DOMAIN 118、KEYWORD 17、AND 3；REJECT 384、DIRECT 2） | 24（SUFFIX 17、DOMAIN 7；全 REJECT） |
| [URL Rewrite] | 1,208（reject-200 514、reject 341、reject-dict 233、reject-img 66、302 54） | 230（reject-200 85、reject 68、reject-dict 64、reject-img 11、302 2） | 3（全 reject-img，`*.googleapis.com` 的 adsmeasurement / log_event / ad_break） |
| [Header Rewrite] | 1 | — | — |
| [Body Rewrite] | — | 50 | — |
| [Script] | — | 21 | 3 |
| [Map Local] | 5 | 106 | — |
| MITM | 749（含 1 排除项；正 host 748） | 124 | 2 |
| 302 明细 | 54 条（见 §1.3） | 2 条（`(www.)?taobao.com/ → https://taobao.com/`、`(www.)?jd.com/ → https://www.jd.com/`，本站规范跳转） | — |

拆分合计 3,915 行 / 259,003 B，比合集多 28 行（+0.72%）/ 608 B（+0.24%），即 3 份模块头的重复开销。

### 1.3 与第八阶段报告 §4 的逐项核对

全部一致，无出入：合集 3,887 行 / 258,395 B（2,227 / 1,441 / 1 / 50 / 24 / 111 / 875）；Base 3,047 行 / 179,092 B（1,817 / 1,208 / 1 / — / — / 5 / 749）；AppCleanup 821 行 / 76,938 B（386 / 230 / — / 50 / 21 / 106 / 124）；YouTube 47 行 / 2,973 B（24 / 3 / — / — / 3 / — / 2）。行数、字节数、SHA256 均与报告所载一致。

### 1.4 302 条数说明

合集 302 共 56 条（Base 54 + AppCleanup 2）。第八阶段报告 §6 与 dedup §5 写「57 条 302」是**去重前**的数（含已删的恒电行）；去重后为 56 条。Base 的 54 条中 1 条为 `translate.google.cn → translate.google.com`，其余 53 条为某域名 → 另一官网域名的重定向（dedup §5「54 条盗版站」的说法把 translate.google.cn 也算了进去，差 1 条是口径差）。

## 2. 首条匹配顺序复测

方法：去重已删的行不在现文件里，故用 build.log 的 Phase 8 去重记录（64 条 [Rule] 删除 + 88 条 [URL Rewrite] 删除，含被删行全文与归属模块）重建去重前状态，再独立重算；另对现文件做残留检查。

### 2.1 [URL Rewrite] 同 pattern 组：47 组不同动作

- 去重前归一化（去 `^`/`(?i)`、`https?://`→`https://`、`\/`→`/`，与 build.py `_urlrw_norm` 同口径）多行组共 **85 组**：同动作 37 组、不同动作 **48 组**（其中 1 组的被删行动作因 build.log 截断在 130 字符而无法辨认，见下）。
- **跨模块组：0 组**。全部 85 组的成员都在同一模块内（build.py 的去重分组本身就按 `(归一化 key, 模块)` 分组，跨模块组计为 0，与 build.log 的 `cross-module groups kept whole: 0` 一致）。
- 不同动作组的动作序列（按文件顺序，去重前）：
  - `(reject-200, reject)`：29 组——即任务书所说的「reject-200 在前、reject 在后」只占 29/47；
  - `(reject, reject-200)`：10 组——顺序相反，首行是 `reject`；
  - `(reject-200, reject-dict)`：3 组；`(reject, reject-dict)`：1 组；`(reject-200, reject-img)`：1 组；
  - 三重组 3 组：`(reject, reject-200, reject)` 1 组、`(reject-dict, reject-200, reject-dict)` 2 组。
  - 另 1 组（淘宝 `guide-acs.m.taobao.com` 的 `volvo.secondfloor.getconfig|wireless.home.newface.awesome.get`）：被删行在 build.log 里被截断为 `… - re`，动作无法辨认；保留行是 `reject-dict`。按 dedup §2 的 47 组口径，该组应为同动作组（reject-dict 对 reject-dict），故可确认的不同动作组为 **47 组**，与第八阶段报告一致；截断导致 1 组无法独立闭环，记为方法缺口（非功能问题）。
- 现文件复核：归一化多行组 **0 组**（去重已清干净）；保留的每组首行即原首-match 行。

### 2.2 [Rule] 子→父顺序依赖：27 条

- 64 条被删 [Rule] 按（子类型，父类型，模块）分：DOMAIN 子 34 条（Base 30、App 4）、DOMAIN-SUFFIX 子 **27 条**（Base 22、App 5）、DOMAIN-KEYWORD 子 3 条（Base）。合计 64 = 27 + 34 + 3，与 dedup §1 一致。
- 独立重验：64/64 均在**同一模块内**找到同动作的覆盖父行；0 条的覆盖父行在另一模块（即删任何一条都不会破另一模块的覆盖）。
- 4 条跨模块保留的 KEYWORD 行（dedup §1）仍在 AppCleanup 内：`-be-pack-sign.pglstatp-toutiao.com`、`api-access.pangolin-sdk-toutiao.com`、`log-api.pangolin-sdk-toutiao-b.com`、`log-api.pangolin-sdk-toutiao.com`；其父行（裸关键字 `pglstatp-toutiao` / `pangolin-sdk-toutiao`）在 Base。这是**有意保留**的跨模块覆盖关系（保 AppCleanup 单独可用），不是顺序依赖——同动作 REJECT，顺序不影响结果。
- 现文件复核：子行动作 ≠ 覆盖父行动作的顺序敏感对 **0 对**（即现文件里不存在「子行放行、父行拦截」这类靠顺序吃饭的组合）。

### 2.3 其余顺序依赖（复核第八阶段报告 §4 的断言）

- 61 对 Map Local×URL Rewrite 同端点配对：全部在同一模块内（Base 5 对为滴滴代驾，AppCleanup 56 对）；胜者取决于客户端执行顺序，**静态无法判定**，须真机验证（见 §10）。
- 小红书 Script×Body 重叠（9 脚本 × 8 组 Body，17 行）：全部在 AppCleanup 内；链式还是首条胜出，静态无法判定，须真机验证。

## 3. MITM 复测

方法：独立实现 token 匹配（与 build.py/check.py Phase 8 的 `_hosts_from_line` + `_mitm_covers` 同口径：只计 `https`/`https?` 行的 host token，`http-only` 行不产生用量；通配符按 `*.x` 覆盖 `x` 及其子域计）。逐模块实测。

| 模块 | MITM 总数 | 正 host | 排除项 | 死 host（无任何规则/脚本引用） |
|---|---|---|---|---|
| 合集 | 875 | 874 | 1（`-i.vip.iqiyi.com`） | **0** |
| Base | 749 | 748 | 1 | **0** |
| AppCleanup | 124 | 124 | 0 | **0** |
| YouTube | 2 | 2 | 0 | **0** |

- 死 host 为 0：独立复测与 check.py 第 7 项结论一致（check.py 逐模块断言「每个 host 都被 ≥1 行引用」，本次运行同样通过）。
- 口径说明：dedup §3 写「Base 748」是**正 host 数**，报告 §4 写「749」是**含排除项的条目数**，两者都对；本次实测 Base 749 = 748 正 host + 1 排除项。
- 另有 1 个解析教训：hostname 行首是 `hostname = %APPEND% <首 host>, …`（`%APPEND%` 后是空格不是逗号），按逗号切分会把 `%APPEND%` 与首 host 粘成一项误判为死 host；check.py 的正则（`%APPEND%\s*` 后取值）是对的，本次复测已按同样方式处理。

### 3.1 被 [Rule] REJECT 掩盖的 MITM host：78 个（非死 host，另案）

定义：MITM host 落在一条 [Rule] REJECT（DOMAIN / DOMAIN-SUFFIX）的覆盖范围内。连接层先被 Rule 拒掉，MITM 实际不起作用——是 dedup §5 定性的「双保险」，有意保留。

- 合集 78 个 = Base 57 + AppCleanup 21（YouTube 0）；三模块 MITM 互不相交，数能对上。
- 构成：精确 host 68 个 + 通配 host 10 个（`*` 形如 `*.1rtb.net` 整体落在 REJECT 后缀内）；按掩盖规则分：DOMAIN-SUFFIX 规则掩盖 59 个、DOMAIN 规则掩盖 19 个。
- 与 dedup §5「62 个」的出入：**无法复现**。试过精确 host（68）、按 SUFFIX 规则（59）、按 DOMAIN 规则（19）等多种口径，均得不到 62；审计底稿脚本已随 /tmp 丢失，无法对齐。78 是本次按上述明确定义重算的值，建议以后以 78 为准（定义见上）。
- 掩盖全部是**同模块内**的：AppCleanup 的 21 个被掩盖 host 全由 AppCleanup 自己的 Rule 掩盖，Base 的 57 个全由 Base 自己的 Rule 掩盖——拆分后单独启用时双保险关系不变。
- 另：MITM 列表里仍有 dedup §5 挂起的 46 个 mid-`*` 条目（如 `*.pangolin-sdk-toutiao.*`、`api*.futunn.com`、`feidee.*`、`e*.caixin.com`）与 12 个裸 IP + 2 个 IP 通配 + 1 个 IPv6 字面量，均原样保留；其语义（`*.x` 是否含裸 `x`、mid-`*` 如何匹配）须真机验证，见 §10。

## 4. 正则成本审计

### 4.1 [URL Rewrite] pattern 分类（合集 1,441 条）

| host 部分形态 | 合集 | Base | AppCleanup | YouTube |
|---|---|---|---|---|
| 字面 host（无正则元字符） | 1,166 | 1,008 | 158 | 0 |
| 其他正则 host（字符类/分组/可选端口等，如 `[\w-]+`、`:(\d+)?`、`(a|b)`） | 181 | 133 | 48 | 0 |
| 任意 host 正则（host 首位为 `.*` / `.+`） | 80 | 56 | 21 | 3 |
| 任意 host 正则（`.*` / `.+` 在 host 中段，如 `pinggai.*caixin\.com`） | 14 | 11 | 3 | 0 |
| 合计 | 1,441 | 1,208 | 230 | 3 |

- 80 条首位任意 host 与 dedup §6 的「79 条」差 1 条，**已闭环**：80 = `https?` 78 条 + `http?` 1 条（L3671 `.*\.pglstatp-toutiao\.com`）+ 纯 `http` 1 条（L2271 `.*babytree\.com`）；dedup 的 79 应为排除纯 http 明文行后的口径，属定义差。
- 首位任意 host 中最大的一族是 `.*\.xima.*\.com`（16 条，喜马拉雅系）；`.+` 有 33 条是贪婪 `.+`（非 `.+?`，如 `.+\.snssdk\.com`），其余为懒惰 `.+?`。
- 未锚定 pattern（不以 `^` 开头）：**25 条**，与 dedup §5 一致（23 条 `https://…` + 2 条 `http://…`，含 `http://dili.sqcosmos.com`、`http://ad.myfriday.cn` 两条明文未锚定行）。
- `http://` 明文行：**18 条**（16 条锚定 + 2 条未锚定），与 dedup §5 的「16 条」差 2 条即上述未锚定明文行；其中 4 条是 HTTP-DNS 拦截（`http://101.42.130.147/httpdns/resolve/` 等 IP 直连行，属有意为之）。
- 嵌套量词：启发式扫描命中 **136 条**，分解为 130 条 `(?:[^#?&]+&)*` 段重复 + 9 条有界重复（`(\.[a-zA-Z0-9_-]+){1,4}`、`{1,3}`、`(\d+\.){0,3}`，3 条同时含两种，共 136 条）。**没有** `(x+)+` / `(x*)*` 形的无界嵌套。
- 原子组 `(?>...)`：**12 条**（如 `(?>GetAD|ADLog)`、`(?>Recommend|MoreRecommend|…)`），是防回溯的写法；但注意它在 JavaScript 正则里**不合法**（见 §4.3）。

### 4.2 [Rule] DOMAIN-KEYWORD：118 条

- 最短 5 字符（`umeng`、`domob`、`openx` 等），无重复值；最长为完整域名形（如 `log-api.pangolin-sdk-toutiao-b.com`）。KEYWORD 是子串扫描，每连接最多 118 次子串匹配（另有 2 处嵌在 AND 规则内，grep 命中 120 次即由此来）。
- 无单字符/双字符关键字，无需担心误杀级扫描面。

### 4.3 脚本内正则

9 个脚本共约 90 个正则字面量（提取有噪音，含注释内斜杠，数字为约数）。经逐个筛查：**无嵌套量词**。值得一提的两处：
- `weibo_launch.js` 的 `/\{.*\}/`：对响应体做贪婪 `.*` 扫描（见 §4.4 实测，线性）。
- `pinduoduo.js` 的 `__NEXT_DATA__` 提取正则（带前瞻 + `[\s\S]*?` 懒惰匹配，见 §4.4 实测，线性）。

### 4.4 Node 实测（V8，相对数，非 iOS 耗时）

方法：Node v24.22.1（Linux），每组取中位值；对抗输入专为逼出最坏回溯而造（超长查询串、无匹配尾巴、超长 host）。**结论：全部线性或平坦，无灾难性回溯。**

| 被测模式 | 对抗输入 | 中位耗时（单次匹配） |
|---|---|---|
| P1 `(?:[^#?&]+&)*position=[^2]+`（整条 URL Rewrite 行） | 查询串 10 / 100 / 1,000 / 5,000 段（URL 长 0.1 / 0.8 / 9.8 / 57.8 KB） | 0.0006 / 0.0040 / 0.0469 / 0.2762 ms（约线性：输入 ×10 → 耗时 ×10） |
| P2 `.+?\.tc\.qq\.com` 任意 host | host 长 10 / 100 / 1,000 / 5,000 段 | 0.0003 / 0.0013 / 0.0051 / 0.0291 ms（线性） |
| P3 `.*\.xima.*\.com` | host+路径长 48 / 318 / 3,018 / 15,018 字符 | 0.0005 / 0.0013 / 0.0120 / 0.0621 ms（线性） |
| P4 `(\.[a-zA-Z0-9_-]+){1,4}` 有界重复 | host 2 / 6 / 12 / 30 段 + 不匹配尾巴 | 均为 0.0003 ms（平坦，有界故无增长） |
| P5 对照：字面 host | 36 字符 URL | 0.0001 ms |
| P6 微博 `/\{.*\}/`（响应体） | 体 1 KB / 10 KB / 100 KB / 1 MB（含闭合 `}`） | 0.0012 / 0.0107 / 0.1056 / 1.0870 ms（线性）；无闭合 `}` 时 1 MB 为 3.9783 ms（仍线性） |
| P7 拼多多 `__NEXT_DATA__`（响应体，无标记） | HTML 1.5 KB / 15 KB / 150 KB | 0.0017 / 0.0159 / 0.1584 ms（线性） |

补充：1,441 条 URL Rewrite pattern 全量编译后，扫一个普通 URL 的中位耗时 **0.27–0.41 ms**（V8，4 个样本 URL；1,429 条可编译，12 条原子组除外，见下）。这是全集串行扫描的相对数，客户端实际可能首-match 短路、引擎也不同，仅作量级参考。

**12 条原子组 pattern 在 JS 下无法编译**（`Invalid group`）：全部含 `(?>...)`，如 `service.4gtv.tv/4gtv/Data/(?>GetAD|ADLog)`。这是 JS 正则不支持原子组所致，**不是模块缺陷**——Shadowrocket 用 ICU/NSRegularExpression flavor，原子组合法；且原子组本身是防回溯的优选写法。但后果是：这 12 条无法用 Node 做计时/等价测试，Node 侧的测试覆盖有 12 条缺口（见 §7）。

## 5. 脚本触发面

合集 24 条 [Script]（22 条 http-response + 2 条 http-request），对应 9 个脚本文件。逐条如下（pattern 截断显示，全文见 `Audit/phase9-scripts.txt`）：

| # | 条目 | 类型 | 脚本文件 | requires-body | max-size | timeout |
|---|---|---|---|---|---|---|
| 1 | 抖音信息流去广告 | http-response | douyin-adblock.js（2,031 B） | 1 | **0** | — |
| 2 | youtube.response | http-response | youtube.response.js（132,973 B） | 1 | **−1** | — |
| 3 | youtube.request.init | http-request | youtube.request.js（43,442 B） | 1 | **−1** | — |
| 4 | youtube.request.log_event | http-request | youtube.request.js | 1 | **−1** | — |
| 5 | 移除淘宝开屏广告 | http-response | taobao.js（3,022 B） | true | 2,097,152（2 MiB） | 5 |
| 6 | 移除淘宝开屏广告 2 | http-response | taobao.js | true | 2,097,152 | 5 |
| 7 | jd-adblock | http-response | jd.js（7,118 B） | true | 2,097,152 | 5 |
| 8 | 移除扫码取件页面商品推荐及弹窗 | http-response | pinduoduo.js（3,373 B） | true | 2,097,152 | 5 |
| 9–20 | 小红书 12 条（水印/开屏/信息流/搜索/视频等） | http-response | xiaohongshu.js（16,579 B） | true | 2,097,152 | 5 |
| 21 | 微博去广告 | http-response | weibo_main.js（24,568 B） | 1 | **无字段** | — |
| 22 | 微博去广告1 | http-response | weibo_launch.js（989 B） | 1 | **无字段** | — |
| 23 | 微博去广告2 | http-response | weibo_main.js | 1 | **无字段** | — |
| 24 | 微博去广告3 | http-response | weibo_main.js | 1 | **无字段** | — |

（拆分对照：AppCleanup 含 21 条——抖音 1、淘宝 2、京东 1、拼多多 1、小红书 12、微博 4；YouTube 含 3 条——youtube.response + 2 条 request；Base 0 条。）

### 5.1 体积守卫：模块级与文件级均缺失于 7 条

- **模块级**：17 条有 `max-size=2097152` + `timeout=5`（淘宝/京东/拼多多/小红书）；**7 条无有效上限**：抖音 `max-size=0`、油管 3 条 `max-size=-1`、微博 4 条**无 `max-size` 字段**。按 Shadowrocket 惯例，−1 为不限；`max-size=0` 与「无字段」的语义未在任务书/客户端文档里核实——此处只报实测值，不代断语义（须真机或文档确认，见 §10）。
- **文件级**：9 个脚本逐一 grep，**没有任何一个含响应体大小守卫**（所有 `length > N` 命中均为解析后数组/对象字段的长度判断，如 `cards.length > 0`，不是 body 体积判断；无 `body.length` 比较、无 MAX 常量、无截断逻辑）。
- **会在大响应体上运行的脚本**（按触发面判断）：
  - `youtube.response.js`：player / browse / next / search 等响应，YouTube 的 player 响应常在数百 KB 量级，且 `binary-body-mode=1` + `max-size=-1`，无上限；
  - `douyin-adblock.js`：aweme feed 流响应（分页 JSON 可达数百 KB），`max-size=0`；
  - `weibo_main.js`：cardlist / timeline 等时间线响应（卡片多时可达 MB 级），无 `max-size`；
  - `xiaohongshu.js`：homefeed / videofeed 等信息流响应，但有 2 MiB 上限 + 5 s 超时兜底。
  - 其余（淘宝/京东/拼多多开屏类）触发的是小配置响应，2 MiB 上限足够。
- 另：`weibo_launch.js`（989 B）**全文无 try/catch**（其余 8 个均有），JSON.parse 失败时会抛错；按任务书 §9 fail-open 原则，脚本异常应返回原始响应——该文件是否满足，须真机或 Mock 测试确认（§10）。

## 6. 解析/加载代价估算（静态估算，方法明示）

**方法**：以文件行数/字节数与规则总数为代价代理变量，假设解析与加载代价与规模大致成正比（不假设具体系数）；以第七阶段合集（4,047 行 / 274,691 B）为对照；辅以 V8 全量扫描相对计时作量级锚点。**以下全是静态估算，不是设备实测**；不含任何 CPU / 内存 / 耗电 / 发热数字。

- **合集相对第七阶段**：行 −3.95%、字节 −5.93%、[Rule] −2.79%、[URL Rewrite] −5.82%、MITM −24.2%。变化方向：**代价下降**。MITM 降幅最大（−279 host），每 TLS 握手的 MITM 判定与证书开销随 host 数下降（方向性判断，无设备数）。
- **V8 锚点**：1,441 条 URL Rewrite 全量串行扫描一个 URL，中位 0.27–0.41 ms（Node 24/Linux，相对数）。按 pattern 数等比外推，第七阶段 1,530 条约 0.29–0.44 ms——即去重约省 6% 的扫描量（外推值，仅作方向参考，未实测第七阶段文件）。
- **拆分三模块相对合集**：合计 3,915 行 / 259,003 B，比合集多 28 行（+0.72%）/ 608 B（+0.24%），全是模块头重复。静态代价上**与合集无实质差别**；单个模块更小（Base 179 KB、AppCleanup 77 KB、YouTube 3 KB），利于按需加载与故障隔离，但三个模块的 MITM 证书与规则表仍须各建一份，总量不变。
- **每连接匹配面**：[Rule] 2,227 条（含 118 条 DOMAIN-KEYWORD 子串扫描、21 条 URL-REGEX、12 条 AND 复合）；[URL Rewrite] 1,441 条正则（首-match 短路，实际命中前即停）。规则引擎是客户端原生实现，无法用 V8 计时代替；此处不估算毫秒数。
- **不估算的部分**：解析后内存占用（文本 258 KB 只是下限，解析结构倍数未知）、MITM 握手延迟、脚本执行耗时、电池/发热影响——均须真机对照测试（任务书 §8.8 的 A/B/C/D 对照组，见 §10）。

## 7. 等价性覆盖复核

### 7.1 本次实测：build.py 3 次 + check.py 1 次

- build.py 运行 3 次，exit 均为 0；5 个输出文件（4 模块 + `mitm-dropped.txt`）SHA256 三次**完全一致**，与运行前一致（合集 `a84fa422…` 不变）。确定性通过。
- check.py 运行 1 次：`ALL CHECKS PASSED (1 warning(s))`，exit 0。唯一 warning：合集头 3 个携程 arguments（开屏广告 / 弹窗广告 / 瀑布广告）已无引用——预期内（第八阶段删了唯一使用它们的携程 Body 行）。

### 7.2 build.py 的等价性断言（文件尾部）验证了什么

| 断言 | 验证内容 |
|---|---|
| `_assert_multiset` × 6 段 | [Rule] / [URL Rewrite] / [Header Rewrite] / [Body Rewrite] / [Script] / [Map Local]：拆分三模块的**多重集并集 == 合集**（逐行计数相等，含重复行） |
| MITM 集合相等 | 拆分 MITM 并集 == 合集合集 MITM 集合 |
| MITM 两两不交 × 3 | Base / AppCleanup / YouTube 的 MITM 集合互不相交 |
| Script 名不交 | AppCleanup 与 YouTube 的脚本名不重叠 |
| 过程内断言（去重段） | Phase 6 清理每删/换 1 行须精确匹配 1 次；Body 7 行死代码每条正则恰好匹配 1 行；恒电行恰好匹配 1 行 |

### 7.3 check.py 的 9 项检查验证了什么

1. 头字段：每模块 `#!name/author/homepage/category` 齐全；合集与 YouTube 有 `#!arguments=`。
2. 段顺序/名称：每模块段列表与声明一致、无重复段、符合规范顺序。
3. script-path：48 条（4 文件合计）全部指向自有仓库 raw 地址，且 staging 有对应非空文件。
4. 脚本与源字节一致：9 个 staging 脚本与 `sources/` 对应源逐字节相同。
5. arguments：每模块内 `{{{…}}}` 占位符均有定义；已定义未使用报 warning（仅合集携程 3 个）。
6. 脚本名唯一：每模块内无重名；拆分模块间无重名（合集为并集，豁免跨模块比对）。
7. MITM：含 `%APPEND%`；银行/支付/微信安全域名拒绝清单扫描通过；**逐模块** token 用量复核——每个 host 都被本模块 ≥1 行引用（本次独立复测亦为 0 死 host）。
8. 无上游残留：无 dmulle12 / Maasea / master-zen 等上游 raw 引用，无 `{{{脚本执行引擎}}}`，无 kelee.one。
9. 等价性：与 build.py 断言同口径（逐段多重集 + MITM 集合 + MITM 不交）。

### 7.4 它们**没有**验证什么（覆盖缺口）

| 缺口 | 说明 |
|---|---|
| **段内顺序** | 多重集比较与顺序无关。build.py/check.py 都不验证行顺序；顺序保持只在第八阶段靠「与 phase7 合集 diff」一次性验过，后续构建若悄悄重排行， pipeline 不会报警 |
| **跨模块首-match 顺序** | 等价性只比「集合」，不比「Base → AppCleanup → YouTube 加载时谁先命中」。合集内 adlite 在前、ultra 在后的顺序，拆分后依赖模块加载顺序（客户端侧设置），pipeline 不验证 |
| **正则语法** | 无任何一处编译 [URL Rewrite] / [Script] / [Body] 的 pattern。写坏的正则是到设备加载时才暴露；12 条原子组 pattern 在 Node 下无法编译即是一例（ICU 下合法，但 pipeline 从未验证过） |
| **[Rule] 动作拼写** | 无动作白名单校验；`REJEC` 这类拼写错误会直接通过 |
| **max-size / timeout 合理性** | 不校验有无 `max-size`、取值是否合理；7 条无上限的脚本（§5）未被 flag |
| **脚本 JS 语法** | 不跑 `node --check` 或等价语法校验；9 个脚本的语法正确性 pipeline 不覆盖 |
| **Body jq 语法** | 50 条 Body Rewrite 的 jq 载荷不做语法校验 |
| **性能阈值** | 无任何规模/数量上限断言（如 MITM host 数、KEYWORD 条数、pattern 总数）；规模回弹不会报警 |
| **mitm-dropped.txt 一致性** | build.py 写该文件，但 check.py 不验证它与本次构建的丢弃集一致 |
| **arguments 取值合法性** | 只验「占位符有定义」，不验 `captionLang` 等参数的取值是否合法、脚本是否真读它们 |
| **Map Local × URL Rewrite 执行顺序** | 61 对同端点配对的胜者（§2.3）不在任何检查内 |

## 8. 与第八阶段报告的出入总表

| 项 | 第八阶段报告 / dedup 的说法 | 本次实测 | 结论 |
|---|---|---|---|
| Base MITM 749 vs 748 | 报告 §4：749；dedup §3：748 | 749 条目 = 748 正 host + 1 排除项 | 口径差，两者都对 |
| DOMAIN-KEYWORD 121 条 | dedup §6：「121 条仍是主要成本」 | 独立规则 118 条（+2 处嵌在 AND 内） | 121 是去重前数；去重后 118，dedup §6 数字未更新 |
| 任意 host 正则 79 条 | dedup §6：79 条 | 首位 80 条（`https?` 78 + `http?` 1 + 纯 `http` 1）；中段另 14 条 | 79 = 排除纯 http 行后的口径，已闭环 |
| 被 REJECT 掩盖的 MITM host 62 个 | dedup §5：62 个 | 78 个（精确 68 + 通配 10；SUFFIX 规则掩盖 59、DOMAIN 规则掩盖 19） | **无法复现**，审计底稿已失；建议以 78 为准（定义见 §3.1） |
| 302 共 57 条 | 报告 §6 / dedup §5：57 条 | 去重后 56 条（Base 54 + App 2） | 57 是去重前数（含恒电行）；Base 54 = translate.google.cn 1 + 其余 53 |
| 47 组不同动作 | 报告 §4：47 组 | 可确认 47 组；另 1 组因 build.log 截断无法辨认动作 | 基本一致，1 组方法缺口 |
| [Body] 61→54 | 报告 §7：61→54 | 现文件规则 50 条；段总行数 55（50 规则 + 4 注释 + 1 空行） | 口径差：61→54 是含注释行的段总行数（57 规则 + 4 注释 → 50 + 4），一致 |
| 25 条未锚定 / 16 条明文 | dedup §5：25 / 16 | 未锚定 25 条；明文 18 条（16 锚定 + 2 未锚定） | 16 是锚定口径；全量明文为 18 |
| MITM 875 | 报告 §4：875 | 875（含 1 排除项） | 一致 |
| 全部规模数 | 报告 §4 | 逐项一致（§1.3） | 一致 |

## 9. 问题清单（按严重程度）

1. **低——疑似笔误的 scheme（1 条）**：合集 L3670 `^http?:\/\/tianqi\.2345\.com\/api\/content\/getContentFeeds\.php - reject-dict`。`http?` 作正则只匹配 `http://`，不匹配 `https://`；且无 `https?` 孪生行、无 [Rule] 兜底。若该 App 走 HTTPS，此规则永不触发。建议：与上游（adlite）核对后改为 `https?`，或确认该端点确为明文。
2. **低——去重漏网的死行（1 条）**：合集 L3669 `^http?:\/\/wallpaper\.soutushenqi\.com\/v\d\/home\/dialog - reject-200`，L2518 有同动作 `https?` 孪生行且匹配集完全包含它。建议：删 L3669（零行为变化；归一化去重时 `http?` 与 `https?` 未被视作等价，build.py `_urlrw_norm` 可补这一归一）。
3. **低——同族第 3 条 `http?` 行**：合集 L3671 `^http?:\/\/.*\.pglstatp-toutiao\.com - reject-200`。虽有 `DOMAIN-SUFFIX,pglstatp-toutiao.com,REJECT` 兜底（连接层已拒），但行本身对 HTTPS 无效；与 L3669 同批，建议一并核对（若上游本意是 `https?`，应改；若本意仅 http，则留）。
4. **低——7 条脚本无体积上限**（§5.1）：抖音（`max-size=0`）、油管 3 条（`max-size=-1`）、微博 4 条（无字段）；且 9 个脚本文件内均无响应体大小守卫。最大暴露面是油管 player 响应与微博时间线响应。建议：给抖音/微博补 `max-size=2097152,timeout=5`（与其他 17 条一致）；油管是否补上限须 Van 定（player 响应可能超 2 MiB，贸然加会截断正常处理）。
5. **低——`weibo_launch.js` 无 try/catch**：JSON.parse 失败会抛错；是否满足 §9 fail-open（返回原始响应），须 Mock/真机确认。
6. **信息——78 个 MITM host 被 Rule 掩盖**（§3.1）：有意保留的双保险，不建议删；但若日后删对应 [Rule]，这些 host 的 MITM 会突然生效（新增 TLS 失败面），改动时须联动检查。
7. **信息——12 条原子组 pattern 无法进 Node 测试**：ICU 下合法，但 Node 侧的正则测试覆盖有 12 条缺口；等价性/性能测试若走 Node，须注明排除这 12 条（本次全量扫描即排除了它们）。
8. **信息——等价性覆盖缺口**（§7.4）：顺序、跨模块首-match、正则语法、动作拼写、max-size、脚本语法、jq 语法、性能阈值均不在 pipeline 检查内；其中「段内顺序」与「正则语法」建议后续补进 check.py（纯静态可做）。

## 10. 需要真机验证的结论（全部未做）

以下结论静态无法判定，须按任务书 §8.8 / §15.5 在真机上验证；本报告不代断：

1. 61 对 Map Local×URL Rewrite 同端点配对，哪边先命中（两边都返回 stub）。
2. 小红书 Body 5 组重复 pattern（14 行）与 Script×Body 9+17：多条 http-response-jq 是否链式执行、Script 与 Body 的执行顺序。
3. `*.x` 是否含裸 `x`、mid-`*`（46 个）的 MITM 语义——决定其余 76 个通配符冗余能否删、3 个裸域（`amemv.com`、`snssdk.com`、`weibo.com`）是否保留。
4. 175 个 https token 无 MITM 覆盖（反向缺口，dedup §5）：补 MITM 是新增解密面，另案。
5. `max-size=0`（抖音）与「无 `max-size` 字段」（微博）在 Shadowrocket 客户端的实际语义（是否等于不限）。
6. 油管 player 响应实际体积与 `youtube.response.js` 在无上限下的执行耗时；`max-size` 补不补、补多少。
7. `weibo_launch.js` 异常时是否 fail-open（返回原始响应）。
8. L3670（天气 2345 行）`http?` 是否确为笔误——看该 App 是否对该端点发 HTTPS 请求。
9. 全部性能方向性判断（§6）：规则数下降是否体现在启动/加载时间、每连接延迟、耗电与发热上——须任务书 §8.8 的 A/B/C/D 对照组（无模块 / 现有模块 / 优化后合集 / 全部模块组合），同设备、同系统、同 App 版本、同网络、同亮度、相似负载下测。
10. 拆分三模块的加载顺序语义（Base → AppCleanup → YouTube）与合集内顺序是否等价——须真机上以拆分形态跑同一组广告请求对照。

## 附录：方法与产物

- 测量脚本（均在 `~/workspace/shadowrocket-module/Audit/` 下，只读分析，未改生产文件）：
  - `phase9-measure.py` → `phase9-measure.json`（规模表、动作分解、MITM 计数）
  - `phase9-order.py` → `phase9-order.json`（顺序依赖复测；输入为 build.log 的 Phase 8 去重记录 + 现文件）
  - `phase9-mitm.py` → `phase9-mitm.json`、`phase9-mitm.txt`（MITM 死 host 与 Rule 掩盖）
  - `phase9-regex.py` → `phase9-regex.json`（正则分类；host 分类复核另有 `phase9-hostclass.json`）
  - `phase9-regex-timing.js` → `phase9-regex-timing.json`（Node V8 计时，相对数）
  - `phase9-scripts.py` → `phase9-scripts.txt`、`phase9-scripts.json`（脚本触发面与守卫检查）
  - `phase9-build-run{1,2,3}.log`、`phase9-build-before.txt`（3 次构建记录）
- 构建与检查：build.py 运行 3 次（exit 0，三次 SHA256 一致）；check.py 运行 1 次（ALL CHECKS PASSED，1 warning）。
- 引用：任务书 §7 / §8 / §15；第八阶段报告 `Audit/Reports/phase8-report-2026-12-10.md`；`Audit/phase8-dedup.md`；build.log 的 Phase 8 去重记录。
