# 第八阶段 · 阶段总报告（去重与解耦）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第八阶段（全量语义去重、冲突检测与模块解耦）——实施拆分＋去重，待定项仍只作提案
- 分支：`dev/v2-rebuild`（上一 commit `db70d56e`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §7 / §8 / §9 / §10 / §13 / §15 / §19；Van 2026-12-10 12:03 定版决定（单合集保持到第八阶段再拆）
- 基线（本阶段开始，已核实）：`Van-ADBlock.sgmodule` SHA256 `dd3494c46782d013c3ebc2b84103ce3758028268209595fa83930cb3e2839a66`（4,047 行 / 274,691 字节，第七阶段终态）
- 本阶段结束：合集 3,887 行 / 258,395 字节，SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`；拆分后 3 个模块（Base 3,047 行、AppCleanup 821 行、YouTube 47 行）
- 真机验证：**全部未做**。Van 已于 2026-12-10 12:03 在 iPhone 上安装 dev 版（1c3b5ee8，4,052 行）并启用，称体验几天再报感受/发现的广告；反馈未到。本报告所有“通过”均为静态/构建验证，不得误读为真机验收。

## 0. 结论先行

- 两位分析 worker 全部完成（结构归属映射、全量语义去重＋冲突审计），交付的归属表与冲突清单已全部实施或逐项处置；**协调员独立复核了全部关键数字**（归属 0 错、Rule 去重 64/64、URL Rewrite 去重 88+1、Body 7、MITM 870→874 逐项闭环），并纠正了审计报告中的 3 处计数（URL Rewrite 91→88、MITM 冗余 78→实删 1、Rule 冗余 68→实删 64），纠正理由见 `Audit/phase8-dedup.md` §6。
- **拆分实施方案 B——3 个模块**（`Audit/phase8-decoupling.md`）：Base（通用层）+ AppCleanup（10 个 App 专项）+ YouTube（独立，冻结逻辑自成一体）。未选最激进的 11 模块方案（方案 A），理由与取舍见 decoupling §1；方案 A 作为机械后续选项保留（归属表已冻结为构建产物）。
- **去重全部零行为变化**（`Audit/phase8-dedup.md`）：[Rule] −64、[URL Rewrite] −88+恒电 1、[Body Rewrite] −7、MITM 净 −279；与 phase7 合集的 diff 核对通过（逐段多重集差 == 书面删除集、顺序子序列保持、无新增行）。
- **build.py / check.py 已重构为多模块模式**（§5）：一次构建稳定产出 4 个文件（3 次运行字节一致）；check.py 9 项检查全部通过（1 条 warning——合集头携程 3 个开关已无引用，预期内）。
- 需 Van 定的事项见 §6（拆分粒度 A vs B 的后续、54 条盗版站 302 是否保留、175 个 https token 无 MITM 覆盖、Map Local×URL Rewrite 顺序与多 jq 链式执行的真机验证、`*.x` 裸域与 mid-`*` 的 MITM 语义，以及第四至七阶段的全部待定项）。

## 1. 两位分析 worker 工作汇总

### 1.1 Worker 1 — 结构归属映射（agent a24fdfc8，完成 2026-12-10 05:00 UTC，只读）

- 逐段归属统计：[Rule] 2,291（Base 1,833、抖音 128、微博 110、淘宝 97、京东 44、油管 24、拼多多 19、小红书 13、美团 11、滴滴 6、携程 4、B 站 2）；[URL Rewrite] 1,530（Base 1,275、淘宝 92、抖音 38、美团 36、微博 21、京东 20、小红书 20、滴滴 8、携程 7、B 站 6、拼多多 4、油管 3）；[Header Rewrite] 1（Base）；[Body Rewrite] 57（闲鱼 16、滴滴 5、携程 1、小红书·向晚 35）；[Script] 24（抖音 1、油管 3、淘宝 2、京东 1、拼多多 1、小红书 12、微博 4）；[Map Local] 111（淘宝 31、微博 26、拼多多 21、滴滴 17、美团 6、小红书 5、抖音 2、携程 2、京东 1）；MITM 1,154（Base-only 750、App-only 120、多 App 0、未用 283、排除项 1）。
- 关键发现：跨 App 行 0 条；唯一真实共享是 (1) Base 层本身、(2) Map Local×URL Rewrite 同端点配对 36 组（须同模块）、(3) DIRECT 3 行与 PROXY 2 行、(4) AND 复合行 12 条（须整行移动）、(5) 模块头 arguments 跟随所属模块、(6) MITM 共享 host 0——各 App 的 MITM 子集互不相交。
- 三个副发现：(1) `host_used` 注册域 fallback 是 bug，283 个“未用”host 是误判，须先修再拆；(2) 恒电行重定向到第三方仓库 raw 脚本，违反 §10.1，拆分时删除；(3) 175 个 https token 无 MITM 覆盖（反向缺口，另案）。
- 协调员复核（`verify_attr.py`，/tmp 已清后以 build.py 内嵌归属逻辑重跑一致）：按 host token 归属的 [Rule] 0/2,291 错、[URL Rewrite] 全行 token 法 0/1,530 错；host 法与全行 token 法的 29 处分歧已逐条判定——26 条 alternation 行归 App、3 条 302 行归 Base（见 decoupling §3）。实施采用 host 法。

### 1.2 Worker 2 — 全量语义去重＋冲突审计（agent e1f915ca，完成 2026-12-10 04:56 UTC，只读）

- [Rule]：精确重复 0、同值不同动作 0；父级覆盖 27（SUFFIX）+ 34（DOMAIN 被 SUFFIX）+ 7（KEYWORD 子串冗余）；IP-CIDR 重复/重叠 0/0；AND 重复 0。另 30 行 KEYWORD 看似冗余实则不是（子串匹配宽于 SUFFIX），只删 7 行中的 3 行（链式覆盖）与 4 行跨模块保留（见 dedup §1）。
- [URL Rewrite]：精确重复 0；归一化重复 88 组 / 91 行（审计原文，双重计数——见 dedup §6 纠正为 85 组 / 88 行）；其中 47 组不同动作（首行 `reject-200` 对尾行 `reject`）；3 组三重组；302 重定向 57 条（恒电 1 + 其余 56 条多为盗版站域名 → 官网）；25 条未锚定、16 条 `http://` 明文。
- [MITM]：精确重复 0；被 `*.` 父级覆盖 78 个；46 个 mid-`*` 条目语义未明；异常：`-i.vip.iqiyi.com`（前导 `-` 疑似片段）、12 个裸 IP + 2 个 IP 通配 + 1 个 IPv6 字面量。
- [Body Rewrite]：精确重复 0；重复 pattern 5 组 / 14 行（jq 载荷各不相同，不可直接删）；7 行死代码（URL Rewrite 请求阶段已拦截）。
- [Map Local]/[Script]/[Header Rewrite]：精确/pattern 重复 0；Map Local 仅 L3936/L3937 一对互补（有参/无参），有意为之；Script 触发面 24 条（22 http-response + 2 http-request）。
- 冲突清单（全部见 dedup §5）：[Rule] 内部真冲突 0；[URL Rewrite] 内部 47 组不同动作属良性重叠（首行恒胜）；Map Local×URL Rewrite 61 对（胜者取决于请求阶段执行顺序，未知）；Body×URL Rewrite 9 对、7 条 Body 死代码（已删）；Script×URL Rewrite 5 对、3 处良性重叠（死分支在脚本文件内，不动条目）；Script×Body 小红书 9+17（双重改写风险，须真机确认顺序）；Script×Map Local 京东 1 处良性子集；Body×Map Local 0 对、携程 1 处近似（`/json/` 段差异，须核实）；[Rule] REJECT 掩盖 45 个 URL Rewrite host + 62 个 MITM host（运行期双保险，拆分时保留）。
- 性能（静态，无真机数据）：`$1` 捕获引用全模块 0 行（独立重跑确认）；[Rule] 2,291 行/连接、121 条 DOMAIN-KEYWORD 子串扫描是主要成本；[URL Rewrite] 79 条任意 host 正则（`.*`/`.+?` 作 host）是主要静态成本；MITM 1,154 个 host/握手。
- 协调员独立复核（`verify8.py`，/tmp 已清后以 build.py 构建日志重跑一致）：[Rule] 冗余 27/34/7 全数重现；[URL Rewrite] 整行归一化仅得 41 组同动作、pattern 级归一化得 88 组 / 88 行（与审计的 91 行差 3 条即三重组双重计数）；[MITM] 冗余我方计 76、对审计 78 差 2 行（对齐口径，实施时只删已核实的 1 行）；Body 7 行死代码已逐行读过，与 URL Rewrite 先行拦截的说法一致。

## 2. 归属方法与纠正

- 归属实现在 build.py Phase 8 段：[Rule] 按行内全部域名 token 的注册域；[URL Rewrite] 按 pattern 部分的 host token（alternation 展开），fallback 为 pattern 部分全行 token；302 行只取目标 URL 之前的部分；[Body Rewrite]/[Script] 按块名；[Map Local] 按 pattern host 注册域；无 App token 的行归 Base；多 App 行归 Base 并告警（本次 0 条）。
- 纠正（相对审计的 attribution.json 全行 token 表）：26 条 URL Rewrite alternation 行归 App（拼多多 1、小红书 7、微博 5、抖音 7、淘宝 6）、3 条 302 行归 Base（`translate.google.cn` 等）、另 2 条 302 行归 AppCleanup（淘宝/京东本域）。纠正后 YouTube [URL Rewrite] 为 3 条（`*.googleapis.com` 的 adsmeasurement/log_event/ad_break）。
- 归属前（去重前）分布：[Rule] Base 1,872 / App 395 / YouTube 24；[URL Rewrite] Base 1,275 / App 252 / YouTube 3；[Body] App 57；[Script] App 21 / YouTube 3；[Map Local] App 106 / Base 5。

## 3. 去重实施与逐项核对

| 段 | 删除 | 保留依据 / 证明 |
|---|---|---|
| [Rule] | 64 | 同动作、同模块、父级覆盖完整；4 条跨模块 KEYWORD 保留（父行在 Base、子行在 AppCleanup，删了破 AppCleanup 独立可用） |
| [URL Rewrite] | 88 + 恒电 1 | 归一化等价、首行先命中（first-match 不变）；恒电行违反 §10.1（第三方 raw 脚本），合规删除 |
| [Body Rewrite] | 7 | URL Rewrite 请求阶段已拦截，jq 永收不到响应；携程行是唯一使用 3 个携程开关的行 |
| MITM | 删 290、增 11，净 −279 | `host_used` 改为 token 匹配 + http-only 行不产生用量；870 基线 −7（http-only 产物）+11（alternation 漏网）= 874 正 host + 1 排除项；通配符清扫实删 1（`*.uve.weibo.com`） |

- 未删的冗余与冲突见 `Audit/phase8-dedup.md` §5（45 条被掩盖 URL Rewrite、62 个被掩盖 MITM host、57 条 302、61 对 Map Local×URL Rewrite、Body 5 组重复 pattern、Script×Body 小红书 9+17、Script 死分支、MITM 通配符其余 76 个 + mid-`*` 46 个、25 条未锚定 + 16 条明文行、175 个 https token 无 MITM 覆盖）。
- 审计数字纠正 3 处（见 dedup §6）：URL Rewrite 91→88（三重组双重计数）；MITM 冗余 78→实删 1（其余待真机确认 `*.x` 语义）；Rule 冗余 68→实删 64（4 条跨模块保留）。

## 4. 拆分实施

- 方案 B（3 模块），见 `Audit/phase8-decoupling.md` §1（选项 A/B/C 对比与取舍）。
- 模块清单（实测数）：合集 3,887 行 / 258,395 B（[Rule] 2,227、[URL Rewrite] 1,441、[Header] 1、[Body] 50、[Script] 24、[Map Local] 111、MITM 875）；Base 3,047 行 / 179,092 B（1,817 / 1,208 / 1 / — / — / 5 / 749）；AppCleanup 821 行 / 76,938 B（386 / 230 / — / 50 / 21 / 106 / 124）；YouTube 47 行 / 2,973 B（24 / 3 / — / — / 3 / — / 2）。
- 启用顺序：Base → AppCleanup → YouTube（README 与各模块 desc 已注明）；顺序依赖全部留在模块内部（47 组首-match、27 条 Rule 子→父、61 对 Map Local×URL Rewrite、小红书 Script×Body 9+17 均同模块内；跨模块同 pattern 组 0）。
- 合集 `Van-ADBlock.sgmodule` 保留为兼容件，头不变（8 个 arguments，其中携程 3 个已无引用——check.py 报 1 条 warning）；AppCleanup 头不再声明携程 3 个开关；YouTube 头保留 5 个 YouTube arguments。
- Bilibili 8 行留在 AppCleanup 内（adultramax 残留，不单独成模块）；57 条 302 留在 Base（未删，待 Van 定）。

## 5. build.py / check.py 改动

- build.py：Phase 8 段（APPS 注册域表、`_regdom`、`_line_apps`、`_module_of`、`_expand_alternation`、`_hosts_from_line`、`_urlrw_pattern`、`_urlrw_apps`、`_maplocal_apps`、逐行模块归属表、块名映射）；去重四步（[Rule] 父级覆盖、[URL Rewrite] 归一化去重、[Body] 7 行删除、恒电行删除）；MITM `host_used` 改为 token 匹配 + http-only 过滤；每模块 MITM 通配符清扫；四文件装配（每模块头 + 规范段顺序，空段省略）；等价性断言（逐段多重集并集 == 合集、MITM 集合并集 == 合集、三模块 MITM 两两不交、Script 名不交）。
- check.py：重写为多模块模式（13,349 字节，9 项检查）：每模块头/段顺序/script-path（48 条，全部仓库 raw + 已 staging）/scripts 字节一致/arguments（每模块；已定义未使用报 warning）/Script 名唯一性（模块内 + 拆分模块间；合集为并集故豁免跨模块比对）/MITM 拒绝清单 + token 用量复核（每模块）/无上游残留引用（含 kelee.one）/等价性复核（逐段多重集 + MITM 集合相等 + MITM 不交）。**结果：全部通过，1 条 warning（合集头携程 3 个开关无引用，预期内）。**
- build.log：本阶段构建输出已追加（此前 build.log 停留在第七阶段，build.py 本身不写文件、只打印 stdout；本次构建输出已写入 build.log）。
- 备份：phase7 的 build.py/check.py/模块曾拷至 `/tmp/phase8-backup/`，但 VM 换机后 /tmp 已清、备份丢失；phase7 模块已从远端 `dev/v2-rebuild`（SHA256 `dd3494c4…9a66`，4,047 行）重新拉取并完成 diff 核对（§7）。教训：/tmp 不可作跨 turn 备份，重要中间件须放 `~/workspace/`。

## 6. 需 Van 定的事项

本阶段新增（其余见 §10 承接）：
1. **拆分粒度后续**：3 模块形态已实施；是否继续拆到 11 个 App 模块（方案 A）？待 Van 在真机上试用 3 模块形态后决定。方案 A 机械上随时可做。
2. **54 条盗版软件站 302 是否保留**：57 条 302 中 54 条是盗版站域名 → 官网的重定向，与去广告无关；删是行为变化，须 Van 定（留 Base 或删）。
3. **Bilibili 8 行**：`manga.bilibili.com` 的 [Rule] 2 + [URL Rewrite] 6，adultramax 残留；留 AppCleanup、删、或立项做 Bilibili P0（phase 6 提案）？
4. **175 个 https token 无 MITM 覆盖**：URL Rewrite 引用了 host、MITM 里没有（例：`acs-m.taobao.com`、`api.yangkeduo.com`、`*.byteimg.com`、`*.amemv.ly`、小红书 rnote 三域、美团 `*.d.meituan.net`、京东 `ms.jr.jd.com`、`googleapis.com`）；补 MITM 是新增解密面，另案定。
5. **Map Local×URL Rewrite 61 对的执行顺序**：须真机验证哪边先命中（两边都返回 stub）。
6. **Body 5 组重复 pattern（14 行）与 Script×Body 小红书 9+17**：须真机确认多条 http-response-jq 是否链式执行、Script 与 Body 的执行顺序，才能定删哪边。
7. **`*.x` 是否含裸 `x`、mid-`*` 的 MITM 语义**：决定 MITM 其余 76 个通配符冗余与 46 个 mid-`*` 条目能否删。
8. **合集何时下线**：`Van-ADBlock.sgmodule` 作为兼容件保留；何时只留拆分模块，待 Van 定。
9. **恒电行删除已执行**（§10.1 合规），报告备查，无需 Van 另批。

## 7. 测试结果

- build.py：运行 3 次，输出字节一致（SHA256 跨次比对）；最终构建 exit 0。单文件 3,887 行 / 258,395 B；Base 3,047 行；AppCleanup 821 行；YouTube 47 行。
- check.py：9 项检查全部通过，1 条 warning（合集头携程 3 个开关无引用，预期内）。
- 与 phase7 合集的 diff 核对（远端重新拉取的 phase7 模块，SHA256 `dd3494c4…9a66`）：段顺序一致、头一致；[Rule] 2,291→2,227（删 64 == 书面 64，增 0，顺序保持）；[URL Rewrite] 1,530→1,441（删 89 == 书面 88+恒电 1，增 0，顺序保持）；[Body Rewrite] 61→54（删 7 == 书面 7，增 0，顺序保持）；[Header Rewrite]/[Script]/[Map Local] 零变化；MITM 1,154→875（删 290、增 11——增的 11 个即 dedup §3 的 alternation 漏网，删的 290 = 283 + 7，已逐项闭环）。
- 等价性断言（build.py 内 + check.py 第 9 项）：逐段多重集并集 == 合集；MITM 集合并集 == 合集；三模块 MITM 两两不交；Script 名不交。全部通过。
- 真机验证：全部未做。Van 试用的 1c3b5ee8 是拆分前、去重前的构建；反馈未到。

## 8. 交付文件清单

| 文件 | 说明 |
|---|---|
| `Van-ADBlock.sgmodule` | 合集（去重后，3,887 行） |
| `Van-Base.sgmodule` | 新增：基础模块（3,047 行） |
| `Van-AppCleanup.sgmodule` | 新增：App 净化模块（821 行） |
| `Van-YouTube.sgmodule` | 新增：YouTube 模块（47 行） |
| `README.md` | 更新：三模块安装说明（顺序 Base → AppCleanup → YouTube）、新计数、kelee.one 旧注删除、携程开关说明 |
| `Audit/coverage-matrix.json` | 更新：基础条目注记改为 phase8 计数与拆分结构 |
| `Audit/phase8-decoupling.md` | 新增：拆分设计（选项对比、模块清单、归属方法、加载顺序、故障隔离） |
| `Audit/phase8-dedup.md` | 新增：去重与冲突审计综合（实施、未删项、方法说明、审计数字纠正） |
| `Audit/Reports/phase8-report-2026-12-10.md` | 本文件 |
| `build.log` | 追加：本阶段构建输出 |
| 未推送（本地）：`build.py`、`check.py`、`sources/`、`reference/`、`scripts/`、`build.log` 之外的中间件 | 按 phases 4–7 的推送惯例不进仓库（仓库自包含问题待 phase 10 决定） |

## 9. 推送记录

- 内容 commit：`4feca7122ec73a1ffd15a49c7833628d4d511e87`
- 报告 commit：见同步记录（本报告的推送 commit SHA 见本地同步记录，不在正文内自引）
- 分支：`dev/v2-rebuild`（推送前 HEAD `db70d56e`，已核实；无 Mac 侧写入、无冲突、无 force push、无合并）
- 协作：云端在 `dev/v2-rebuild` 上直接写；Mac 本地 agent 从 `dev/v2-rebuild` 另开分支、走 PR 给 Van 审（Van 2026-12-10 11:37 定）。本次推送前已查远端 HEAD，无 Mac 侧写入。

## 10. 限制与未做（承接第四至七阶段的待定项）

- 第四阶段 12 项：ads.google.com 是否继续拦；滴滴 carmate / bottom_items 并集 3 还是收紧 2 / /common/v5 / U-3~U-6；微博 W-1；§5.4 九条是否补回；Apple 遥测 2 条是否保留；privacy 4 条删除已执行（Van 反对可回滚）；e.crashlytics.com；play.googleapis.com 定性 + iOS 保留；滴滴小桔充电页 rewrite 立项；真机验证。
- 第五阶段：滴滴 4 项 + U-1/U-2；微博 W-1 放弃 / W-2 后缀形式；携程 R-1~R-5 抓包授权；小红书 RuCu6 维持 vs 重写专项 + jq→JS 立项/范围/F5 保留/抓包授权；仓库自包含。
- 第六阶段：YouTube G1/G2 并入（含 G1 GPL-3.0 授权口径三选一）；`ctier` 规则须真机命中才保留；S1 漂移检测立项；Bilibili P0 立项（含两项原型验证 + 抓包基线授权）；§5.4 九条按“补回 4、暂缓 2、不补 3”；腾讯视频是否做；喜马拉雅是否单独立项。
- 第七阶段：双语字幕是否要（+ 真机验证 + 2 个新增 MITM 域 + Cookie/Token 红线）；URL 清理 Tier 2 逐域 MITM 批准 + Tier 1 V-1 单条规则真机验证；京东 `lite_SmartPush` 抓包立项；S1 工具每周跑 + Actions 草案是否安装；G1/G2 授权三选一（原文并入注 GPL-3.0 / 自行重写 / 不要这层兜底）。
- 真机验证：全部未做。Van 的试用反馈（1c3b5ee8）未到；反馈到了纳入本阶段考量（本阶段已结束时若反馈到达，另行报告）。
