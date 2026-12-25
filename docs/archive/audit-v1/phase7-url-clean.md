# 第七阶段 worker 2：URL 追踪参数清理＋链接净化

- 核查日期：2026-12-10
- 基线：`Van-ADBlock.sgmodule` 4,047 行，SHA256 `dd3494c46782d013c3ebc2b84103ce3758028268209595fa83930cb3e2839a66`（本次实测；与 phase 6 报告的 4,052 行 / `e8e70473…` 相差 5 行，为 phase 6 构建期清理已应用所致）
- 分支：`dev/v2-rebuild`（未做任何 git 操作）
- 权威依据：项目执行任务书（§5.5、§6.3/§6.4、§8.1、§8.3、§10、§11）、`Audit/coverage-matrix.json`（“隐私-URL 追踪参数清理”“增强-链接净化”两条均为“暂不支持”）
- 性质：只出提案，不改任何生产文件。本文件不改动 `Van-ADBlock.sgmodule`、`scripts/`、`sources/`、`build.py`、`check.py`；未跑 `build.py`；未推仓库；未联系 Van。
- 交付：
  - 本报告 `Audit/phase7-url-clean.md`
  - 候选规则 `Audit/phase7-proposals/url-clean.rules`（17 条，自写，MIT）
  - 验证脚本 `Audit/phase7-proposals/url-clean.test.py`（Python 3 模拟器，64 项全部通过，见 §7）
- 方法：上游来源只读调研（未下载运行上游代码；上游网页/源码内容按任务书 §10 视为不可信输入，只作调研材料）；模块内 MITM 与 URL Rewrite 现状逐项 grep 核实；候选规则用 Python 模拟器真实跑出结果（非手工推演）。

## 0. 结论先行（给协调员的一页摘要）

1. **“全网去 utm”在 Shadowrocket 下做不到。** HTTPS 的 path/query 在 TLS 内，代理不解密就看不见；只有列入 `[MITM]` 的主机名才能改写 query。通用规则即使写出来，对未 MITM 的域也是静默失效——不是误伤，是零效果。见 §3.1。
2. **能做的只是 host-scoped 的窄功能。** 候选规则 17 条，只覆盖 13 个 Web 域，分两层：Tier 1（微博、小红书，Web 域已在 MITM，无需新增）可直接试点；Tier 2（淘宝/天猫、京东、拼多多、YouTube、X、哔哩哔哩、知乎）各须 Van 逐域批准新增 MITM，见 §5.1。
3. **机制上可行，但依赖两个未验证假设。** ① replacement 支持 `$1/$2` 捕获引用——模块现有 1,603 行 `[URL Rewrite]` 中 **0 行**用过 `$1`，是全组规则最大的单点风险；② 首条匹配胜出、302 链逐跳重入改写引擎——Surge 官方文档支持，Shadowrocket 官方文档未明确写出。并入前必须真机验证，验证清单见 §6（V-1 至 V-6）。
4. **302 链是唯一可用的剥离手段，但有代价。** 一个 URL 含 N 个追踪参数就要 N 次重定向往返（实测最多 4 跳）；浏览器/WebView 会跟随，App 内 API 请求是否跟随取决于客户端实现；POST 请求经 302 会被改写为 GET（须用 307 才能保方法，但 307 同样依赖客户端跟随）。透明改写（Surge 的 `header` 模式）能避开往返代价，但模块内 0 行使用、Shadowrocket 支持未证实，不作候选。见 §3.2–3.4。
5. **链接净化（短链展开、营销跳转 unwrap）用 URL Rewrite 做不到。** 短链目标只存在于服务端，代理无法凭空展开；`google.com/url?q=`、`link.zhihu.com/?target=` 这类包装的目标是百分号编码，`$1` 不解码，302 过去是坏链。唯一可行的路线是 http-request JS（解码后 `$done({url})`），但那需要“类全局”请求脚本钩子，与任务书 §8.2（禁止全局请求脚本）冲突，且每个包装域都要 MITM。建议：链接净化不进入核心模块，只作独立按需功能评估。见 §4。
6. **许可证结论：没有一家上游的规则文本可以直接抄。** AdGuard GPL-3.0、ClearURLs LGPL-3.0、adfilt 自定义非标准许可证、Neat URL/Linkumori 许可证未核实、Brave/Firefox 清单 MPL-2.0——全部只取“参数名”这一事实性需求，正则写法全部自写。候选规则文件本身为 MIT。见 §2。
7. **抖音不给规则。** 抖音分享走 `v.douyin.com` 路径短链（无法展开），视频页自带 `a_bogus` / `msToken` 是反爬签名、碰了就坏；未发现抖音有可安全剥离的 query 追踪参数。见 §5.3。

## 1. 模块现状核实（grep 实测，非印象）

| 核查项 | 结果 |
|---|---|
| `[URL Rewrite]` 段 | 第 2302–3904 行，共 1,603 行 |
| 其中动作为 302 的规则 | 57 行（均为整站/整路径重定向，如 `translate.google.cn → translate.google.com`、盗版站跳转），无一针对 query 参数 |
| 其中使用 `$1`/`$2` 捕获引用的规则 | **0 行**（`awk … /\$1/` 在 2302–3904 行内零命中） |
| 其中使用 `header`（透明改写）的规则 | **0 行**（只有 `reject` / `reject-200` / `reject-img` / `302` 四种动作） |
| `(?:...)` 非捕获组、`.*?` 惰性量词 | 有先例（第 2308、2519 行等），候选规则的写法风格与之兼容 |
| `[MITM]` 主机名总数 | 1,154 个（单行列表，`,` 切分计数） |
| 已在 MITM 的 Web 域（与本任务相关） | `*.weibo.com`、`weibo.com`、`*.weibo.cn`、`*.xiaohongshu.com`、`www.xiaohongshu.com`、`link.zhihu.com`、`www.zhihu.com` |
| 不在 MITM 的 Web 域 | `item.taobao.com`、`m.taobao.com`、`*.tmall.com`（Web）、`item.jd.com`、`www.jd.com`、`mobile.pinduoduo.com`、`www.youtube.com`、`youtu.be`、`x.com`、`twitter.com`、`www.bilibili.com`、`m.bilibili.com`（API 域如 `acs.m.taobao.com`、`api.m.jd.com`、`edith.xiaohongshu.com` 在列，但分享链接不走 API 域） |
| `[Script]` 段 http-request 脚本 | 仅 2 条，均为 YouTube 专用（`youtube.request.init`、`youtube.request.log_event`）；无通用请求脚本，符合 §8.2 |

## 2. 来源调研与许可证结论

只读调研，未下载运行上游代码。判定标准按任务书 §11：只接受 MIT / Apache-2.0 / CC-BY 等可改写再分发的；GPL/AGPL、无许可证、明确禁转载的只取需求、不抄原文。

| # | 来源 | 内容与用途 | 许可证（核实方式） | 结论 |
|---|---|---|---|---|
| S1 | AdGuard `AdguardTeam/AdguardFilters`，`TrackParamFilter/sections/`（`general_url.txt` 通用参数、`specific.txt` 站点专属、`allowlist.txt` 例外） | 最完整的追踪参数清单（含 `$removeparam` 语法）；取参数名需求 | **GPL-3.0-only**（仓库 LICENSE；多家第三方复核一致，见 hysenlabs 2026-10-21 同步数据与 SourceForge 记录） | ❌ 不抄原文。只取参数名（如 `utm_*`、`fbclid`、`gclid` 的存在性）作需求；正则自写。注：其编译产物 FiltersRegistry 为 LGPL-3.0，同样是 copyleft，不改变结论 |
| S2 | ClearURLs 扩展与规则库（`ClearURLs/Rules`，GitLab 托管规则文件；扩展本体 LGPL-3.0） | 参数清理＋跳转展开＋History API 清洗＋ping 拦截的完整行为参考；规则按站点/参数组织 | 扩展 **LGPL-3.0**（AMO 1.28.0 页面明示）；规则库 **LGPL-3.0** | ❌ 不抄原文。只取行为需求（哪些参数要清、哪些跳转要展）。其“规则下载后本地执行”的架构在 SR 下无对应物 |
| S3 | DandelionSprout `adfilt`：`LegitimateURLShortener.txt`（Actually Legitimate URL Shortener Tool）与 `ClearURLs for uBo/clear_urls_uboified.txt`（ClearURLs 的 uBO 转换版） | `$removeparam` 形式的现成清单；含已知的 breakage 排除表（`KNOWN_BAD_FILTERS`，如勿删 Google 的 `sa`/`usg`） | **Dandelicence v1.4**（2021-12-02，仓库 `LICENSE.md` 全文实读）：自定义非标准许可证，允许改写再分发但附条件（§1 保留许可证文本或链接；§4 上游可要求署名/移除；§6 转变性作品（改动 >20%）可换许可证；§7 ≥100 国可获得性、§8 禁售未改动副本 <500,000 份）。不是 OSI 认可许可证，与仓库 MIT 主线不兼容 | ❌ 不抄原文。只取两点需求：① 排除表思路（`sa`/`usg`/`referrer` 这类易误伤参数不列入）；② 其“转换版”的教训——ClearURLs 规则直转 `$removeparam` 仍会 break 网站，须逐条设例外 |
| S4 | Brave（`brave-core`，MPL-2.0）与 Firefox（`StripOnShare.json` MPL-2.0 / `StripOnShareLGPL.json` LGPL，Bug 1920601 元任务） | 浏览器级 query stripping 清单：Firefox 初始列表 `mc_eid`、`oly_anon_id`、`oly_enc_id`、`__s`、`vero_id` 等；Brave 另有 strip-on-copy | **MPL-2.0**（文件级 copyleft；brave-core 根 LICENSE）及 LGPL 部分 | ⚠️ 只取参数名。MPL-2.0 是文件级 copyleft：改动 MPL 文件本身须同许可证公开；参数名是事实，不构成对 MPL 文件的复制。本报告与候选规则均未复制其文件内容，仅把参数名列入自写正则 |
| S5 | Neat URL（现 Linkumori，`Smile4ever/Neat-URL` → `Linkumori/Linkumori-Extension`） | 170 个默认参数、按站点/服务分类、支持 `param@domain` 与 `utm_*` 前缀写法；Chrome 侧用 declarativeNetRequest 在请求离境前剥离 | **未核实**（本次检索到的商店页与评测均未给出许可证；仓库 LICENSE 未在检索结果中确认） | ❌ 不采用。许可证未核实即按“不可用”处理；只取“170 参数、分类管理、排除优先于删除”的产品思路 |
| S6 | `url-sanitize`（Rust crate / PyPI，MIT 代码） | 合并 ClearURLs＋Brave＋Firefox 目录的现成实现；其自身声明“AdGuard（GPL-3.0）源未嵌入”，发行许可证为 `MIT AND LGPL-3.0-only AND MPL-2.0` | 代码 MIT；嵌入的规则数据 LGPL-3.0＋MPL-2.0 | ❌ 不抄、不引、不装。只作佐证：① 它的存在证明三家清单可以合并去重；② 它明确排除 AdGuard GPL 源，印证 S1 的 copyleft 判断 |
| S7 | Surge 官方手册（`manual.nssurge.com/http/url-rewrite.html`） | URL Rewrite 权威语义：正则匹配完整 URL、replacement 支持 `$1`、类型分 `header`（默认，透明）、`302`、`307`、`reject`；“URL Rewrite 只作用于 HTTP 引擎处理的请求；HTTPS 须对该主机名启用 MITM” | 官方文档（非代码，无许可证问题） | ✅ 机制依据。Shadowrocket 与 Surge 同源语法，模块内现有 302 规则与之一致；但 Shadowrocket 自身是否完整实现 `header` 模式未证实（见 §3.2） |
| S8 | Loon / Quantumult X / 社区中文模块 | 检索未发现 Loon/QX 有官方或主流的“URL 追踪参数清理”成品模块；中文社区同类需求多以 Surge/QX 的 `rewrite_local` 或脚本实现，未见可复用的权威清单 | — | ❌ 无可用来源。Loon（`nsloon.app`）与 QX 的 URL Rewrite 语义与 Surge 同源，可作机制旁证，不作规则来源 |
| S9 | 各厂商官方文档（参数名事实来源） | Google Analytics（`utm_*` 九个）、Google Ads（`gclid`/`gbraid`/`wbraid`/`dclid`）、Microsoft Advertising（`msclkid`）、Meta（`fbclid`）、TikTok（`ttclid`）、X（`twclid`）、LinkedIn（`li_fat_id`）、Yandex（`yclid`）、Mailchimp（`mc_cid`/`mc_eid`） | 厂商文档（事实性名称，无版权问题） | ✅ 参数名的事实依据。候选规则第 1、2 组的参数表即按此九家文档整理，另有 Firefox 清单补 `__s`/`oly_*`/`vero_id` |

**许可证总判定：** 本任务不存在“可直接抄入 MIT 仓库”的上游规则文本。所有候选规则均为自写（参数名取自厂商文档与上述清单的事实性需求，正则结构为本次原创的两段式 A/B 写法）。候选文件头已标注 MIT；若将来要吸收任一上游的整段规则文本，须先由协调员按 §11 逐项登记（作者/仓库/文件路径/Commit SHA/SHA256/许可证/改动说明），且 GPL/LGPL 来源整段吸收与 MIT 主线冲突、原则上不做。

**各家清单对参数名的覆盖（用于 §5 逐条建议的依据）：** 通用大族 `utm_*`、`fbclid`、`gclid`、`msclkid`、`yclid`、`mc_cid`/`mc_eid` 在 S1/S2/S4/S6 中全部出现；`gbraid`/`wbraid`/`dclid`/`ttclid`/`twclid`/`li_fat_id`/`igshid`/`srsltid`/`vero_id`/`_ga`/`_gl`/`gclsrc`/`_hsenc`/`_hsmi` 在其中至少两家出现；`__s`/`oly_anon_id`/`oly_enc_id` 仅 Firefox 清单。中文 App 参数（`spm`/`scm`/`ali_trackid`/`utparam`、`wm`、`xhsshare`/`appuid`/`apptime`、`si`、`spm_id_from`/`vd_source`/`share_*`）不在任何一家西文清单里，是本次按 Van 常用 App 另行整理的（见 §5.2）。

## 3. 机制分析：Shadowrocket URL Rewrite 能否实现参数剥离

### 3.1 第一性约束：HTTPS query 须 MITM 才能看见（决定成败的一条）

- Shadowrocket 是代理/VPN 形态：对 HTTPS 请求，不解密时只能看到 SNI（主机名），path 与 query 都在 TLS 内。社区文档与 DeepWiki 的 SR 词条一致表述：“For URL rewriting to work on HTTPS traffic, the domain must be included in the [MITM] hostname list… If MITM is not active for a domain, Shadowrocket can only see the encrypted SNI and cannot rewrite specific paths or query strings.”Surge 官方手册原文亦然：“URL Rewrite only applies to requests handled by the HTTP engine. HTTPS requests can only be rewritten if MITM is enabled for the hostname.”
- 推论（诚实写出）：
  1. **通用规则（不限 host）对 HTTPS 完全无效**——这正是 uBlock/AdGuard 能做而 SR 不能做的事：浏览器扩展在请求离境前、TLS 建立前就能改 URL；SR 在 TLS 之外，只能对已解密的 host 下手。
  2. **每个要净化的 host 都要进 MITM。** 这与任务书 §8.4（MITM 只覆盖必要业务接口、禁止 `hostname = *`、每个 MITM 主机名须对应至少一个实际净化功能）直接冲突——为“去掉分享链接里的 utm”而把 `item.taobao.com`、`www.youtube.com` 等 Web 域整体解密，是拿隐私换隐私：解密面扩大后，登录态、Cookie、浏览记录都会经过本地检查路径。须 Van 逐域批准，不能默认打包。
  3. **证书 pinning 的 App 直接免疫。** 淘宝/京东/拼多多/抖音 App 内嵌 WebView 或 API 若做 pinning，MITM 证书会被拒，规则连触发机会都没有；只能对未 pinning 的 WebView/浏览器跳转生效。真机验证时须逐 App 测（§6）。
  4. **HTTP 明文流量无需 MITM**——但 Van 常用 App 的分享链接今天几乎全是 HTTPS，此条基本无实际收益。

### 3.2 302＋正则捕获的可行写法（候选规则即按此写）

- 语法（Surge 手册＋模块内 57 条 302 规则共同印证）：`pattern replacement 302`，pattern 为正则、匹配完整请求 URL，replacement 支持 `$1` 捕获引用，动作 302 由客户端发起二次请求。
- 核心困难：正则替换是“一次匹配、一次重构”，不能表达“删除 query 中任意子集、保留其余全部参数”。可行的最小完备写法是**每族 2 条规则覆盖 4 个位置**（候选文件即此结构）：
  - **A 规则（首位/唯一）：** `^(https?://HOST[^?#]*\?)(?:族)=[^&#]*&?(.*)$` → `$1$2 302`。参数在首位时去掉它与后面一个 `&`，其余原样保留；唯一参数时留下孤 `?`，由 §0 收尾规则清除。
  - **B 规则（中间/末位）：** `^(https?://HOST[^?#]*\?[^#]*?)&(?:族)=[^&#]*(&[^#]*)?$` → `$1$2 302`。惰性前缀定位到目标参数前一个 `&`，去掉“`&参数=值`”一段；中间位置时 `$2` 带回 `&其余`，末位时 `$2` 为空。
  - 两条规则互不重叠（A 要求族参数紧跟 `?`，B 要求族参数前有 `&`），顺序无关；同一 URL 含多个追踪参数时靠 302 链逐跳剥离（§3.4）。
- 写法边界：
  - `(?i)` 未使用：模块内 `[Script]`/`[Map Local]` 有 `(?i)` 前缀的先例，但 `[URL Rewrite]` 段内 0 行用 `(?i)`；候选规则只写小写参数名，大写 `UTM_SOURCE` 不剥离（fail-closed，测试用例 `keep/uppercase-UTM` 已锁定该行为）。
  - `%` 编码的参数名（如 `%75tm_source`）匹配不到（fail-closed，测试已锁定）。
  - `#fragment` 后的内容不随请求发送，SR 永远看不见；候选规则只在追踪参数位于首位时能连带保留 fragment（A 规则的 `(.*)$` 会吞下 `#…`），位于中间/末位时因 B 规则的 `[^#]` 截断而**不匹配、原样放行**（fail-closed，测试已锁定）。
  - query 值里含字面 `&`（未编码）会被当作分隔符——这是 URL 语义本身，任何实现都一样，不是本方案特有缺陷。
  - **最关键的未验证点：`$1`。** Surge 手册明确支持 `$1`；第三方 SR 指南也以 `^http://example\.com/(.*) https://example.com/$1 302` 为例；但本模块 1,603 行 URL Rewrite **0 行用过 `$1`**，且本机无真机验证手段。若 SR 的 replacement 不支持捕获引用，17 条规则将整体 inert（或更糟：发出含字面 `$1` 的 Location）。并入前 V-1 验证是强制门槛（§6）。

### 3.3 首条匹配胜出与规则顺序

- `[Rule]` 段是“自上而下、首条匹配胜出”（SR 社区文档与模块注释一致）。`[URL Rewrite]` 段：Surge 语义为“仅首条匹配的改写生效”（MeowX 对 Surge 行为的复述：“Only the first matching URL rewrite applies”；`302`/`reject` 本就终止处理）；Shadowrocket 官方文档未明确写出该句，但模块内 1,603 行规则的写法（大量互斥的精确 pattern、无显式优先级标记）与“首条胜出”一致。
- 对候选规则的影响：
  1. **顺序决定每跳剥哪个参数，不决定最终结果。** 302 链每跳只剥一个参数，下一跳重新从头评估；只要规则集合完备（每族 A/B 齐全），最终收敛结果与顺序无关（模拟器实测：4 参数混合链 4 跳收敛，与顺序无关）。
  2. **顺序真正重要的是与既有 1,603 行规则的相对位置。** 既有规则多为 `reject(-200)`，若某条既有 reject 规则的 pattern 先于候选规则命中同一 URL，请求会被直接拒绝、轮不到剥离；反之候选规则在前会先 302，拒绝规则在重定向后的 URL 上再评估。并入时须把候选规则放在 `[URL Rewrite]` 段的明确位置并做冲突 grep（本次未并入，故只给方法，不给行号）。
  3. **禁止宽泛前置。** 候选规则的 host 全部显式枚举，pattern 以 `^https?://` 锚定；任何一条都不应提到段首去“抢”其他规则的匹配。

### 3.4 302 链的行为、代价与客户端差异

- **收敛性：** 每跳至少去掉一个追踪参数（或一个孤 `?`），query 严格缩短；参数耗尽即无规则命中，链终止。模拟器 62 个用例最大 4 跳、10 跳上限内全部收敛，无循环（循环的不动点只可能来自“命中但输出不变”的规则，模拟器对此有显式防卫分支）。
- **代价：** 每跳 = 一次完整的重定向往返（浏览器/WebView 内几乎无感；弱网下可感知）。含 4 个追踪参数的淘宝分享链接要 4 跳（实测 `mixed-chain-4/taobao`）。这是 302 方案固有的税，无法用正则消除。
- **客户端差异（必须诚实写出）：**
  - 浏览器（Safari/Chrome）与 WKWebView：默认跟随 302，GET 链无问题。
  - App 内 API 请求（NSURLSession 等）：GET 一般跟随 302，但部分 App 对非 200 响应直接按失败处理，或关闭重定向跟随；此时剥离不仅无效，还可能把一次正常请求变成失败。**API 域不建议上 302 规则**——候选规则只覆盖 Web 域（分享链接落地页），不覆盖 API 域，正是为此。
  - **POST 请求：302 会把 POST 改写为 GET**（RFC 7231 的历史行为，主流客户端均如此），可能丢 body、可能被服务端拒绝。候选规则的 host 均为 GET 落地页，POST 命中概率低；但若某分享动作是 POST（如 App 内“复制链接”走 POST 上报），302 规则可能误伤。保方法的写法是 `307`，但 307 同样依赖客户端跟随，且模块内 0 行 307、0 行 `header`，无先例可循。本次候选统一用 302（模块内唯一有先例的重定向动作），POST 风险写入 §5 各条风险栏与 §6 V-5。
- **替代方案比较：**
  - `header`（透明改写，无往返、不改方法）：Surge 手册有、SR 支持未证实、模块内 0 行。**本次不采用**，列为 V-2 验证项；若真机证实可用，候选规则可平移为 `header` 模式并去掉 302 链税。
  - http-request JS（`$done({url})`，正确解析 query、一次去全部参数、可解码 unwrap）：技术上最正确，但须“对所有相关 host 挂请求脚本”，与 §8.2（禁止全局请求脚本、精确匹配域名和接口）冲突，且每个 host 仍要 MITM。**本次不交付 JS**，只在 §4 作为链接净化的唯一可行路线记录。
  - Map Local / reject：与剥离无关。

### 3.5 正则性能（任务书 §8.3）

- 候选规则只用了 `^ $ (?:...) [...] *?` 四类语法，无嵌套量词、无回溯陷阱模式（如 `(a+)+`）、无超宽泛 host 匹配（13 个 host 显式枚举）。A 规则的 `[^&#]*` 与 B 规则的惰性 `[^#]*?` 均为线性扫描。
- 实测（模拟器性能探针，Python re，本地 VM）：4,821 字符长 query（400 个参数、无追踪参数）全规则扫描 **0.5 ms**；同长度、末尾带 `utm_source` **0.8 ms**、1 跳。无灾难性回溯。注意：这是 Python re 的数字，不是 SR 引擎（ICU/NSRegularExpression）的数字；量级结论（毫秒级）可参考，精确值以真机为准。
- 规则总数 17 条，对 `[URL Rewrite]` 段 1,603 行的增量约 1%，评估开销可忽略。

### 3.6 做不到的事（机制边界总表）

| 场景 | 能否做 | 原因 |
|---|---|---|
| HTTPS query 剥离（已 MITM 的 host） | ✅ 能（待 V-1/V-2 验证） | 见 §3.2 |
| HTTPS query 剥离（未 MITM 的 host） | ❌ 不能 | §3.1：TLS 内不可见 |
| 通用“全网去 utm” | ❌ 不能 | 同上；须 `hostname = *`，§8.4 明文禁止 |
| POST 体内的链接/参数 | ❌ 不能 | URL Rewrite 只看请求 URL，不看 body；body 改写须 http-response/request JS，且须 MITM |
| JS 生成的跳转（`location.replace` 等） | ⚠️ 间接能 | 跳转最终仍发 HTTP 请求，经过代理时同一规则生效（须 MITM）；但 JS 在页面内拼出的、从未发出的链接不在处理范围 |
| `#` 后的参数（如 `#?pk_campaign=`） | ❌ 不能 | fragment 不随请求发送，代理永远看不见；这是浏览器扩展（ClearURLs/Neat URL）的领地 |
| 百分号编码的嵌套目标（`?q=https%3A…utm_source%3D…`） | ❌ 不能（302） | `$1` 不解码；见 §4 |
| 短链展开（`t.cn`/`bit.ly`/`v.douyin.com`） | ❌ 不能 | 目标只存在于服务端；见 §4 |
| 证书 pinning 的 App/域 | ❌ 不能 | MITM 证书被拒，规则无触发机会 |
| 剥离后不留痕（无额外往返） | ❌ 不能（302 方案） | 每参数一跳；`header` 模式若证实可用可消除，见 §3.4 |

## 4. 链接净化（短链 / 营销跳转净化）评估

与追踪参数清理共用 §3 的机制前提，结论是**用 URL Rewrite 做不到**，分三类写清：

### 4.1 短链展开（`t.cn`、`bit.ly`、`v.douyin.com`、`is.gd` 等）

- **做不到。** 短码到目标的映射只存在于短链服务端的数据库里；代理收到 `https://t.cn/A6abc12` 时没有任何信息能推导出目标。唯一做法是替客户端跟随跳转（发请求、读 `Location`、递归），这需要一个“解析器”：要么是 http-request JS 主动 `fetch` 短链（把用户点的每个短链都发给脚本执行，隐私与延迟双重代价；且短链服务常有反爬/风控），要么是浏览器扩展在点击时处理。两者都不在 URL Rewrite 的能力内。
- **风险补充：** 即便用 JS 做，短链展开还会把“用户点了什么链接”暴露给解析逻辑的执行环境；且展开后的目标仍可能带追踪参数（须二次清理）。建议：不做；用户在浏览器里点开短链、看到目标后再决定，现状已足够。

### 4.2 营销跳转包装 unwrap（`google.com/url?q=`、`link.zhihu.com/?target=`、`youtube.com/redirect?q=` 等）

- **302 方案做不到（会出坏链）。** 包装的目标 URL 是百分号编码后嵌在 query 值里的，如 `https://link.zhihu.com/?target=https%3A%2F%2Fexample.com%2Fpage`。写一条 302 规则把 `$1` 提出来的结果是 `Location: https%3A%2F%2Fexample.com%2Fpage`——这不是合法的目标地址（`%3A` 在 scheme 位置不会被当作 `:`），浏览器要么报无效 URL，要么把它当作相对路径解析。Surge/SR 的 replacement 没有 URL-decode 步骤，未见任何文档或先例支持解码。
- **JS 方案能做，但不建议进核心模块。** http-request JS 可以 `decodeURIComponent` 后 `$done({url: dest})`，一次完成；但须对每个包装域（`link.zhihu.com` 已在 MITM，`google.com/url`、`youtube.com/redirect` 不在）挂请求脚本＋MITM，等于是为“少点一次跳转”新增常驻解密与脚本执行，与 §8.2、§8.4 的最小化原则冲突。建议：只作独立按需功能评估，不进入常驻模块；知乎 `link.zhihu.com` 虽已在 MITM，本次仍不写 unwrap 规则（候选文件 §9 为空节，占位说明）。
- **加密型包装（如淘宝 `s.click.taobao.com`、京东 `union-click.jd.com`）连 JS 也做不到。** 目标经平台密钥加密/签名，`t=`/`d=` 参数无法本地解码；只有平台服务端能解。任何“展开淘宝客短链”的方案都是不可行的，不要立项。

### 4.3 结论

链接净化在 URL Rewrite 层面的可交付物是**零条规则**：候选文件只含追踪参数清理的 17 条规则，短链与跳转包装均明确不写规则、只写原因。本节结论与覆盖矩阵“增强-链接净化：暂不支持”一致——不是没调研，是机制上不可为。

## 5. 逐条建议（给协调员定夺）

### 5.1 分层与并入顺序

| 层 | 规则 | MITM 现状 | 建议 |
|---|---|---|---|
| Tier 1（可试点） | §3 微博 `wm`（2 条）、§4 小红书 `xhsshare/appuid/apptime`（2 条）、§1–2 的 UTM/点击 ID 在微博/小红书域上的部分（已含在 4 条通用族规则内，随 host 生效） | Web 域已在 MITM，无需新增 | 通过 V-1/V-3 真机验证后，可先并入 Tier 1 的 4 条 host 专属规则＋2 条族规则在微博/小红书域上的效力；注意族规则是 host 全集写法，并入即对 Tier 2 host 也“声明”生效——但 Tier 2 host 未进 MITM 时它们静默失效，不产生误伤，只产生“以为生效”的错觉。建议并入时在文件头注明生效域清单，避免误读 |
| Tier 2（须 Van 逐域批 MITM） | §5 淘宝/天猫 `spm` 族（2 条）、§6 YouTube `si`（2 条）、§7 X `s`（2 条）、§8 B 站分享族（2 条）；§1–2 族规则在这些域上的效力随之生效 | Web 域均不在 MITM | 每个域单独请示 Van：是否接受为“去分享链接追踪参数”而解密该域 Web 流量。批一个、并一对；不批的域规则留作候选、不进模块 |
| 不并入 | 短链展开、跳转 unwrap（0 条规则，已说明原因） | — | 不立项（§4） |
| 不并入 | 抖音任何规则（0 条） | — | 见 §5.3 |

### 5.2 候选规则逐条表（17 条，行号为 `url-clean.rules` 内行号）

| 行 | 组 | 位置 | 剥离参数 | 用途 | 风险 |
|---|---|---|---|---|---|
| 54 | §1 UTM | A 首位/唯一 | `utm_[a-z_]+` | 13 域通用去归因 | 低。`utm_*` 命名空间即归因专用 |
| 55 | §1 UTM | B 中间/末位 | 同上 | 同上 | 低 |
| 68 | §2 点击 ID | A | `gclid/gbraid/wbraid/dclid/msclkid/fbclid/fb_action_ids/fb_source/ttclid/twclid/li_fat_id/yclid/igshid/mc_cid/mc_eid/srsltid/vero_id/_ga/_gl/gclsrc/_hsenc/_hsmi/oly_anon_id/oly_enc_id/__s` | 13 域通用去广告归因 | 低。唯一注意：Van 若将来自己投广告做转化归因，须先关本组（现不投广告，不适用） |
| 69 | §2 点击 ID | B | 同上 | 同上 | 低 |
| 76 | §3 微博 | A | `wm` | 微博分享去来源标记 | 低。`wm` 不参与渲染与登录态 |
| 77 | §3 微博 | B | 同上 | 同上 | 低 |
| 88 | §4 小红书 | A | `xhsshare/appuid/apptime` | 小红书分享去用户/时间标识 | 中。`appuid/apptime` 收益大；个别笔记若校验 `apptime` 时效（未见实例），先关本组再复核 |
| 89 | §4 小红书 | B | 同上 | 同上 | 中 |
| 101 | §5 淘宝/天猫 | A | `spm/scm/ali_trackid/utparam` | 商品/活动分享去归因；商品页靠 `id` 加载 | 低-中。只影响商家侧归因；活动页校验 `spm` 才发券属理论风险，未见实例 |
| 102 | §5 淘宝/天猫 | B | 同上 | 同上 | 低-中 |
| 112 | §6 YouTube | A | `si` | 油管分享去标识 | 低。`t=`（进度）、`list=`（列表）不在表内 |
| 113 | §6 YouTube | B | 同上 | 同上 | 低 |
| 122 | §7 X | A | `s` | X 分享去标记（仅 X 域内，绝不通用） | 低-中。`s` 为单字母名，只在 host 限定下安全；`t=` 含义未核实，未列入 |
| 123 | §7 X | B | 同上 | 同上 | 低-中 |
| 134 | §8 B 站 | A | `spm_id_from/vd_source/share_source/share_medium/share_plat/share_tag/timestamp/unique_k` | B 站分享去追踪 | 中。host 刻意只限 `www./m.`（不含 `api.bilibili.com`），因 `timestamp` 在 API 侧可能参与签名；`bvid`/`p=` 不在表内 |
| 135 | §8 B 站 | B | 同上 | 同上 | 中 |
| 148 | §0 收尾 | — | （孤 `?`） | 清除 A 规则剥唯一参数后残留的 `?` | 极低。只匹配 query 严格为空的 URL |

**刻意未列入的参数（及原因）：** `ref`（太多站点作业务引用 ID，S3 排除表亦有警示）；`from`/`refer_flag`（微博，含义未核实）；`t=`（X，含义未核实）；`xsec_token`/`xsec_source`（小红书，签名类，碰了会坏）；`a_bogus`/`msToken`（抖音，反爬签名）；`sign`/`token`/`sessionid`（签名/登录态，永不碰）；`s=` 通用版（只在 X 域内剥离）；`gclsrc` 以外 Google 内部参数（`sa`/`usg`/`ved`，S3 排除表点名会 break Google 搜索）。

### 5.3 抖音：为什么 0 条规则

- 抖音分享链接是 `v.douyin.com/xxxx/` 路径短链（§4.1：无法展开）；
- 抖音视频页 `www.douyin.com/video/<id>` 的 query 参数主要是 `a_bogus`（反爬签名）与 `msToken`（设备 token），剥离即破坏请求；
- 未发现抖音有可安全剥离的 query 追踪参数。结论：抖音不在本次候选覆盖内；若将来发现抖音分享链接带 `utm_*`，§1–2 的族规则 host 表需另行加 `douyin.com` 并新增 MITM——目前不加（无实测样本支撑）。

### 5.4 与既有规则的冲突面

- 既有 57 条 302 规则均为整站/整路径重定向，与候选规则的 pattern 无交集（候选规则要求 URL 含 `?族参数=`，既有规则多为无 query 的路径匹配；逐条 grep 核对：`translate.google.cn`、`taobao.com/` 根路径等均不在候选 host 的 query 场景内）。
- 既有 `reject(-200)` 规则：候选 host 的 Web 域上既有 reject 规则多为广告接口（如 `acs.m.taobao.com` 的开屏接口），与分享落地页路径不同；并入时仍须做一次全量冲突 grep（方法：对每条候选 pattern 的 host＋路径跑既有规则，看有无既有规则先命中同一 URL）。
- 候选规则之间无冲突：各族 pattern 互不重叠（族参数名无交集；A/B 按位置互斥）。

## 6. 真机验证清单（并入前的强制门槛）

| # | 验证项 | 方法 | 通过标准 | 未通过的后果 |
|---|---|---|---|---|
| V-1 | `$1/$2` 捕获引用在 SR `[URL Rewrite]` 生效 | 真机只加一条 UTM-A 规则，Safari 打开 `https://weibo.com/u/1?utm_source=x&id=2`，看请求日志/地址栏 | 落地 URL 为 `?id=2`（参数被剥、其余保留） | 失败则 17 条规则整体不可用，须改走 http-request JS 路线重立项 |
| V-2 | 首条匹配胜出、302 链逐跳重入 | 同一 URL 含 2 个追踪参数，看是否 2 跳后干净 | 2 跳收敛，无循环 | 若只剥一个即停，须改规则写法或放弃多参数场景 |
| V-3 | Tier 1 host（微博/小红书）MITM 下规则触发 | 在微博/小红书 App 内打开一条带 `utm_source` 的分享链接，看是否剥离且页面正常 | 剥离且页面正常 | 若 App pinning 导致 MITM 失效，Tier 1 降级为“仅浏览器跳转生效” |
| V-4 | Tier 2 逐域 MITM 批准与触发 | Van 逐域批 MITM 后，每域一条样本链接验证 | 同 V-3 | 不批的域不并入 |
| V-5 | POST 与登录态无误伤 | 在候选 host 上做一次登录态操作与一次下单/支付前置操作（不真付款），看是否被 302 干扰 | 登录态、下单流程不受影响 | 命中则把相关 host/路径加入排除，严重时整组回滚 |
| V-6 | 302 链无循环、无性能劣化 | 连续打开 10 条含多追踪参数的分享链接，观察加载时间与请求日志 | 无循环、无可感知的额外延迟 | 循环则立即回滚该组规则 |

另：`header`（透明改写）模式是否可用，可在 V-1 通过后顺带验证一条；若可用，候选规则可平移为 `header` 模式、去掉 302 链税（规则文本结构不变，只换动作）。

## 7. 测试结果（真实跑出，非手工推演）

- 脚本：`Audit/phase7-proposals/url-clean.test.py`（Python 3.12.3，本地 VM，`python3 url-clean.test.py`）
- 模拟语义：规则按文件顺序、首条匹配胜出、每跳一条、302 链上限 10 跳；replacement 的 `$1/$2` 转 Python 引用；正则用 Python `re` 近似 ICU（只用了两边共有的语法）。
- **结果：64 通过 / 0 失败 / 64 项；最大跳数 4；无循环。**
- 用例构成：strip 类 39 条（UTM 四位置、点击 ID 族 16 条、淘宝 `spm` 族 4 条、微博 `wm` 2 条、小红书分享组 1 条、YouTube `si` 2 条、X `s` 2 条、B 站分享组 2 条、混合 4 参数链、fragment 保留、登录 token 保留＋utm 剥离、空 query 清理）；keep 类 23 条（淘宝/京东/拼多多/油管/小红书签名/ B 站业务参数、支付宝/微信支付、微博登录、Apple 登录、抖音 `a_bogus`/`msToken` 与短链、`t.cn`/`bit.ly`、Google/知乎编码跳转包装、fragment 中间位置局限、大写 UTM、非 X 域的裸 `s`、刻意排除的 `ref`、作值的 `utm_source`、无 query、编码参数名）；性能探针 2 条。
- 性能探针：4,821 字符长 query（400 参数、无追踪参数）全规则扫描 **0.5 ms**、0 跳；同长度末尾带 `utm_source` **0.8 ms**、1 跳。无灾难性回溯（§8.3）。
- 完整逐行输出（64 行）见脚本运行记录，摘要如下（失败为 0，故无失败详情）：
  - `utm-only/weibo` 2 跳、`utm-x3-chain/xhs` 4 跳、`mixed-chain-4/taobao` 4 跳（`55, 69, 69, 102` 行依次命中）、`xhs-share-trio` 3 跳后 `xsec_token`/`xsec_source` 完整保留、`si-only/youtu.be` 2 跳、`s-only/x` 2 跳、`bili-share-trio` 3 跳；
  - 全部 23 条 keep 用例均为 0 跳、原样不动；
  - 两条“有意失败”的 keep 用例（`keep/fragment-middle-limitation`、`keep/uppercase-UTM`）锁定的是机制边界本身（§3.2），不是规则 bug。
- **测试性质声明：** 以上是静态/模拟验证（Python `re` 近似 SR 引擎、假设 `$1` 与首条胜出成立）。真机验证仍未做；模拟通过 ≠ 设备上生效。§6 的 V-1 至 V-6 是并入前的强制门槛。

## 8. 结论与移交

1. **可交付：** 17 条自写候选规则（MIT）＋64 项模拟验证全过。Tier 1（微博、小红书）具备试点条件，只待 V-1/V-3 真机验证；Tier 2 每域须 Van 单独批 MITM。
2. **不可交付（已证伪）：** 通用全网去 utm、短链展开、营销跳转 unwrap、抖音规则——四项均有明确的机制原因，做不到的部分已在 §3.6、§4、§5.3 写清，不建议再立项（除非改走 http-request JS 路线并接受 §8.2 的冲突评估）。
3. **最大风险：** `$1` 捕获引用在 SR `[URL Rewrite]` 中 0 行先例（V-1）；其次是 302 链对 App 内 API 请求的跟随行为（V-5）与证书 pinning（V-3）。
4. **建议的下一步（由协调员定夺）：** ① 先做 V-1 单条规则真机验证（成本最低、决定整组生死）；② V-1 通过后做 V-3（Tier 1 试点）；③ Tier 2 逐域请示 Van 批 MITM；④ 链接净化不进入核心模块，若 Van 坚持要，另立“独立按需 JS 功能”评估，不混入常驻模块（任务书 §5.5 原话：低频工具不无条件混入核心模块）。
5. **覆盖矩阵更新建议（由协调员改，不由本 worker 改）：** “隐私-URL 追踪参数清理”可由“暂不支持”改为“候选已出（Tier 1 待真机验证，Tier 2 待 MITM 批准）”，备注指向本报告；“增强-链接净化”维持“暂不支持”，备注“机制上不可为，见 §4”。
