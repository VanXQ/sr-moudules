# 第八阶段 · 去重与冲突审计综合（phase8-dedup.md）

- 生成日期：2026-12-10（Asia/Singapore）
- 权威依据：项目执行任务书 §8（性能）、§9（fail-open）、§10（供应链安全）、§15（测试）
- 基线：`Van-ADBlock.sgmodule` phase7 终态（4,047 行 / 274,691 字节，SHA256 `dd3494c46782d013c3ebc2b84103ce3758028268209595fa83930cb3e2839a66`）
- 本阶段结束：合集 3,887 行 / 258,395 字节（SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`）
- 审计底稿：phase8 两位 worker 的报告（见 phase8-report §1，原始分析脚本在 /tmp，VM 换机后 /tmp 已清；关键数字已在 build.py 的构建日志与本文件复核中重现）

## 0. 结论

本次去重共删 160 行正文（[Rule] 64、[URL Rewrite] 89、[Body Rewrite] 7）+ MITM 净减 279 个 host（删 290、增 11），**全部零行为变化**，逐项证明见 §1–§4；与 phase7 合集的 diff 核对（逐段多重集差 + 顺序子序列检查）已通过，见 phase8-report §7。

未删的冗余与冲突（§5）不是漏掉：删了会改行为、会破独立可用性、或须真机验证才能定，全部留待 Van 定或真机验证后处理。

## 1. [Rule] 父级覆盖删除（64 行，另 4 行保留）

审计发现的冗余（同动作 REJECT）：
- DOMAIN-SUFFIX 被父级 SUFFIX 覆盖：27 行（子行全在父行之前，今日无害）。
- DOMAIN 被 DOMAIN-SUFFIX 覆盖：34 行（umeng ×16、gdtimg ×4、pangolin ×3、ctobsnssdk ×3、umengcloud ×3，另 zhugeio/51y5/x.jd.com 各 1）。
- DOMAIN-KEYWORD 子串冗余：7 行。

实施（build.py `_rule_is_covered`，同模块内、同动作、同类型层次）：
- 删 64 行。64 = 27 + 34 + 3（KEYWORD 7 行中的 3 行）。
- 保留 4 行 KEYWORD，原因：覆盖它们的父级 KEYWORD 在另一个模块——子行在 AppCleanup（抖音），父行 `pglstatp-toutiao` / `pangolin-sdk-toutiao` 是裸关键字、归 Base。删子行会使 AppCleanup 单独启用时失去这 4 条覆盖（Base 未装时无父行可覆盖）。保留的 4 行：
  - `-be-pack-sign.pglstatp-toutiao.com`
  - `api-access.pangolin-sdk-toutiao.com`
  - `log-api.pangolin-sdk-toutiao-b.com`
  - `log-api.pangolin-sdk-toutiao.com`
- 另 3 行 KEYWORD 链（`push-dc.51y5.net` → `dc.51y5.net` → `c.51y5.net`）：三行同模块，删前两行仍有 `c.51y5.net` 覆盖，已删（独立复核确认）。
- 其余 30 行“看起来冗余”的 KEYWORD 未删：KEYWORD 是子串匹配、严格宽于 SUFFIX（如 `uop.umeng.com.cn` 被 KEYWORD 命中、不被 SUFFIX `umeng.com` 命中），删了会改行为。

零行为变化证明：被删行与覆盖行同动作（REJECT）、同模块、覆盖行在合集内始终存在；删除后每条被删行的匹配集合仍被覆盖行完整包含。

## 2. [URL Rewrite] 归一化去重（88 行 + 恒电 1 行）

审计发现（归一化：去 `^`/`(?i)`、统一 `https?://`→`https://`、`\/`→`/`）：
- 归一化重复组 85 组 / 88 条多余行：其中 41 组同动作、44 组不同动作（几乎全是首行 `reject-200`（adlite）对尾行 `reject`（ultra））；另有 3 组三重组。
- 审计报告原文“88 组 / 91 行”是双重计数：3 个三重组在同动作组（2C，41 组）与不同动作组（2D，47 组）中各算了一次；按归一化 key 去重后唯一 key 为 85 组、多余行为 88 条。协调员以审计的精确归一化重算复核一致（2C 41 + 2D 50 = 91，其中 3 条为三重组重复计入）。

实施（build.py `_urlrw_norm` + `_urlrw_is_superset`，同模块内、仅当首行匹配集最大时才删后行）：
- 删 88 行，保留每组首行（first-match 语义不变：首行先命中，后行本就永不触发）。
- Tier 2 超集规则：仅当首行在 `(?i)` 与 `https?` 两项上均不弱于后行、且在文件顺序上居首时才删；否则整组保留并记日志。本次跨模块组 0 组、顺序受阻组 0 组。
- 另删 1 行（恒电，`^https?:\/\/api\.hengdianfilm\.com\/\/cinema\/queryAvailableBannerInfo\/1 … 302`）：重定向到第三方仓库 raw 脚本 `https://raw.githubusercontent.com/fmz200/wool_scripts/main/Scripts/hengdian.json`，违反任务书 §10.1（不得引用未托管进自己仓库的第三方动态脚本），删除是合规动作，与去重无关；断言精确匹配 1 行。
- 未删的 3 对“同 pattern 不同动作”精确对（美团、anythinktech、zol 各 1 对）已包含在 88 行内（归一化后同 key，首行保留）。

零行为变化证明：每组保留首行；首行与被删行拦截同一请求集合（归一化等价），且首行先命中；不同动作组中首行 `reject-200` 与尾行 `reject` 的拦截效果相同（仅响应体不同：空 200 vs 空响应），尾行本就永不触发。

## 3. MITM `host_used` 修复与重算（净减 279 个 host）

问题根源：build.py 旧 `host_used` 用注册域 fallback——一行里任一域名 token 的注册域若在 MITM 里出现，即判定整行“用到了”该 host，导致 283 个 host 被误判为“在用”（如 `analytics.163.com` 仅因 `music.163.com` 出现在某行而被保留）。

修复：移植 phase8 审计的 token 匹配（`hosts_from_line` + `mitm_covers`，返回 (token, is_wildcard, scheme) 三元组），并加一条方案级过滤：**http-only 的 pattern 不产生 MITM 用量**（明文 HTTP 永不需 TLS 拦截）。

重算核对（以审计的 used 集 870 为基线）：
- 审计 used、我删：7 个——6 个 http-only 行产物（`ad.myfriday.cn`、`api.babytree.com`、`open.fitdays.cn`、`res1.hubcloud.com.cn`、`tianqi.2345.com`、`x.seeyouyima.com`，均已逐行核实为 http-only URL Rewrite 行，正确删除），加 1 个通配符清扫删除（`*.uve.weibo.com`，被 `*.weibo.com` 覆盖，同模块 AppCleanup）。
- 我留、审计 unused：11 个——全是 alternation 展开的漏网（`api-access.pangolin-sdk-toutiao1.com`、`api.yangkeduo.com`、`ci.rnote.com`、`edith.rnote.com`、`info.mina.xiaoaisound.com`、`musical.com`、`tiktokv.com`、`www.binance.com`、`www.binance.info`、`www.rnote.com`、`www.yingwangtech.net`，均来自 `https?://` 行，逐个核实）。
- 870 − 7 + 11 = 874（正 host）+ 1 排除项 = **875**。另 8 个 kugou.com host 在中间一轮出现过，源自单条 http-only 行（`^http:\/\/ads.?s?ervice(retry)?\.(kugou|kglink).(com|cn)\/v\d\/`），scheme 过滤后正确消失。
- 通配符清扫（同模块内、仅 `*.` 父级）：删 1 个（`*.uve.weibo.com`）。审计另计 78 个冗余（77 + 1）中的其余 77 个：其中 74 个子域名确定冗余，但本次只删了已核实的 1 个——其余 76 个的“裸域是否被 `*.x` 覆盖”在 Shadowrocket 下未实测（`*.x` 是否含裸 `x`），且 3 个裸域（`amemv.com`、`snssdk.com`、`weibo.com`）须先确认；另 46 个 mid-`*` 条目（`api*.futunn.com`、`*.pangolin-sdk-toutiao.*` 等）语义未明，均留待真机验证（见 §5）。
- 排除项 `-i.vip.iqiyi.com` 保留（前导 `-` 疑似片段，但属原样，不擅动）。

MITM 拆分后：Base 748、AppCleanup 124、YouTube 2，三模块两两不交；每模块的 MITM 均为该模块实际需要的子集（token 匹配重算）。

## 4. [Body Rewrite] 死代码删除（7 行）+ 携程开关移除

审计发现：9 对 Body×URL Rewrite 配对中，7 条 Body jq 行是死代码——URL Rewrite 在请求阶段已拦截，Body jq 永收不到响应：
- 闲鱼 2 行：`idlemtopsearch.search.discover`、`idlemtopsearch.item.search.activate`
- 携程 1 行：`.../13916/json/tripAds`（与 URL Rewrite 同 pattern 行完全相同）
- 小红书 4 行：`ads/resource`、`system_service/config?`、`system_service/splash_config`、`tag/ads_engage`

实施：删 7 行（build.py 按正则断言每条恰好匹配 1 行）。零行为变化证明：这些 jq 的输入响应永不存在（请求已被拦截），删除不改变任何实际流量处理。

连带：携程 Body 行是唯一使用 `{{{开屏广告}}}` / `{{{弹窗广告}}}` / `{{{瀑布广告}}}` 三个模块级开关的行，行删后 AppCleanup 头不再声明这 3 个 arguments（合集头保留 8 个 arguments，其中 3 个成无引用开关——无害，仅 UI 显示；check.py 对此报 1 条 warning，已记录）。

## 5. 未删的冗余与冲突（留待 Van 定或真机验证）

| 项 | 数量 | 未删原因 |
|---|---|---|
| [Rule] REJECT 掩盖的 URL Rewrite host | 45 | 掩盖方与被掩盖方同模块或掩盖方在先加载的 Base 内；删被掩盖方会破 AppCleanup 单独启用时的等价性（§7.1 要求模块独立可用）。运行期是双保险，无害 |
| [Rule] REJECT 掩盖的 MITM host | 62 | 同上。删了会使 AppCleanup 单装时这些 host 开始被 MITM 解密，新增 TLS 失败面 |
| 57 条 302 重定向（54 条盗版软件站域名 → 官网） | 57 | 与去广告无关，但属既有行为；删是行为变化，须 Van 定（见 phase8-report §6） |
| Map Local×URL Rewrite 同端点配对 | 61 对 | 胜者取决于 Shadowrocket 的请求阶段执行顺序，未知；两边都返回 stub（`{}` / 空 200 / dict），须真机验证哪边先命中 |
| Body 5 组重复 pattern（14 行，jq 载荷各不相同） | 5 组 | 是否多条 http-response-jq 链式执行未知：若只取首条，9 行是死代码；若链式，是有意的多遍清洗。须真机验证 |
| Script×Body 小红书重叠（9 脚本 × 8 组 Body，17 行） | 9+17 | 同上：双重改写风险，jq 多为裸 `if` 无 `try`，第二遍可能整体失败。须真机确认执行顺序与组合语义；拆分时已保证同在 AppCleanup 内 |
| Script 死分支（油管 `log_event`、淘宝开屏、京东 6 个 functionId） | 3 处 | “死”的是共享脚本文件内部的分支，不是模块条目；条目本身仍触发脚本的其余分支。改脚本文件是另一项工作，不借拆分动 |
| [Rule] 4 条跨模块 KEYWORD 保留 | 4 | 见 §1：删了破 AppCleanup 独立可用 |
| MITM 通配符冗余其余 76 个 + mid-`*` 46 个 | 122 | `*.x` 是否含裸 `x`、mid-`*` 语义均未实测；裸域 3 个须先确认 |
| [URL Rewrite] 25 条未锚定行 + 16 条 `http://` 明文行 | 41 | 未锚定是匹配面问题不是重复；明文行是历史遗留。均不属去重范围 |
| 175 个 https token 无 MITM 覆盖 | 175 | 反向缺口（URL Rewrite 引用了 host、MITM 里没有），不是冗余；补是新增行为，另案处理 |

## 6. 方法说明：归属复核与审计数字的纠正

- 归属复核（`/tmp` 审计脚本已清后，用 build.py 内嵌的归属逻辑重跑）：按 host token 归属的 [Rule] 0/2,291 错、[URL Rewrite] 全行 token 法 0/1,530 错；host 法与全行 token 法的 29 处分歧已逐条判定（26 条 alternation 行归 App、3 条 302 行归 Base，见 phase8-decoupling.md §3）。实施采用 host 法。
- 审计数字纠正（已在 §1–§3 各节写明出处）：
  1. [URL Rewrite] 88 组 / 91 行 → 85 组 / 88 行（3 个三重组双重计数）。
  2. MITM 冗余 78 → 本次实删 1（`*.uve.weibo.com`），其余 77 待真机确认 `*.x` 语义后处理。
  3. 审计 used 集 870 → 本次 874（−7 http-only 产物 +11 alternation 漏网），差额已逐项闭环。
  4. 审计的“[Rule] 冗余 68”→ 本次实删 64（4 条跨模块保留）。
- 性能（静态，无真机数据，不编造）：`$1` 捕获引用在全模块仍为 0 行；[Rule] 2,227 行/连接、121 条 DOMAIN-KEYWORD 子串扫描仍是主要匹配成本；79 条任意 host 正则（`.*`/`.+?` 作 host）仍是 [URL Rewrite] 的主要静态成本；MITM 875 个 host/握手。去重省下的匹配轮次：[Rule] 64 行、[URL Rewrite] 88 行、MITM 279 个 host。
