# 第十阶段 · 计数口径固定（Counting Definitions）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第十阶段（安全审计）附属文档；生产模块零改动
- 基线：合集 `Van-ADBlock.sgmodule` 3,887 行 / 258,395 B，SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`（与第九阶段基线一致，审计期间未变）
- 目的：把第八、九阶段并存的多个出入数字固定为**一种 canonical 定义 + 一个 canonical 数字**，其余数字注明口径差异的来源。本文件所有数字均可在本机用注明的命令/脚本重算。
- 复核脚本：`Audit/phase10-work/phase10-verify-mask.py`（`phase9-verify-mask.py` 的逐字副本，仅改输出路径）、`Audit/phase10-work/phase10-mitm.py`（`phase9-mitm.py` 的逐字副本，输出改到 `phase10-work/phase10-mitm.json`）、`Audit/phase10-work/phase10-audit.py`（本次审计主脚本）、输出见 `Audit/phase10-work/phase10-verify-mask.out`、`phase10-mitm.out`。

## 0. 通用规则

- 计数对象一律是**合集 `Van-ADBlock.sgmodule` 的当前文件**，除非注明按拆分模块计。
- “行”指非注释、非空的规则行；段头、注释、空行不计。
- 域名比较一律小写；`\.` 先还原为 `.`，`\/` 还原为 `/`。
- 本文件引用的第九阶段数字均出自 `Audit/Reports/phase9-report-2026-12-10.md` §5 与 `Audit/phase9-degradation.md` §5；第八阶段数字出自 `Audit/phase8-dedup.md` §5。

## 1. 302 总数：canonical 56

- **定义**：`[URL Rewrite]` 段内动作字段恰为 `302` 的行数（行尾 ` 302`）。
- **实测**：
  - 合集 56 行；Base 54 行；AppCleanup 2 行；YouTube 0 行。
  - 命令：`grep -c " 302$" Van-ADBlock.sgmodule`（合集）→ 56；分模块同法。
- **目标去重**：56 行对应 54 个不同目标 URL（`https://www.sothink.com/product/logo-design-software/` 与 `https://www.coreldraw.com/cn/` 各出现 2 次）。
- **与第八阶段 57 的出入**：57 是**去重前**的数，含已删除的恒电行（`api.hengdianfilm.com … 302`，重定向到第三方仓库 raw 脚本 `https://raw.githubusercontent.com/fmz200/wool_scripts/main/Scripts/hengdian.json`，第八阶段按任务书 §10.1 删除，与去重无关）。57 − 1（恒电）= 56。
- **与“54 条盗版站”的出入**：dedup §5 称“57 条 302（54 条盗版软件站域名 → 官网）”。实测 Base 的 54 行 = **53 条盗版软件站 + 1 条 `translate.google.cn → https://translate.google.com`**。即 dedup 把 translate.google.cn 也算进了“盗版站”。正确表述：56 = 53（盗版站 → 官网）+ 1（translate.google.cn → translate.google.com）+ 2（AppCleanup 内淘宝 `taobao.com/`、京东 `www.jd.com/` 各 1 条）。
- **目标性质**：全部 54 个目标均为各软件/服务官网首页或产品页，无第三方脚本、无 raw.githubusercontent 目标（核查命令：对 302 行取倒数第二字段去重，见 `phase10-audit.py` 输出逻辑；人工抽查全部目标域名）。

## 2. MITM 被 [Rule] REJECT 掩盖数：canonical 78（worker 1 定义）

- **Canonical 定义（worker 1，`phase9-mitm.py` / 本次 `phase10-mitm.py`）**：MITM host（排除前导 `-` 的排除项）被掩盖，当且仅当存在一条同模块 `[Rule]` 行，动作 `REJECT`、类型 `DOMAIN`（host 与值精确相等）或 `DOMAIN-SUFFIX`（host == 值，或 host 以 `.` + 值结尾）；含 `*` 的 MITM host 按“通配符整体落入”判定：去 `*.` 后的基底 == 值或以 `.` + 值结尾。`DOMAIN-KEYWORD`、`URL-REGEX`、`AND`、`IP-CIDR` **不参与**判定。
- **实测（canonical）**：合集 **78**；分模块 Base 57、AppCleanup 21、YouTube 0（57 + 21 = 78，合集直接算亦为 78，一致）。
  - 命令：`python3 Audit/phase10-work/phase10-mitm.py`（输出 `phase10-mitm.out`；`== Collection … masked_by_REJECT=78`）。
- **其余数字的口径来源**：
  | 数字 | 来源 | 口径 | 与 canonical 的关系 |
  |---|---|---|---|
  | 62 | 第八阶段 dedup §5 | 方法未留档，审计底稿已失（/tmp 脚本已清） | **无法还原**，作废；不得再引用 |
  | 82–83 | 第九阶段 worker 3 报告（`phase9-verify-mask.py` 字面后缀口径） | 对 MITM host 去 `*` 后取**每一个字面候选段**（含两段式后缀）逐一判定，并计入 `DOMAIN-KEYWORD` 覆盖；82 为字面后缀口径，83 为按覆盖类型分（SUFFIX 61 / DOMAIN 19 / KEYWORD-only 3）的合计，差 1 源于 mid-`*` host 的候选集取法不同 | 比 canonical 多 4–5：多出的主要是 KEYWORD-only 覆盖的 3 个 + 字面后缀近似多算的 1–2 个（含 `*.pangolin-sdk-toutiao.*` 这类尾部通配 host） |
  | 95 | 第九阶段 worker 3 复核脚本 `phase9-verify.py` | **最宽口径**：把全部 2,137 条 REJECT 行的值（不分 DOMAIN/SUFFIX/KEYWORD/URL-REGEX/AND）混成一个集合，对 MITM host 去 `*`、去首尾 `.` 后判定 `h == d 或 h 以 .d 结尾 或 d 是 h 的子串`（子串匹配） | 本次重跑 `python3 Audit/phase9-verify.py` 复现 95（§5 输出 `MITM host 被 REJECT 掩盖: 95`）。因含子串匹配与类型混淆，**不采用**，仅作“宽口径上限”备查 |
- **结论**：今后只用 canonical 78（DOMAIN/SUFFIX 精确语义）。82/95 分别是“字面后缀近似”与“子串宽口径”的产物，62 已不可考。

## 3. Map Local × URL Rewrite 配对数：canonical 20 个共享端点 / 26 对（严格端点口径）

- **Canonical 定义（严格端点口径）**：端点 =（还原转义后的字面 host，**含端口变体原文**）+（路径字面头部，即路径从 `/` 起到第一个正则元字符 `( ) [ ] { } * + ? | $ \` 为止的 literal 前缀；`?` 亦截断）。一对 = 一条 Map Local 行与一条 URL Rewrite 行共享同一端点；同一端点的配对数 = 该端点 Map Local 行数 × URL Rewrite 行数；跨端点不配对。
- **实测（canonical）**：共享端点 **20 个**，配对 **26 对**。
  - 分布（端点：ML 行 × UR 行 = 对）：淘宝 `acs.m.taobao.com` 10 个端点各 1×1 = 10；京东 `api.m.jd.com/client.action` 1×6 = 6；拼多多 `api.pinduoduo.com/api/aquarius/hungary/global/homepage` 1×1 = 1；滴滴代驾 `daijia.kuaidadi.com/gateway` 1×1 = 1；小桔 `as.xiaojukeji.com/ep/as/conf` 1×1 = 1；`guide-acs.m.taobao.com/gw/mtop.taobao.` 1×1 = 1；美团 `mall.meituan.com` 2 个端点各 1×1 = 2；小桔 `res.xiaojukeji.com/resapi/activity/mget` 2×1 = 2；抖音 `webcast-open.douyin.com/webcast/openapi/feed/` 1×1 = 1；微博 `weibointl.api.weibo.cn/portal.php` 1×1 = 1。合计 10+6+1+1+1+1+2+2+1+1 = 26。
  - 其余 91 条 Map Local 行的端点在 URL Rewrite 中无对应行（98/111 行的 host 在 URL Rewrite 中出现过，但端点级不配对）。
  - 代驾网关 1 对在 Base 内，其余在 AppCleanup 内；**跨模块配对 0 对**。
- **第九阶段 29 对未复现**：本次用同一严格定义重算得 26，不是 29。最接近的解释是**代驾网关端口变体归一化**：Map Local 有 5 条代驾行（1 条裸 host `daijia.kuaidadi.com` + 4 条 `daijia.kuaidadi.com(:443)?`），若把 `(:443)?` 归一化掉，代驾一端即为 5×1 = 5 对（+4），总数变为 30——仍与 29 差 1。剩余 1 对的差额未定位（可能为某端点路径头部切分边缘或重复行计数差异，第九阶段底稿已失）。**如实结论：29 未复现；canonical 采用本次实测的 20 端点 / 26 对**；若后续采用“端口归一化”口径，应记为 20 端点 / 30 对并注明定义变更，不得再称 29。
- **宽松口径备查**：同注册域 + 同路径字面头部：21 键 / 30 对（第九阶段数，本次未重算）；host 级组合数 1,092 对（无路径约束，仅 host 相同即配对，过于宽松，不采用）。

## 4. https token 无 MITM 覆盖数：canonical 164（usage token 993）

- **定义**：对合集全部非 MITM 段的行，用 build.py/check.py 的 `_hosts_from_line` 提取 `https` scheme 的 host token（去重 993 个），再用 `_mitm_covers` 判定是否被任一 MITM host 覆盖；无覆盖者计 164。
- **实测**：`python3 Audit/phase10-work/phase10-verify-mask.py`（输出 `phase10-verify-mask.out` §6b）：`https usage token 总数: 993；无 MITM 覆盖: 164`。与第九阶段一致（164 复现通过）。
- **噪声说明**（164 中含提取伪影，非全部为真实缺口）：
  - IP/日期型假 token：`9.29.29`（源自 `IP-CIDR,119.29.29.98/31`，提取器把 CIDR 当 URL host 切出）、`4.70.194.16`（同类 IP 片段）、`26.08.29`（源自 URL Rewrite 行 `^https?:\/\/2026.08.29\/c415\/v2.0.648`，日期型 host 是模式文本而非真实域名）。此类约 3–12 个（含 `papi.51job`、`pid.51job`、`xdcs-collector.xima` 等 alternation/正则截断产生的残缺 token）。
  - 真实无覆盖 host：其余大部分为真实业务 host，其中含银行/支付类广告端点（如 `yunbusiness.ccb.com`、`nipro.95504.net`、`chuan.95504.net`、`mbank.js96008.com`、`ife.jf365.boc.cn`）——**这是期望状态**：这些 host 不在 MITM 内，相关 URL Rewrite 行对 https 流量实际不生效（见安全审计报告 §6 M2），属于“死规则”而非泄露。
- **与第八阶段 175 的出入**：175 未复现。双方口径均含上述噪声；175 的审计底稿已失，无法逐项比对。canonical 采用本次实测的 164。
- **处置含义**：164 是“反向缺口”（规则引用了 host、MITM 里没有），补 MITM 是**新增解密面**，须逐项审批，不得批量补。

## 5. mid-`*` 数：canonical 32（报告口径）；复核脚本口径 27

- **两个定义（均以合集 MITM 875 个条目为全集）**：
  - **报告口径（canonical，32）**：`*` 出现在除首字符外的任意位置，或首字符为 `*` 但其后不跟 `.`。即 `'*' in h[1:] or (h.startswith('*') and not h.startswith('*.'))`。来源：`phase9-verify-mask.py`。
  - **复核脚本口径（27）**：`*` 出现在除首尾字符外的位置，或首字符为 `*` 但其后不跟 `.`。即 `'*' in h[1:-1] or (h.startswith('*') and not h.startswith('*.'))`。来源：`phase9-verify.py` 第 202 行。
- **差额 5 个（恰为尾部带 `*` 的条目，`[1:-1]` 切片把末尾 `*` 排除在外）**：
  - `*.api.weibo.*`、`*.feidee.*`、`*.pangolin-sdk-toutiao.*`、`103.41.167.*`、`api.weibo.*`
  - 验证：本次直接重算两定义得 32 与 27，差集恰为上述 5 条（`phase10-audit.py` 逻辑复核）。
- **结论**：canonical 采用 **32**（报告口径：任何非标准 `*.` 前缀的 `*` 都算 mid-`*`，含尾部通配）。27 仅在引用 `phase9-verify.py` 输出时注明口径。mid-`*` 的 Shadowrocket 语义（是否含裸域、尾部 `.*` 匹配范围）仍须真机验证，本文件只固定计数口径，不定语义。

## 6. [Rule] REJECT 掩盖 URL Rewrite host 数：token 101 / 行 128 / 精确域名 72（三种口径并存，全部复现）

- **共同基础**：掩盖判定 = `rule_covers_host`（DOMAIN 精确相等；DOMAIN-SUFFIX：host == 值或以 `.` + 值结尾；DOMAIN-KEYWORD：值为 host 的子串）。URL-REGEX / AND 行不参与（无法做集合包含判定），IP-CIDR 不参与。
- **口径 A — token 101（canonical，去重 host token 数）**：
  - 定义：用 `_hosts_from_line` 从合集 URL Rewrite 行提取去重 host token（986 个，含通配 token 145 个），其中被掩盖者 101 个；其中 scheme 含 https 者 100 个（另 1 个仅 http：`ad.myfriday.cn`）。
  - 实测：`phase10-verify-mask.out` §5a：`被 [Rule] REJECT 掩盖的 URL Rewrite host token: 101`，`其中 scheme 含 https 的: 100`。与第九阶段一致，复现通过。
- **口径 B — 行 128**：
  - 定义：URL Rewrite 行中，`_hosts_from_line` 提取出的**任一** token（含每行附带的注册域尾 token）被掩盖，则该行计 1。
  - 实测：本次用同一提取器重算得 **128**（与第九阶段一致，复现通过）。此前一次用“仅首个 hostpart”算得 106，是提取不全所致，不是口径分歧：`_hosts_from_line` 每行最多产 2 个 token（完整 host + 尾域），106 只用了第一个。
- **口径 C — 精确域名 72**：
  - 定义：口径 A 的 101 个被掩盖 token 中，去掉通配 token 后 distinct 的非通配 token 数（74 个），再去掉 2 个**截断型伪 token**（提取器在正则边界处切断 host 得到的残缺串：`api-access.pangolin-sdk-toutiao`、`api-access.pangolin-sdk-toutiao1`，均无 `.com` 后缀、不是完整域名），得 **72 个精确完整域名**。
  - 实测：本次重算 74 − 2 = 72，与第九阶段一致，复现通过。
- **与第八阶段 45 的出入**：45 未复现。dedup §5 的 45 无方法留档（底稿已失）；本次三种口径（101 / 128 / 72）均已复现且互相可换算，45 应作废。另：worker 3 复核脚本 `phase9-verify.py` 用另一提取器（`hosts_from_urlrw`，仅提出 163 个 host）得出去重 host 被掩盖 **21**——那是提取器更窄的产物（只计“完整 host”且用子串判定），不是第四种口径的 45，本文件不采用，仅记录其存在。

## 7. Canonical 数字总表（合集口径，2026-12-10 实测）

| 项 | Canonical | 定义出处 |
|---|---|---|
| 302 行 | 56（Base 54 + App 2；54 个不同目标） | §1 |
| MITM 被 [Rule] REJECT 掩盖 | 78（Base 57 + App 21 + YT 0） | §2 |
| Map Local × URL Rewrite | 20 个共享端点 / 26 对 | §3 |
| https token 无 MITM 覆盖 | 164 / 993 | §4 |
| mid-`*` | 32（复核脚本口径 27，差 5 个尾部 `*`） | §5 |
| [Rule] REJECT 掩盖 URL Rewrite host | token 101（https 100）/ 行 128 / 精确域名 72 | §6 |
| MITM 总数 | 875（874 正 host + 1 排除项 `-i.vip.iqiyi.com`） | 安全审计报告 §4 |
| [Rule] / [URL Rewrite] / [Script] / [Map Local] 行数 | 2,227 / 1,441 / 24 / 111 | check.py 等价性检查 |
| script-path 条目 | 48（去重 9 个 URL；另：`phase9-verify.py` 的 naive 切分得 10 个，系把 2 条带 `,argument=` 的条目尾巴误算为独立 URL，见安全审计报告 §1 注） | 安全审计报告 §1 |

## 8. 作废数字清单（今后不再引用）

- 302 总数 57（去重前，含已删恒电行）→ 用 56。
- MITM 掩盖 62（第八阶段，方法已失）→ 用 78。
- Map Local 配对 61 对（第八阶段，底稿已失）→ 用 20 端点 / 26 对；29（第九阶段）亦未复现，暂不采用。
- URL Rewrite host 掩盖 45（第八阶段，方法已失）→ 用 101 / 128 / 72 三口径。
- https token 无覆盖 175（第八阶段，底稿已失）→ 用 164。
- mid-`*` 46（第八阶段，含通配符冗余 76 的旧口径）→ 用 32。
- DOMAIN-KEYWORD 121（去重前）→ 去重后 118（+2 处嵌在 AND 内）。
- 任意 host 正则 79（排除纯 http 行后的口径）→ 全量首位 80（`https?` 78 + `http?` 1 + 纯 `http` 1）。
