# PR 描述草稿（phase10-pr-description.md）

- 生成日期：2026-12-10（Asia/Singapore）
- 用途：供协调员开 PR 用（`dev/v2-rebuild` → `main`）。**只开 PR、不合并**——合并须 Van 本人审批后另行决定；本草稿不代表合并授权。
- 分支：`dev/v2-rebuild`（第九阶段终态 `951f496d`；第十阶段新增 Audit/ 文档＋README 补齐＋矩阵 `counts` 修正，生产模块零改动；第十阶段推送后顶端见 PR 的 commit 列表）
- 仓库：`VanXQ/sr-moudules`（公开仓库；模块安装链接须指向本仓库，见 README）

---

## PR 标题（建议）

`v2-rebuild：去重、解耦、性能与容错审计（第八/九/十阶段）——合集 3,887 行 + 拆分三模块 + 完整审计`

## 项目摘要

本 PR 是 Shadowrocket 自主可控、低耦合、高性能全局净化与功能增强体系的 v2 重建（第三至十阶段，分支 `dev/v2-rebuild`），目标是在保证正常业务、隐私安全、供应链安全、网络稳定性和跨场景兼容的前提下，获得接近 Loon + 可莉插件中心的净化体验，同时做到规则精准、低耦合、低冲突、低资源开销、低耗电、低发热，避免报错、卡死、网络异常及视频播放故障。

- **许可证**：自有代码 MIT（`LICENSE`，Copyright (c) 2026 VanXQ，Van 2026-12-10 10:59 定版）；上游许可证各归各，见 `THIRD_PARTY_NOTICES.md`；GPL/AGPL 代码一律不并入、重写代替。
- **形态**：合集 `Van-ADBlock.sgmodule`（3,887 行，去重后，**当前 live 形态，Van 手机上已装此版**）＋拆分三模块（Van-Base 3,047 行 / Van-AppCleanup 821 行 / Van-YouTube 47 行，**备选形态，暂不上机**，Van 2026-12-10 13:40 定）。合集何时下线的问题已撤销。
- **覆盖**：11 个 App 专项（抖音/油管/淘宝/京东/拼多多/小红书/美团/闲鱼/滴滴/携程/微博）+ 基础三层（广告域名/SDK/开屏/视频/弹窗/跳转/追踪）；`Audit/coverage-matrix.json` 52 条目（已实现 13、部分实现 10、暂不支持 26、因授权问题放弃 2、因安全问题放弃 1，按 entries 数组实测；文件头 `counts` 字段过期，见“已知问题”）。
- **YouTube 音乐后台播放已冻结**：机制上无解（YouTube 对音乐内容有独立服务端 gating），已从验收标准中移除；`youtube.response.js` 为 132 KB 压缩 bundle，原样拿来用、没逐行审过（README 诚实说明），相关代码不动。
- **安全红线**：全部 script-path（48 条，四文件合计）指向自有仓库 raw，无第三方动态脚本引用；恒电行（第三方 raw 脚本）已于第八阶段合规删除；MITM 875 host，76 个银行/支付/金融/微信安全域名已剔除，一个没回来；不碰支付类流量是底线。

## 本次 PR 包含内容（文件清单）

> 以下为第三至十阶段在 `dev/v2-rebuild` 上新增/修改的文件（按阶段报告的交付清单汇总；协调员已按本地同步记录＋远端目录核对：远端 `Audit/` 共 51 项、无 phase10 文件，5 份 phase10 文档为新增；`main` 分支根目录仅 README.md、Van-ADBlock.sgmodule（2026-12-09 均衡版）、scripts/）。

### 生产模块（4 个文件 + 9 个脚本）

| 文件 | 说明 |
|---|---|
| `Van-ADBlock.sgmodule` | 合集（去重后，3,887 行 / 258,395 B，SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`） |
| `Van-Base.sgmodule` | 基础模块（3,047 行 / 179,092 B，SHA256 `4a2c20b1…`） |
| `Van-AppCleanup.sgmodule` | App 净化模块（821 行 / 76,938 B，SHA256 `8fb4d5ef…`） |
| `Van-YouTube.sgmodule` | YouTube 模块（47 行 / 2,973 B，SHA256 `3bd92c3b…`） |
| `scripts/`（9 个 .js） | douyin-adblock、jd、pinduoduo、taobao、weibo_launch、weibo_main、xiaohongshu、youtube.request、youtube.response |

### 文档与审计（Audit/、根目录）

- `README.md`（安装说明、覆盖表、轻量说明、第八阶段数据表、MITM 说明、诚实说明、上游同步规矩）
- `LICENSE`（MIT）、`THIRD_PARTY_NOTICES.md`（上游许可证逐项保留）
- `Audit/Sources.json`（40 条溯源：原始作者、仓库、文件路径、上游 Commit SHA、文件 SHA256、许可证、改动说明）
- `Audit/coverage-matrix.json`（52 条目功能覆盖矩阵）
- `Audit/Reports/phase1-audit-2026-12-10.md`（现有仓库审计）、`phase2-synthesis-2026-12-10.md`（上游调研综合）、`phase4-report-2026-12-10.md`、`phase4-config-migration-2026-12-10.md`、`phase5-report-2026-12-10.md`、`phase6-report-2026-12-10.md`、`phase7-report-2026-12-10.md`、`phase8-report-2026-12-10.md`、`phase9-report-2026-12-10.md`
- `research/kelee.md`、`research/adrules.md`、`research/video.md`、`research/compat.md`（上游调研，约 211 KB）
- 第四至七阶段审计与提案：`Audit/phase4-*.md`（基础重构、滴滴重写、HTTPDNS 审计、模块修复、隐私分类、开屏提案）、`Audit/phase5-*.md`（清理规格、携程审计、滴滴/微博/小红书提案、`phase5-proposals/didiAds.js` 候选脚本）、`Audit/phase6-*.md`（Bilibili/视频 App/油管缺口/油管响应审计）、`Audit/phase7-*.md`（双语字幕、营销通知、schema 漂移、URL 清理、油管修复、`phase7-proposals/` 候选脚本与 S1 漂移检测工具）
- 第八阶段：`Audit/phase8-dedup.md`（去重与冲突审计）、`Audit/phase8-decoupling.md`（拆分设计）
- 第九阶段：`Audit/phase9-performance.md`（性能测量）、`Audit/phase9-failopen.md`（容错审计）、`Audit/phase9-degradation.md`（降级矩阵）、`Audit/phase9-device-plan.md`（真机验收方案，44 项可执行）、`Audit/phase9-proposals/failopen-harness/`（Mock harness，95 用例）、测量脚本与原始数据（`phase9-measure.py/.json`、`phase9-order.py/.json`、`phase9-mitm.py/.json/.txt`、`phase9-regex.py/.json`、`phase9-hostclass.json`、`phase9-regex-timing.js/.json`、`phase9-scripts.py/.json/.txt`、`phase9-verify.py`、`phase9-verify-mask.py`）
- 第十阶段：`Audit/phase10-security.md`（最终安全审计，272 行，按 §17.5 十节结构）、`Audit/phase10-counting-definitions.md`（审计口径固定：302 共 56 条、MITM 掩盖 78、Map Local 配对 20 端点 / 26 对、https token 164/993、mid-`*` 32）、`Audit/phase10-conflict-coupling.md`（冲突/耦合整合报告）、`Audit/phase10-deliverables-check.md`（§17 逐项核查表＋性能审计摘要＋使用文档核查）、`Audit/phase10-pr-description.md`（本文件）、`Audit/Reports/phase10-report-2026-12-10.md`（本阶段总报告）
- 第十阶段另修：`Audit/coverage-matrix.json` 文件头 `counts` 字段已按 entries 数组实测修正（26/13/10/2/1/0）；`README.md` 已补“当前使用形态”与“故障排查、回滚与维护”两节（§17.7 缺项补齐）

### 不进本 PR 的文件（staging 仅有，推送时须排除）

- `build.py`、`check.py`、`sources/`、`reference/`、`scripts/` 之外的构建中间件（按 phases 4–7 的推送惯例不进仓库；仓库自包含问题待定，见“待定项”）
- `Audit/phase9-build-run{1,2,3}.log`（构建过程日志，含本地绝对路径，不进公开仓库）
- `Audit/phase10-work/`（第十阶段安全审计底稿，不进仓库）
- `build.log`、全部 `__pycache__/*.pyc`（本地构建产物，不进仓库）
- `local-agent-prompt.md`（写给 Mac 本地 agent 的提示词，不进 PR）
- 注：`Audit/phase9-build-before.txt` 已在第九阶段随内容 commit 推送，其内容经核实仅为 4 个模块 + `mitm-dropped.txt` 的 SHA256 清单，不含本地路径，无泄露。

## 测试结果

### 构建与静态检查（已通过）

- build.py：运行 3 次，exit 均为 0；5 个输出文件（4 模块 + `mitm-dropped.txt`）SHA256 三次完全一致；等价性断言通过（拆分三模块逐段多重集并集 == 合集、MITM 集合并集 == 合集、三模块 MITM 两两不交、Script 名不交）。
- check.py：9 项检查全部通过，**1 条 warning**（合集头 3 个携程 arguments——开屏广告/弹窗广告/瀑布广告——已无引用，预期内；第八阶段删了唯一使用它们的携程 Body 行，合集头保留仅作无害 UI 开关）。
- 与 phase7 合集的 diff 核对通过：[Rule] 2,291→2,227（删 64 == 书面 64，增 0，顺序保持）；[URL Rewrite] 1,530→1,441（删 89 == 书面 88+恒电 1，增 0）；[Body Rewrite] 61→54（删 7，增 0）；[Header]/[Script]/[Map Local] 零变化；MITM 1,154→875（删 290、增 11，逐项闭环）。
- script-path：48 条（四文件合计）全部指向自有仓库 raw，0 条例外；无 kelee.one 等上游残留引用。
- **第十阶段复核**：build.py 本阶段运行 2 次、exit 均为 0，重建输出与第九阶段字节一致（4 模块＋`mitm-dropped.txt` SHA256 一字不差）；check.py 重跑 ALL CHECKS PASSED（1 条预期内 warning）；远端 README/`coverage-matrix.json` 无分歧核查通过（本地改动为干净增量，见 phase10 报告 §7）；最终安全审计已交付（见“第十阶段”待定项第 42 项，M1/M2 新发现 2 项中风险）。

### 性能测量（静态，第九阶段）

- 合集较第七阶段缩小：−160 行（−3.95%）/ −16,296 B（−5.93%）；[Rule] −64、[URL Rewrite] −89、MITM −279（−24.2%）。
- 正则无灾难性回溯（Node V8 实测全部线性/平坦）；1,441 条 URL Rewrite 全量扫描一个 URL 中位 0.27–0.41 ms（**相对数，非 iOS 耗时**；Shadowrocket 在 iOS 上不用 V8）。
- MITM 死 host 为 **0**；拆分合计只比合集多 28 行 / 608 B，静态代价无实质差别。
- **无任何真实设备 CPU/内存/耗电/发热数字**（明确标注未验证，符合任务书 §8.8“不得伪造”的要求）。

### Mock 容错审计（第九阶段）

- Mock harness（`Audit/phase9-proposals/failopen-harness/`，`node run.js` 可重复运行）：95 用例 **76 PASS / 19 FAIL**，协调员独立重跑复现一致。
- 通过：douyin-adblock.js 11/11、jd.js 10/10、taobao.js 9/9、youtube.response.js 10/10（冻结逻辑未动）。
- 失败（高风险，请求挂起即 `$done` 0 次）：weibo_main.js 6/16、weibo_launch.js 5/8、youtube.request.js 7/11；pinduoduo.js 7/8（1.52MB HTML 超线性耗时 25.9 秒，超 timeout=5）；xiaohongshu.js 11/12（xhs-07 字符串 data 被改坏，中风险）。
- 修复建议 P0–P3 已出（只作提案，**未实施**，见“待定项”）。

### 真机验证（全部未做）

- **真机验证全部未做**。Van 手机上现为去重后合集新版（3,887 行），此前试用的 `1c3b5ee8` 已被替代；他的试用反馈未到。
- 真机验收方案已备好：`Audit/phase9-device-plan.md`（45 项编号、**44 项可执行**：D-01~D-20 第八阶段遗留、P-01~P-07 §8.8 对照组规程其中 P-05 为暂缓不执行、R-01~R-18 合集验收；拆分验收已冻结为 §5 非执行项）。本 PR 所有“通过”均为静态/Mock 验证，不得误读为真机验收。

## 如实列出的待定项清单（第四至九阶段全部待定项）

> 以下待定项只作提案，未并入生产模块；须 Van 逐项定夺。**“合集何时下线”已撤销**（Van 还在用合集），不列入。

### 第四阶段（12 项）

1. ads.google.com 是否继续拦。
2. 滴滴：carmate 去留（去掉留 3 项）、bottom_items 并集 3 还是收紧 2、/common/v5 路由暂缓、U-3~U-6 不整接口拦截。
3. 微博 W-1（phase5 推荐放弃 Rule 提案，见第五阶段）。
4. §5.4 九条是否补回（phase6 已出逐条建议：补回 4 条、暂缓 2 条、不补 3 条，待 Van 定）。
5. Apple 遥测 2 条是否保留。
6. privacy 4 条删除已执行（Van 反对可回滚）。
7. e.crashlytics.com。
8. play.googleapis.com 定性 + iOS 保留。
9. 滴滴小桔充电页 rewrite 立项。
10. 真机验证。

### 第五阶段

11. 滴滴 4 项 + U-1/U-2（可随 JS 一并实施）。
12. 微博 W-1 放弃 / W-2 改写为 `DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT`（排序保证在 `uve.weibo.com` DIRECT 之前）。
13. 携程 R-1~R-5 抓包授权。
14. 小红书 RuCu6 维持 vs 重写专项 + jq→JS 立项/范围/F5 保留/抓包授权（jq 35 条逐条评估完成：15 条与 JS 端点重叠、20 条独有，转 JS 约新增 350–550 行；RuCu6 定性为静态标注＋本地哨兵，非功能性远程依赖，推荐维持 unverified）。
15. 仓库自包含（build.py/check.py/sources/reference/scripts 是否进仓库）。

### 第六阶段

16. YouTube G1/G2 并入（含 **G1 GPL-3.0 授权口径三选一**：原样并入注明 GPL-3.0 来源 / 自行重写 / 不要这层兜底；G2 依赖 G1 同批决定）。G1 为 5 条 URL Rewrite 兜底（取自 akiralereal GPL-3.0 原文）。
17. `ctier` 规则须真机命中才保留。
18. S1 漂移检测立项（工具已出：`Audit/phase7-proposals/yt_schema_drift_check.py`＋Actions 草案，`--live` 实测 5 PASS＋1 INFO；唯一严重项：schema 冻结在 2026/7/19、无失效告警）。
19. **Bilibili P0 立项**（自研本地路线提案完成：开屏空列表＋信息流本地改写；gRPC 本地 Protobuf 改写；Workers 重定向不采用；P1/P2 取决于两项前置原型验证——gRPC 无损往返、MITM 保 HTTP/2——与抓包基线授权；模块内现有 8 行 bilibili 相关零散项，无净化脚本）。
20. §5.4 九条按“补回 4、暂缓 2、不补 3”（与第 4 项同一事项的 phase6 建议）。
21. 腾讯视频是否做（上游支持最弱，须抓包先行、完全自研，排最后）。
22. 喜马拉雅是否单独立项。

### 第七阶段

23. **双语字幕是否要**（自研可行、只作独立可选模块；候选脚本 `Audit/phase7-proposals/dualsubs.js`，harness 55/55；须新增 MITM 2 域；与模块头字幕参数二选一；Cookie/Token 红线；真机验证待做）。
24. **URL 清理 Tier 2 逐域 MITM 批准** + Tier 1 V-1 单条规则真机验证（候选规则 17 条已出，自写 MIT，模拟 64/64；全网去 utm 在 Shadowrocket 下做不到——TLS 内 query 只有已 MITM 的 host 能改；链接净化用 URL Rewrite 做不到、已证伪，维持暂不支持）。
25. 京东 `lite_SmartPush` 抓包立项（营销通知过滤：11 App 中仅此一项有条件候选，须抓包证实五项未知；其余走官方开关＋系统设置；APNs 二进制协议看不到推送内容，整拦 APNs 属任务书 §14 禁止）。
26. S1 工具每周跑 + Actions 草案是否安装。
27. G1/G2 授权三选一（与第 16 项同一事项）。

### 第八阶段

28. **拆分粒度后续**：3 模块形态已实施；是否继续拆到 11 个 App 模块（方案 A）？待 Van 在真机上试用 3 模块形态后决定。方案 A 机械上随时可做。**Van 13:40 定目前只更新合集，拆分上机等后续决定，不设时间表、不催。**
29. **54 条盗版软件站 302 是否保留**（实为 53 条 + `translate.google.cn → translate.google.com` 1 条；总数去重后 56 条，Base 54 + App 2）：与去广告无关的既有行为；删是行为变化，须 Van 定。
30. **Bilibili 8 行**（`manga.bilibili.com` 的 [Rule] 2 + [URL Rewrite] 6，adultramax 残留）：留 AppCleanup、删、或立项做 Bilibili P0（与第 19 项联动）。
31. **175 个 https token 无 MITM 覆盖**（phase9 重算 164 个，口径待定；补 MITM 是新增解密面，另案定）。
32. Map Local×URL Rewrite 顺序与多 jq 链式执行的真机验证（D-01~D-12，全部未做）。
33. `*.x` 裸域与 mid-`*` 的 MITM 语义（D-13~D-17，全部未做；决定其余通配符冗余能否删）。
34. 恒电行删除已执行（§10.1 合规），报告备查，无需 Van 另批。

### 第九阶段

35. **fail-open 修复 P0–P3**（只作提案，未实施）：P0——weibo_main.js 入口加 try/catch（失败时原样返回）＋顶层两处 `JSON.parse` 改为“损坏回退默认配置”；weibo_launch.js 的 `modifyMain` 加 try/catch；youtube.request.js 的 `Et()` 加 try/catch 兜底。P1——重写 pinduoduo.js 的 div 扫描为线性算法，或超大体直接放行。P2——xiaohongshu.js homefeed 分支加 `Array.isArray(obj.data)` 守卫；youtube.response.js 未匹配路由时静默退出、不发通知（触及冻结逻辑，须另批）。P3——评估删除 weibo_main.js Env 类中从未调用的 `runScript` / `getScript` / `fetch`（远程执行面清理）；`eval` 改查表。
36. **max-size**：抖音（`max-size=0`）、微博 4 条（无字段）是否补 `max-size=2097152,timeout=5`（与其他 16 条一致）；油管 3 条（`max-size=-1`）是否补上限——player 响应可能超 2 MiB，贸然加会截断正常处理，须 Van 定。
37. **L3669/L3670/L3671 三条 `http?` 行**：L3669（wallpaper.soutushenqi）建议删（L2518 有同动作 `https?` 孪生行，零行为变化）；L3670（tianqi.2345）疑似笔误，建议与上游核对后改为 `https?`，或确认该端点确为明文；L3671（pglstatp-toutiao）有 Rule 兜底，一并核对。
38. **check.py 补检查**：把「段内顺序」与「正则语法」补进 check.py（纯静态可做）；其余缺口（跨模块首-match、动作拼写、max-size、脚本/js 语法、jq 语法、性能阈值）是否补。
39. **掩盖数口径**：62/78/82–83/95 四个数字并存（第八阶段报告 62 未复现），第十阶段固定一种定义（推荐 worker 1 的定义：host 落在 [Rule] REJECT DOMAIN/DOMAIN-SUFFIX 覆盖范围内），以 78 为准。
40. **真机 44 项**：D-01~D-20、P-01~P-07（其中 P-05 为暂缓不执行）、R-01~R-18 共 44 项可执行，须 Van 在 iPhone 上按 `Audit/phase9-device-plan.md` 执行并记录；拆分验收已冻结，不执行。
41. 拆分形态后续（与第 28 项同一事项）。

### 第十阶段（本阶段新增待定项）

42. **§17.5 安全审计已交付**（`Audit/phase10-security.md`，272 行，按 §17.5 十节结构）：script-path 48 条全指自有仓库 raw、0 例外；动态引用全部分类（BoxJS httpapi 模板为死代码 0 调用、Worker 重定向无残留、kelee.one 全树 0 命中）；MITM 875 host，denylist 去重后恰 76 个、逐个核对全部不在 MITM 内；全树 grep 无 API key/密码/token/订阅地址/私钥。新发现 2 项中风险待 Van 定：M1——weibo Env 类含未调用的远程执行面（`runScript` 可向 BoxJS httpapi POST 任意脚本），建议删除或最小化 Env 类；M2——建行 `yunbusiness.ccb.com/clp_service/txCtrl?txcode=A3341A00(2|9)` reject-200 与江苏银行 `mbank5.jsbchina.cn:443` 裸 host reject-dict 两条非广告命名规则须复核（当前无 MITM 覆盖、实际不生效，风险为潜在）。高风险仍为第九阶段 fail-open（H1/H2，见第 35 项）。
43. **README 缺项已补**（第十阶段）：已补“当前使用形态（目前只用合集，拆分暂不上机）”与“故障排查、回滚与维护”一节（CA 证书要求、故障排查、性能异常处理、独立禁用、三条回滚路径、后续维护流程）。
44. **coverage-matrix.json 头字段已修正**（第十阶段）：`counts` 已按 entries 数组实测改为 26/13/10/2/1/0；仍遗留：4 个条目 notes 为空；“已失效”状态无条目使用（YouTube 音乐后台播放未单独成条）；安全等级、性能风险未单列字段。
45. **§17.1 缺口**：资源开销未按上游逐项量化；`Sources.json` 中 12 个条目的原始文件路径未核实（记 unknown）。
46. 仓库自包含（与第 15 项同一事项）：build.py/check.py/sources/reference/scripts 是否进仓库，待 phase 10 决定。

## 回滚路径

> 详见 `Audit/phase9-degradation.md` §7。当前 live 形态是合集，拆分三模块是备选形态。

1. **路径一：合集版本回退**（合集新版 → 上一版合集）：停用当前合集 → 从仓库 `dev/v2-rebuild` 分支历史取上一版合集（commit `1c3b5ee8`，4,052 行 / 275,073 字节，去重前、拆分前，Van 此前试用的版本）装回 → 确认 MITM 证书仍信任 → 按 device-plan R-01~R-18 做最小回归抽查（重点 R-03 开屏、R-06 油管、R-09 登录、R-11 视频播放、R-12 NAS 访问）。注意：`1c3b5ee8` 是临时回退件，不是长期形态——它含恒电行（第三方 raw 脚本引用，违反 §10.1）与 64 + 88 + 7 行未去重冗余；回退后须记录问题现象，待修复后重新升级到去重后合集。
2. **路径二：形态回退**（拆分三模块 → 合集）：停用三个拆分模块 → 启用合集新版（同一仓库 `dev/v2-rebuild` 分支的 `Van-ADBlock.sgmodule`，3,887 行）→ 按 R-01~R-18 做最小回归抽查。
3. **路径三：全停**（任意形态 → 仅主配置）：停用全部模块 → 网络退回对照组 A（仅场景主配置）；分流、Tailscale、EasyTier、NAS 访问均不受影响；定位清楚后再按路径一或路径二恢复。

## 已知问题（开 PR 前须知）

- 第八阶段报告的 5 个数字未复现（45/62 掩盖数、61 对 Map Local 配对、57 条 302、175 个 https token、16 条明文行），原因与建议口径见 `Audit/phase10-conflict-coupling.md` §11.5 与 `Audit/phase10-counting-definitions.md`；审计底稿已随 /tmp 清除，无法还原原口径，第九/十阶段重算值已逐项记录（canonical：302 共 56 条、MITM 掩盖 78、Map Local 配对 20 端点 / 26 对——第九阶段的 29 对本次重算未复现，已如实写明、仍差 1 未定位）。
- coverage-matrix.json 仍遗留：4 个条目 notes 为空；“已失效”状态无条目使用；安全等级、性能风险未单列字段。
- §17.1 仍有缺口：资源开销未按上游逐项量化；`Sources.json` 中 12 个条目的原始文件路径未核实（记 unknown）。
- 真机验证全部未做（见“测试结果”）；Van 的试用反馈（去重后合集 3,887 行）未到。

## 操作要求（重申）

- **只开 PR、不合并**。不直接动 main、不 force push、不重写历史、不建境外 .conf；公开仓库禁写敏感信息（机场订阅地址、节点密码、私钥、API Key、GitHub Token、CA 私钥、NAS 凭据、Tailscale/EasyTier 凭据、私人设备标识、家庭网络敏感信息、未脱敏抓包数据均不得写入）。
- PR 须经 Van 本人审批后才能合并；合并前须完成真机验收（至少 R-01~R-18）并补齐 §17.5 安全审计。
