# 第四阶段 · 阶段总报告（整合）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第四阶段（基础广告、HTTPDNS、广告平台及隐私过滤重构）——整合与落地
- 分支：`dev/v2-rebuild`（上一 commit `6622740`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §4 / §6.1 / §6.3 / §7 / §8 / §10 / §11 / §15 / §18
- 基线（整合前，已核实）：`Van-ADBlock.sgmodule` SHA256 `86077fce6e1c81f0f08cef12f10a5c5d388368b0ee8086ecdde937b7ea6f0e79`（worker 2 重建后），重跑 `build.py` 输出字节一致
- 整合后：`Van-ADBlock.sgmodule` SHA256 `e8e704730d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56`
- 真机验证：**尚待真机验证**（见 §4.4）。本报告所有“通过”均为静态/模拟验证，不得误读为真机验收。

## 0. 结论先行

- 三位 worker 的交付物已全部整合：worker 1 的配置迁移核查结论为通过（本次只做了它遗留的文档小修）；worker 2 的三项模块外科修复全部保留并复核通过；worker 3 的五项重构方案中，域名层 v2 与隐私删除 8 条已落地，HTTPDNS 4 vs 5 差异已仲裁，其余提案全部暂缓、只作 `Audit/` 留存。
- 本阶段实际改动全部经机械验证：域名层新增 616 条、删除 430 条（v2 口径）＋隐私删除 7 条新增（8 条中 1 条已在 v2 剔除集内）；每条删除均已验证零覆盖损失（除 4 条有意恢复的功能域），每条新增均已验证无重复、无冲突。
- `build.py` 跑 3 次输出字节一致；`check.py` 8 项全过、0 warning；去重、冲突、MITM 引用、worker 2 修复复核全部通过。
- 需 Van 定的事项共 12 项（§6），其中 1 项为 worker 2 的 ads.google.com 问题、7 项为 worker 3 总报告 §5 的剩余项（第 8 项本阶段已执行）、2 项为 worker 1 的配置遗留、2 项为其他遗留。

## 1. 三位 worker 工作汇总

### 1.1 Worker 1 — 配置迁移核查（`Audit/Reports/phase4-config-migration-2026-12-10.md`）

- 对象：`workspace/shadowrocket-config/scenes/在家.conf`（284 行）、`出门.conf`（285 行），对照底本 `workspace/user/files/-Mac.conf`（312 行）。
- 结论：**迁移完整，通过**。§5 三份 RULE-SET 与 §5.4 显式广告域名已整节删净；§4 开头 6 条广告域 REJECT 已删净；两文件剩余 REJECT 只有任务书允许的三类（Apple 遥测 2 条、Antigravity 遥测 1 条、YouTube QUIC 退 TCP 2 条 REJECT-NO-DROP）；归一化差分证明除已记录的场景差异与广告迁移外，两文件与底本的网络行为无任何改动。
- 遗留：未解决项 2 项（见 §6.3）＋失效注释 3 处＋设计说明笔误 1 处。失效注释与笔误由本阶段顺手清理（§2.1）；两项未决事项留待 Van 定。

### 1.2 Worker 2 — 模块外科修复（`Audit/phase4-module-fixes.md`）

三项全部完成，本阶段复核仍在生成文件中（§4.3）：

| # | 事项 | 做法 | 生成物变化 |
|---|---|---|---|
| 1 | 补 `ads.google.com` | `build.py` 新增 `PHASE4_RULE_ADDITIONS`（`DOMAIN,ads.google.com,REJECT`，最窄精确主机形式，与底本 §4 一字不差） | `[Rule]` 2111 → 2112 |
| 2 | 删 kelee.one 外部依赖 | `build.py` 新增 `MAPLOCAL_DROP_EXTERNAL`（剔除 data 含 kelee.one 的 Map Local）＋ `MITM_DROP_EXPLICIT = {'am.didistatic.com'}` | `[Map Local]` 112 → 111；MITM 1155 → 1154 |
| 3 | 去 Maasea Worker 重定向 | `sources/youtube.request.js` 重写（删 `Qe` 常量、`workerUrl` 参数、`case"redirect"` 分支、`xt()` 缓存命中分支及仅供重定向用的 `It`/`Ot`；改为空响应回退 `v1/player`） | `scripts/youtube.request.js` 44,024 B → 43,431 B；Node 模拟 harness 5 场景全过 |

- Worker 2 的遗留：是否继续拦截 `ads.google.com` 待 Van 定（anti-AD 把它列为例外，见 §6.1）；滴滴小桔充电页去广告暂缺（见 §6.4）；真机验证未做；`youtube.response.js` 仍未逐行审计。

### 1.3 Worker 3 — 基础过滤重构（`Audit/phase4-base-reconstruction.md` 及其 5 份分报告）

五项全部只出方案与输入文件、未改生成物；本阶段按 §2.2–§2.4 落地其中两项、仲裁一项、暂缓其余：

| # | 分报告 | 产出 | 本阶段处理 |
|---|---|---|---|
| 1 | 域名层重构（`reference/base-ad-domains-v2.txt`） | v2 基线 2,089 行：保留 1,472＋新增 617（B 328＋C 287＋D 2）；删除 430（404 冗余＋26 折叠）；被拒 530 条见 `reference/base-ad-domains-v2-rejected.tsv` | **已应用**（§2.2，含 1 处与 worker 2 冲突的纠正） |
| 2 | 开屏专项筛选（`Audit/phase4-splash-proposals.md`） | 11 个 App 逐项筛选；净新增提案仅 2 条（微博 W-1/W-2）；待验证 3 项；构建期清理 4 组；P1 决定清单 9 条 | **暂缓**，提案留存（§5.1） |
| 3 | 滴滴独立重写（`Audit/phase4-didi-rewrite.md`） | JS 脚本提案 `scripts/didi/didiAds.js`＋6 条 URL Rewrite 提案 U-1～U-6；5 条 jq 待 JS 验证生效后再删 | **暂缓**，提案留存（§5.2） |
| 4 | HTTPDNS 审计（`Audit/phase4-httpdns-audit.md`） | 63 条逐条审计：保留 57、不并入 5、待验证 1；另发现列表外 2 条待验证；维护方法（每季度复核） | **已仲裁**（§2.4）：保留 57、不并入 5、待验证 1＋列表外 2 保持现状 |
| 5 | 隐私过滤分类（`Audit/phase4-privacy-classification.md`） | 86 条逐条分类：保留 62、删除 8（误伤 4＋重复 4）、待验证 16 | **已应用删除 8 条**（§2.3）；16 条待验证保持现状 |

## 2. 本阶段实际改动

### 2.1 场景文档小修（worker 1 遗留，只改文字，不改任何规则）

| 位置 | 改前 | 改后 |
|---|---|---|
| `scenes/出门.conf` 第 20–21 行 | tun-excluded-routes 注释仍称排除 `192.0.2.0/25` 与 `192.0.2.128/25`（RFC 5737 示例占位），但该文件里这两个网段已被删 | 改写为“出门在外不排除家里网段……由第 1 节 `192.168.0.0/16,DIRECT` 通用接管；本行仅显式排除 EasyTier / Azure DERP 双云公网端点” |
| 两文件 §0 标题（第 38 行） | “优先于所有直连与广告拦截” | “优先于所有直连与分流规则”（文件内已无广告拦截规则） |
| 两文件 §6 标题（在家 167 行 / 出门 168 行） | “必须位于去广告之后” | 删去括号前提，改为“国内日常服务显式直连”（去广告已整节移除，位置约束的前提已不存在；不另编新的排序理由） |
| `scenes/设计说明.md` 3 处 | “38 条”（第 14、24、93 行） | “37 条”（实测底本 §5.4 为 37 条） |

- 验证：两文件去注释/空行后的有效行数与改前一致（在家 208 行、出门 210 行，与 worker 1 的归一化计数相符）；`出境.conf` md5 `f6cb412f6571d390dae569760190265c` 与 `-Mac.conf` md5 `266fc490c1cefa1af3955ed9b8f0de9d` 与改前完全一致，**均未动**。

### 2.2 域名层 v2 应用（走 `build.py` 显式增补/剔除模式，未改 `[Rule]` 装配主逻辑）

- 实现：`build.py` 新增 `_load_phase4_v2()`（读 `reference/base-ad-domains-v2.txt` 的 A/B/C/D 四节）＋ `PHASE4_V2_ADDITIONS`（616 行）＋剔除集（430 行，在增补之前算，避免把新增行也算进去）＋ `PHASE4_PRIVACY_DROPS`（见 §2.3）。adlite＋adultramax 合并、gap-fill 逻辑一字未动。
- 计数：v2 增补 617 → 实并 616；v2 剔除 431 → 实删 430（见下述纠正）；最终 `[Rule]` 2112 → 2298（v2 后）→ 2291（隐私删除后）；域名层（DOMAIN/DOMAIN-SUFFIX）1,903 → 2,082，净 +179。
- **与 v2 文件原文的 1 处偏差（有据纠正）**：v2 的 A 节不含 `DOMAIN,ads.google.com,REJECT`——v2 取的是 worker 2 补入该行之前的模块快照（当时 DOMAIN 计 453 行，实际补入后为 454 行；v2 总报告称“原模块 1,902 行、删除 430 行”即源于此，实际应为 1,903 行、431 行）。该行是 worker 2 按底本 `-Mac.conf` §4 口径、以最窄 DOMAIN 形式有意补入的，不得随 v2 删掉；故剔除集排除它。同时 C 节的 `DOMAIN-SUFFIX,ads.google.com,REJECT` 也不并入——SUFFIX 会把 `*.ads.google.com` 的后台子域一并拦截，超出 worker 2 的决定；DOMAIN 形式已覆盖该主机本身。纠正后域名层总数仍为 v2 声称的 2,089 行（隐私删除前），构成差 1 行：DOMAIN 形式留、SUFFIX 形式不进。
- 剔除集另含 1 条非 REJECT 行：`DOMAIN,sdkapp.uve.weibo.com,DIRECT`，被 `DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 覆盖，同动作、零行为变化，随 v2 删。
- 逐条验证（构建前独立脚本，见 §4.2）：
  - 431 条候选删除中，每条均被最终集里更宽的同动作规则覆盖（零覆盖损失）；唯一例外是 `DOMAIN,ads.google.com,REJECT`——它仅被新增的 SUFFIX 行覆盖，而 SUFFIX 行按上述纠正不并入，故保留 DOMAIN 行。
  - 617 条新增与现模块无重复（精确行比对 0 重叠）；0 条已被 A 节里更宽的 REJECT 后缀覆盖（均为真实增量）。
  - 0 条与 DIRECT/放行规则冲突（对 5 条非 REJECT 域名行：`uve.weibo.com` DIRECT 后缀、`ad.12306.cn` DIRECT、`dorangesource.alicdn.com` DIRECT、`app.tubemaxapp.com` PROXY、`bsbsb.top` PROXY；另核对 IP-CIDR DIRECT 行，无重叠）。
  - 0 条与隐私分类“正常功能配置”域重叠（`py/py2/gu.qlogo.cn`、`catalog.video.msn.com`、`metrics.apple.com`、`securemetrics.apple.com`）。
  - 0 条与 `[Script]` 触发 pattern 的域名重叠（从 24 条 Script 行提取的 pattern 主机逐一比对）。
  - 来源口径：B 节 anti-AD × AWAvenue 双重交叉验证（anti-AD 为 MIT，可并入；AWAvenue 为 GPL-3.0，仅作差集对照，不并入原文）；C 节 anti-AD 仅有（MIT）；D 节自有配置 `-Mac.conf` §2（MIT）。AWAvenue 缺口 9 条未并入（仅 1 条经自有配置验证后入 D 节），见 v2 文件文末缺口清单。

### 2.3 隐私删除 8 条（`Audit/phase4-privacy-classification.md` 建议）

| # | 规则 | 类别 | 删除前确认 | 覆盖核查（最终模块） |
|---|---|---|---|---|
| 1 | `DOMAIN-SUFFIX,py.qlogo.cn,REJECT` | 误伤功能域 | QQ 头像 CDN；“log”只是 `qlogo` 的子串，与日志无关；REJECT 会导致 QQ 头像加载失败。公开检索佐证：`qlogo.cn`（如 `q1.qlogo.cn`）为 QQ 头像下载/代理域名。VM 内 DNS 解析返回 198.18.192.x 代理段、无证明力，此条以主机名语义＋审计推理为准，已如实记录 | 有意不再覆盖（恢复功能） |
| 2 | `DOMAIN-SUFFIX,py2.qlogo.cn,REJECT` | 误伤功能域 | 同上 | 有意不再覆盖 |
| 3 | `DOMAIN-SUFFIX,gu.qlogo.cn,REJECT` | 误伤功能域 | 同上 | 有意不再覆盖 |
| 4 | `DOMAIN-SUFFIX,catalog.video.msn.com,REJECT` | 误伤功能域 | MSN 视频目录接口；“log”只是 `catalog` 的子串，与日志无关；REJECT 会导致视频目录加载失败 | 有意不再覆盖 |
| 5 | `DOMAIN,mobads-logs.baidu.com,REJECT` | 重复行 | 被 `DOMAIN-SUFFIX,mobads-logs.baidu.com` 完全覆盖 | 已在 v2 剔除集内，本处再删为 no-op |
| 6 | `DOMAIN,log-api.pangolin-sdk-toutiao.com,REJECT` | 重复行 | 被 `DOMAIN-KEYWORD,log-api.pangolin-sdk-toutiao.com` 完全覆盖（另有同名后缀行 `DOMAIN-SUFFIX,pangolin-sdk-toutiao.com` 覆盖） | 覆盖不变 |
| 7 | `DOMAIN,log-api.pangolin-sdk-toutiao-b.com,REJECT` | 重复行 | 被 `DOMAIN-KEYWORD,log-api.pangolin-sdk-toutiao-b.com` 完全覆盖 | 覆盖不变 |
| 8 | `DOMAIN,trace.qq.com,REJECT` | 重复行 | 被 `DOMAIN-KEYWORD,trace.qq.com` 完全覆盖（关键词行本身保留现状、待验证） | 覆盖不变 |

- 执行结果：8 条中 7 条为本次新增删除，1 条（第 5 条）已在 v2 剔除集内；删除后 8 条在最终模块中 0 残留；保留 62 条、待验证 16 条保持现状（见 §5.4）。
- 附带说明：4 条误伤功能域的删除是有意的覆盖移除（恢复 QQ 头像与 MSN 视频目录加载），不是零损失去重；其余 4 条重复行的删除零覆盖损失。

### 2.4 HTTPDNS 仲裁（4 vs 5 差异已查清，按审计结论执行）

- 差异：`build.log` 记 BlockHttpDNS gap-fill `covered=4`，worker 3 独立复核为 5 条候选（`dns.jd.com`、`httpdns.alicdn.com`、`httpdns.baidubce.com`、`180.76.76.200/32`、`203.107.1.0/24`）。
- 仲裁方法：用 `build.py` 同款覆盖逻辑（`_gap_is_covered`）对 gap-fill 前的合并规则集（adlite＋修剪后 adultramax，共 1,849 行）重算。
- 结论：**`build.log` 的 4 正确**。5 条候选中 4 条确实已被覆盖：`dns.jd.com`（adultramax 有逐字 `DOMAIN` 行）、`httpdns.alicdn.com`（逐字 `DOMAIN` 行）、`180.76.76.200/32`（逐字 `IP-CIDR` 行）、`203.107.1.0/24`（被 adultramax 第 2660 行 `IP-CIDR,203.107.1.1/24,REJECT,no-resolve` 覆盖——归一化后为同一 /24 网段，非逐字行，worker 3 的“逐字存在”说法于此条不成立）。第 5 条 `httpdns.baidubce.com` 作为 `DOMAIN-SUFFIX` 在 gap-fill 前**未被覆盖**——合并规则集里只有精确主机行 `DOMAIN,httpdns.baidubce.com,REJECT`，而后缀规则比精确主机行更宽，不能反向视为已覆盖；gap-fill 因此正确地补入了 `DOMAIN-SUFFIX,httpdns.baidubce.com,REJECT`（最终模块里两行并存；v2 重构随后删掉了冗余的 DOMAIN 行，只留后缀行，覆盖不变）。
- 执行：保留 57、不并入 5（网易 ×4、OPPO 推送 ×1，仍由 `DROP_REGDOMS` 跳过）、待验证 1（`httpdns.calorietech.com`）＋列表外 2 条（`httpdns.ocloud.oppomobile.com`、`httpdns.bcelive.com`）保持现状；5 条候选现均在最终模块中有覆盖。本阶段未新增、未删除任何 HTTPDNS 规则。

### 2.5 台账更新

- `Audit/coverage-matrix.json`：更新 10 个条目（基础/广告域名过滤、广告平台过滤、HTTPDNS、开屏广告、非必要广告追踪、YouTube、滴滴、隐私/广告归因、隐私/非必要设备标识与行为分析、隐私/非必要遥测）的 notes/auth；条目总数 52 不变，状态计数不变（无状态迁移：implemented 13、partial 10、not_supported_yet 22、abandoned_license 4、abandoned_security 2、failed 1）。
- `Audit/Sources.json`：38 条 → 40 条。新增 anti-AD 条目（`anti-ad-surge.txt`，pin commit `593d3d7ac36a5c386b24d4f3b88ca0598dc25b52`，SHA256 `263423a0abded3380c5abb0942021e6e065dc48d48b302081888c6765b2604b4`，MIT，2026-12-10 获取；并入 614 行）与 `reference/base-ad-domains-v2.txt` 条目（自有构建输入，SHA256 `11e579553408945d405429c0d5a4ca5097c7a6248ea8a79a7a6f1f85a61cb3c6`，MIT）；更新 `Van-ADBlock.sgmodule` 条目（SHA256、新计数、测试状态）；AWAvenue 条目补记 phase4 v2 B 节交叉验证角色。
- `THIRD_PARTY_NOTICES.md`：anti-AD 一节由“仅研究参考；无文件并入”改为已并入 614 行（含文件指纹与 `ads.google.com` 例外说明）；AWAvenue 一节补记 v2 B 节交叉验证；文首溯源条数 38 → 40。
- `build.log`：追加本次 phase4-v2 的构建输出（3 次运行日志一致）。

### 2.6 未改动项（禁区复核）

- `出境.conf`、`-Mac.conf` 未动（md5 与改前一致，见 §2.1）。
- `sources/youtube.response.js` 与 `scripts/youtube.response.js` 未动（SHA256 `f98483d5…` 不变）；`sources/ukix-xiaohongshu.js` 与 `scripts/xiaohongshu.js` 未动（SHA256 `8ebc2e29…` 不变；RuCu6 引用链留第五阶段）。
- 未动 main 分支、未 force push、未自动合并、未创建 PR（PR 在第十阶段）。
- 未向 Van 发消息。

## 3. 计数变化（重建前后，`Van-ADBlock.sgmodule`）

| 段 | 重建前 | 重建后 | 变化 |
|---|---|---|---|
| 总行数 | 3,873 | 4,052 | +179 |
| 文件大小 | 267,142 B | 275,073 B | +7,931 B |
| SHA256 | `86077fce…f0e79` | `e8e70473…64a56` | 见 §0 |
| [Rule] | 2,112 | 2,291 | +179（+616/−437） |
| 其中 DOMAIN/DOMAIN-SUFFIX | 1,903 | 2,082 | +179（+616/−437：v2 删 430＋隐私删 7） |
| 其中非域名行（KEYWORD/IP-CIDR/URL-REGEX/AND） | 209 | 209 | 0 |
| [URL Rewrite] | 1,535 | 1,535 | 0 |
| [Header Rewrite] | 1 | 1 | 0 |
| [Body Rewrite] | 57 | 57 | 0 |
| [Script] | 24 | 24 | 0 |
| [Map Local] | 111 | 111 | 0 |
| MITM host | 1,154（含 1 排除项） | 1,154（含 1 排除项） | 0 |

- [Rule] 变化分解：2112 − 430（v2 剔除）＋ 616（v2 增补）− 7（隐私新增删除）＝ 2291；其中 v2 剔除 430 ＝ worker 3 的 431 条候选减去保留的 `DOMAIN,ads.google.com` 1 条；隐私删除 8 条中 1 条已在 v2 剔除集内。
- 除 [Rule] 外各段与重建前字节一致（逐段比对通过）；MITM 行与重建前一致。

## 4. 测试结果

### 4.1 构建确定性

- `python3 build.py` 跑 3 次，三次输出字节一致（SHA256 均为 `e8e704730d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56`）；构建日志 3 次一致。
- 构建日志关键行：`[gapfill] [Rule] merged after gap-fill=2111 (+262 new)`（与重建前一致）；`[phase4] explicit additions: +1 -> [Rule]=2112`；`[phase4-v2] input file: keep(A)=1472 add(B+C+D raw)=617 excluded ads.google.com SUFFIX=1 -> additions=616`；`[phase4-v2] drops=430`；`[phase4-v2] [Rule]=2298 after v2 apply`；`[phase4-privacy] dropped=7 of 8 listed (1 already gone via v2 drops) -> [Rule]=2291`。

### 4.2 去重与覆盖验证（构建后独立脚本复核，非构建日志自述）

- 去重：[Rule]、[URL Rewrite]、[Header Rewrite]、[Body Rewrite]、[Script]、[Map Local]、[MITM] 各段内重复行均为 0。
- 最终 DOMAIN/DOMAIN-SUFFIX 集合与预期集合逐行相等：预期＝A（1,472）＋v2 增补（616）＋`DOMAIN,ads.google.com`（1）− 隐私删除（7）＝ 2,082；实际 2,082，差集双向为空；616 条增补全部在最终模块中，8 条隐私删除行 0 残留。
- 删除覆盖：437 条删除行中，433 条被最终模块里更宽的同动作规则覆盖（后缀覆盖，或 `DOMAIN-KEYWORD` 行覆盖：`log-api.pangolin-sdk-toutiao-b.com` 与 `trace.qq.com` 两条）；其余 4 条为 §2.3 的有意恢复功能域（`py/py2/gu.qlogo.cn`、`catalog.video.msn.com`），删除后不再覆盖，属预期行为。
- 新增冗余：616 条增补中 0 条已被最终模块里更宽的规则覆盖（均为真实增量）。
- 非域名 [Rule] 行 209 条与重建前逐行一致。

### 4.3 冲突检查与 worker 2 修复复核

- 精确冲突：同主机 `DIRECT`/`REJECT` 冲突 0；同主机 `PROXY`/`REJECT` 冲突 0；白名单/黑名单冲突 0（5 条非 REJECT 域名行：`uve.weibo.com` DIRECT 后缀、`ad.12306.cn` DIRECT、`dorangesource.alicdn.com` DIRECT、`app.tubemaxapp.com` PROXY、`bsbsb.top` PROXY，均与新增无重叠）。
- MITM：1,154 host 全部仍被引用（`check.py` §7 用量检查通过，0 warning）；MITM 行与重建前一致。
- Worker 2 三项修复仍在生成文件中：`DOMAIN,ads.google.com,REJECT` 在（第 1684 行，1 次；`DOMAIN-SUFFIX,ads.google.com` 0 次）；`kelee` 0 次；`am.didistatic` 0 次；`workers.dev` 0 次；`maasea` 0 次；`pt-starimg.didistatic.com` 仍在 MITM 与 [URL Rewrite]，未受影响。
- `python3 check.py`：**8 项全过，0 warning**（头部字段、段顺序、script-path 指向自有仓库且文件存在、脚本与 sources 字节一致、arguments 占位符已定义、脚本名唯一、MITM 含 `%APPEND%` 且银行/支付/微信安全域干净且每 host 至少被一条规则引用、无上游残留 script-path）。

### 4.4 真机验证：尚待真机验证

- 未做真机验证：无 iPhone/iPad/Mac 真机验收（模块加载、MITM、开屏/内置广告过滤、YouTube 播放、登录/支付、NAS/Tailscale、场景切换、电池/发热均未实测）。不得将本报告的静态通过误读为真机验收。
- `youtube.request.js` 的 no-worker 路线只有 Node 模拟 harness（worker 2，5 场景）为证，真机上经 `v1/player` 回退后播放与去广告是否完整须实测。
- `ads.google.com` 的 REJECT 是否误伤 Google Ads 后台正常使用，须真机确认（见 §6.1）。
- 4 条误伤功能域删除后 QQ 头像与 MSN 视频目录是否恢复加载，须真机确认。

## 5. 暂缓项及原因（只作 `Audit/` 提案留存，未并入模块）

| # | 事项 | 提案文件 | 暂缓原因 |
|---|---|---|---|
| 1 | 滴滴独立重写（JS `scripts/didi/didiAds.js`＋U-1～U-6） | `Audit/phase4-didi-rewrite.md` | Van 的 4 个设计问题未定（§6.2 第 1–4 项）；U-3～U-6 须抓包验证返回 `{}` 后功能正常；5 条 jq 须“先立后破”（JS 验证生效后再删） |
| 2 | 开屏 W-1/W-2（微博 Rule） | `Audit/phase4-splash-proposals.md` | 须抓包验证：W-1 的正则同时覆盖 `push/active` 与 `client/addlog_batch`，须确认拦截后推送不受影响，否则拆分为仅 `ad/preload`；W-2 须保证排在 `DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 之前 |
| 3 | §5.4 的 9 条已修剪 App 专属域（优酷 ×3、爱奇艺 ×3、喜马拉雅 ×2、`stats.chinaz.com`） | `Audit/phase4-splash-proposals.md` §4 | P1 决定：取决于是否覆盖这三家 App；本次不悄悄加回 |
| 4 | 隐私 16 条待验证 | `Audit/phase4-privacy-classification.md` §4.4 | 归属或用途无法从公开资料确认，须厂商文档或抓包核实；不猜、不删，保持现状 |
| 5 | HTTPDNS 待验证项（`httpdns.calorietech.com`＋列表外 `httpdns.ocloud.oppomobile.com`、`httpdns.bcelive.com`） | `Audit/phase4-httpdns-audit.md` §2–§3 | 归属/用途未核实；OPPO 系在 `DROP_REGDOMS` 内，拦截可能影响推送；保持现状，待核实后复议 |
| 6 | 构建期清理 4 组（京东 `routerAppSplash` 完全重复 2 条；拼多多/滴滴同一端点 `- reject` 与 `- reject-200` 并存；闲鱼 `splash.ads` 近重复 2 条） | `Audit/phase4-splash-proposals.md` §3 | 不在本阶段授权的应用清单内（步骤 2–4 只含域名层 v2、隐私 8 条、HTTPDNS 仲裁）；`reject` 与 `reject-200` 的动作语义差异须实测后统一，留待 P5 构建时处理 |
| 7 | AWAvenue 缺口剩余 9 条 | `reference/base-ad-domains-v2.txt` 文末缺口清单 | 无 MIT/公开来源独立验证，不并入；将来有佐证可复议 |
| 8 | anti-AD 未进入复核的 100,811 条 | `Audit/phase4-base-reconstruction.md` §1.1 | 与 11 个 App 及通用广告 SDK 无关或未经复核；§8.7 规模控制，禁止整库并入 |
| 9 | 携程开屏规则来源 CtripAdBlock（LOWERTOP，无许可证）未审计 | `Audit/phase4-splash-proposals.md` §1.10 | 该来源的实际贡献与开屏覆盖情况未在本阶段核查；携程开屏缺口须抓包自研或另行审计 |

## 6. 需 Van 定的事项清单

### 6.1 Worker 2：ads.google.com 是否继续拦截

- 背景：anti-AD 把 `ads.google.com` 列为例外（`@@||ads.google.com^`），理由是该域是 Google Ads 广告主后台入口而非广告投放端点。本阶段仍按底本配置口径以最窄 `DOMAIN,ads.google.com,REJECT` 补入（任务书 §12 迁移要求模块接手 §4 广告域，配置与模块须一致）。
- 请定：继续拦截（保持现状），还是跟随 anti-AD 放行（删 `build.py` 的 `PHASE4_RULE_ADDITIONS` 里这一条即可，无其他连带改动；另注意 C 节的 `DOMAIN-SUFFIX,ads.google.com` 本阶段已排除在外，放行时无需再动它）。

### 6.2 Worker 3 总报告 §5 的 8 项（第 8 项本阶段已执行，其余 7 项待定）

1. **滴滴导航是否保留 `carmate`**（车主服务入口）：fmz200 留 3 项，DiDiClean 留 4 项；提案暂按 3 项（Van 为乘客身份）。
2. **滴滴钱包卡 bottom_items 保留清单**：fmz200「省钱套餐＋天天神券」vs DiDiClean「省钱套餐＋出行里程」；提案取并集 3 项（少删多留）。若 Van 明确不要其中某项，收紧为 2 项。
3. **滴滴 `/common/v5` 小程序过滤是否纳入**：仅 fmz200 有，DiDiClean 无，宿主域名待抓包确认；若 Van 不用滴滴微信小程序，可直接纳入；若用，须验证。
4. **滴滴 U-3～U-6（货运网关、首页快/慢配、动态配置）是否采纳**：须抓包验证返回 `{}` 后功能正常，否则放弃。
5. **微博 W-1 是否采纳**：其正则同时覆盖 `push/active` 与 `client/addlog_batch`，须确认拦截后推送不受影响，否则拆分为仅 `ad/preload`。
6. **§5.4 的 9 条已修剪 App 专属域（优酷/爱奇艺/喜马拉雅＋`stats.chinaz.com`）是否补回**：取决于 P1 是否覆盖这三家 App。
7. **隐私分类中 Apple 遥测 2 条（`metrics.apple.com`、`securemetrics.apple.com`）的保留**：本次建议保留（非广告、拦截不影响功能）；若 Van 倾向放行 Apple 遥测，改为删除。
8. **隐私误伤 4 条（QQ 头像 CDN ×3、MSN 视频目录 ×1）的删除**：**本阶段已执行**（§2.3；删除后 QQ 头像与 MSN 视频目录应恢复加载，待真机确认）。如 Van 认为不应删，可回滚这 4 行（其余 4 条重复行的删除与此无关）。

### 6.3 Worker 1：配置遗留 2 项

1. **`e.crashlytics.com`（两场景文件 skip-proxy 第 19 行，仍在）**：它是 Crashlytics 崩溃上报/遥测端点，不是广告域名；skip-proxy 是“直连绕过代理”，不是 REJECT 拦截；其同类上报域名 `crashlyticsreports-pa.googleapis.com` 的 REJECT 规则已按 §4 删掉，两者现处理不一致。请定：保留直连、改走代理、或交模块拦截；定夺前保持现状。
2. **`play.googleapis.com` REJECT 的定性与 iOS 保留问题**：本次按 Antigravity 遥测（Mac 专属）保留；但 §12 提示“不能简单视为专用遥测域名”，且底本注释“仅电脑端”而底本三设备通用——iPhone/iPad 上是否保留未定。请定。

### 6.4 其他遗留

1. **滴滴小桔充电页去广告暂缺**（worker 2）：kelee.one 脚本拿不到也不可转载，该页净化只能日后独立重写。是否立项重写、优先级如何，由 Van 定。
2. **真机验证**（见 §4.4）：模块加载、MITM、开屏/内置广告、YouTube 播放与去广告、登录/支付、NAS/Tailscale、场景切换、电池/发热均须 Van 或测试机实测。
3. **`youtube.response.js` 仍未逐行审计**（132 KB 压缩 bundle；worker 2 按任务红线未读未改）：行为审计留给后续阶段。

## 7. 已知问题与注意事项

1. **`metrics.icloud.com` / `metrics-config.icloud.com` 现为配置与模块双处 REJECT**：两域经 v2 D 节迁入模块（`DOMAIN,REJECT`），配置侧（两场景文件第 89–90 行）同动作保留，两处一致、无冲突；属有意的双层拦截（配置侧为 Apple 遥测保留项），不是误配。如日后决定放行，两处须同步删。
2. **v2 基线计数偏差已纠正**：worker 3 的“原模块 1,902 行、删除 430 行”取的是 worker 2 补入 `ads.google.com` 之前的快照；实际为 1,903 行、431 条候选删除。本阶段以实测为准纠正（保留 DOMAIN 行、不并入 SUFFIX 行），总数仍与 v2 声称的 2,089 行一致（隐私删除前）。
3. **隐私 4 条功能域的确认限度**：`qlogo.cn` 为 QQ 头像 CDN 有公开检索佐证；`catalog.video.msn.com` 为视频目录接口以主机名语义＋审计推理为准。VM 内 DNS 解析返回 198.18.192.x 代理段、无证明力，已如实记录，未据此下结论。
4. **HTTPDNS 快照时效**：上游 blackmatrix7 已归档停更（快照 2025-06-06）；41 条 IP-CIDR 行须按 `Audit/phase4-httpdns-audit.md` §4 每季度复核（域名重解析、IP 归属＋443 探测），IP 轮换即剔除/替换。
5. **AWAvenue 仍为 GPL-3.0、仅对照**：v2 B 节 328 行以 anti-AD（MIT）的收录为准并入，AWAvenue 文本未并入；`reference/AWAvenue.list` 本身不进生产模块。

## 8. 改动文件清单

| 文件 | 改动 |
|---|---|
| `build.py` | 新增 phase4-v2 显式增补/剔除逻辑（`_load_phase4_v2`、`PHASE4_V2_ADDITIONS` 616 行、`PHASE4_V2_DROP_ADS_SUFFIX`、`PHASE4_V2_KEEP_ADS_DOMAIN`、剔除集 430 行）与 `PHASE4_PRIVACY_DROPS`（8 条）；未改 `[Rule]` 装配主逻辑 |
| `Van-ADBlock.sgmodule` | build.py 重建产物（§3） |
| `build.log` | 追加本次 phase4-v2 构建输出 |
| `Audit/Sources.json` | 38 → 40 条（新增 anti-AD 与 base-ad-domains-v2 条目；更新模块与 AWAvenue 条目） |
| `Audit/coverage-matrix.json` | 更新 10 个条目；总数 52、状态计数不变 |
| `THIRD_PARTY_NOTICES.md` | anti-AD 一节改为已并入 614 行；AWAvenue 一节补记 v2 B 节交叉验证；溯源条数 38 → 40 |
| `Audit/Reports/phase4-report-2026-12-10.md` | 本文件 |
| `workspace/shadowrocket-config/scenes/在家.conf` | 仅 3 处注释/标题文字（§0、§6、设计说明无关）；有效规则 0 改动 |
| `workspace/shadowrocket-config/scenes/出门.conf` | 仅 4 处注释/标题文字（tun-excluded-routes 注释、§0、§6）；有效规则 0 改动 |
| `workspace/shadowrocket-config/scenes/设计说明.md` | 3 处“38 条”→“37 条” |
| 未动 | `出境.conf`、`-Mac.conf`、`sources/youtube.response.js`、`scripts/youtube.response.js`、`sources/ukix-xiaohongshu.js`、`scripts/xiaohongshu.js`、main 分支 |

## 9. 推送与回滚

- 推送：本阶段改动作为一个有意义的 commit 推到 `dev/v2-rebuild` 分支（上一 commit `6622740`，推送前 head 已核实为 `6622740a19b50320a09def400b12f88535efe49c`，与同步记录一致；远端模块仍为 worker 2 之前的基线——`kelee.one` Map Local 仍在、`DOMAIN,ads.google.com,REJECT` 仍无，属预期基线，无他人新写入）。本次推送的 commit SHA：`c378df3c42a746206561a73ddd61092c05ad838f`（读回核实：分支 head 已为该 commit，模块与 Sources.json 的 git blob SHA 与本地逐字节一致）。
- 推送范围（13 个文件）：`Van-ADBlock.sgmodule`、`Audit/Sources.json`、`Audit/coverage-matrix.json`、`THIRD_PARTY_NOTICES.md`、`scripts/youtube.request.js`、`Audit/phase4-module-fixes.md`、`Audit/phase4-base-reconstruction.md`、`Audit/phase4-splash-proposals.md`、`Audit/phase4-didi-rewrite.md`、`Audit/phase4-httpdns-audit.md`、`Audit/phase4-privacy-classification.md`、`Audit/Reports/phase4-config-migration-2026-12-10.md`、`Audit/Reports/phase4-report-2026-12-10.md`。
- 未推送（本地留存）：`build.py`、`check.py`、`sources/`（含 `sources/youtube.request.js`；仓库内以 `scripts/` 为 JS 跟踪副本，`check.py` 校验两者字节一致）、`reference/`（含 `base-ad-domains-v2.txt` 与 `base-ad-domains-v2-rejected.tsv`）、`build.log`、`mitm-dropped.txt`、`scenes/` 场景文件（`在家.conf`、`出门.conf`、`设计说明.md`）。原因：上述文件/目录从未进入本仓库（远端 `dev/v2-rebuild` 根目录无 `build.py`、`check.py`、`sources/`、`reference/`、`build.log`、`mitm-dropped.txt`、`scenes/`），其仓库归属未经核实；前三个阶段亦只推送了模块、审计报告、台账与 `scripts/`，未推送构建管线与参考列表。是否把构建管线与参考列表纳入仓库（使仓库自包含、可复现）是待后续阶段决定的事项，不是本次整合擅自扩大的范围。`scenes/` 场景文件不在 `sr-moudules` 仓库内，另行安置。
- 推送后读回核实（`list_commits` / `get_file_contents`）。

## 10. 协作口径：云端与 Mac 侧两边怎么写（Van 2026-12-10 11:37 定）

- 同一个仓库、两种写法：本地 Mac 的 agent 也参与 `sr-moudules`，到 Mac 上 pull 下来、远程走同一个 GitHub 仓库协作。分工是：**云端这边（第四阶段整合）在 `dev/v2-rebuild` 上直接写**；**Mac 侧从 `dev/v2-rebuild` 另开自己的分支、走 PR 给 Van 审**，不直接动 main、不直接推 `dev/v2-rebuild`。
- 约束两边一样：不 force push、不改历史、不发未经审核版本、不建境外 `.conf`。
- 推送纪律：同一个分支上现在有了第二个写手，push 前必须先查 HEAD（用 connector 查 `dev/v2-rebuild` 当前 HEAD）。若 HEAD 已不是推送前核实的基线（即对方已推了东西），不要强行覆盖：先把远端新状态拉下来核对、把自己的改动合到最新基线上再推；合并不了或有冲突解决不了的，停下来汇报，不要 force push、不要重写历史。
- 本次执行情况：阶段改动推送（`c378df3c`）前 HEAD 核实为 `6622740`，与基线一致，未发现 Mac 侧写入；本段为协作变化同步后增补，随后以单独 commit 推送（SHA 见同步记录）。
- 回滚：任一改动均可单点回滚——删 `PHASE4_V2_ADDITIONS` 的对应行即撤增补；删剔除集即恢复被删规则；4 条隐私功能域的删除可单独回滚（见 §6.2 第 8 项）；场景文件改动仅为注释文字，不影响行为。上一版模块 SHA256 `86077fce6e1c81f0f08cef12f10a5c5d388368b0ee8086ecdde937b7ea6f0e79`（重建前备份存 `/tmp/Van-ADBlock-pre-phase4v2.sgmodule`，仅供本次对照）。
