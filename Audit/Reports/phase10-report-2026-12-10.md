# 第十阶段 · 阶段总报告（安全审计与交付）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第十阶段（安全审计、回归测试、更新机制、维护文档及 GitHub PR）——任务书 §19 的收尾阶段
- 分支：`dev/v2-rebuild`（上一内容 commit `2ffe0361`；报告 commit `951f496d`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §10 / §16 / §17 / §18 / §19 / §20；Van 2026-12-10 13:40 补充决定（目前只更新合集，不上拆分三模块）
- 基线（本阶段开始，已核实）：合集 `Van-ADBlock.sgmodule` SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`（3,887 行 / 258,395 字节，第八阶段终态）；拆分三模块 Base 3,047 行、AppCleanup 821 行、YouTube 47 行；远端 HEAD `951f496d53cd` 与本地同步记录一致，无 Mac 侧写入
- 本阶段结束：**生产模块零改动**（4 个模块 SHA256 与第九阶段基线一字不差；build.py 重跑复现第九阶段字节）；只产安全审计、口径固定、冲突/耦合整合、交付物核查、README 与矩阵修正、最终报告与 PR
- 真机验证：**全部未做**。Van 手机上现为去重后合集新版（3,887 行）；他的试用反馈未到。本报告所有“通过”均为静态/Mock 验证，不得误读为真机验收。

## 0. 结论先行

- 两位 worker 全部完成（最终安全审计；交付物核查＋冲突/耦合整合＋PR 描述草稿）；**协调员独立复核了全部关键断言**（build.py/check.py 重跑、模块 SHA256、远端 README/矩阵无分歧、counts 字段修正、PR 描述草稿逐项核对），并纠正了 2 处（PR 草稿中“安全审计尚未交付”已过期——本阶段已交付；`phase9-build-before.txt`“含本地绝对路径”的说法有误——其内容经核实仅为模块 SHA256 清单）。
- **安全审计通过，无阻断项**：script-path 48 条全部指向自有仓库 raw，0 例外；动态引用全部分类（BoxJS httpapi 模板为死代码 0 调用、Worker 重定向无残留、kelee.one 全树 0 命中）；危险代码仅 `eval` 1 处（内部路由表，无风险）；热路径出站调用 0；MITM 875 host，denylist 去重后恰 76 个、逐个核对全部不在 MITM 内；全树 grep 无 API key/密码/token/订阅地址/私钥。新发现 2 项中风险待 Van 定：M1——weibo Env 类含未调用的远程执行面；M2——建行与江苏银行两条非广告命名规则须复核（当前无 MITM 覆盖、实际不生效）。
- **审计口径已固定**：第九阶段 5 个未复现数字全部重算并给定 canonical 定义（302 共 56 条、MITM 掩盖 78、Map Local 配对 20 端点 / 26 对——第九阶段的 29 对本次重算未复现，已如实写明、仍差 1 未定位、https token 164/993、mid-`*` 32）。
- **§17 交付物齐全**：上游报告、覆盖矩阵（52 条，`counts` 字段本阶段已按实测修正）、冲突/耦合报告、性能审计（第九阶段静态成果）、安全审计（本阶段交付）、真实模块、使用文档（README 本阶段补齐 6 项缺项＋当前使用形态说明）——七项齐全，遗留缺口见 §4（§17.1 两项、矩阵 4 条 notes 为空等）。
- **PR 已开**：`dev/v2-rebuild` → `main`，只开 PR、不合并；合并、发布均由 Van 本人决定（PR 链接与 commit SHA 见 §9）。

## 1. 两位 worker 工作汇总

### 1.1 Worker 1 — 最终安全审计（agent ff85176f，完成 2026-12-10 06:11 UTC）

- 交付：`Audit/phase10-security.md`（272 行，按任务书 §17.5 十节结构）＋`Audit/phase10-counting-definitions.md`（107 行，定义＋实测命令＋出入说明＋作废清单）＋审计底稿 `Audit/phase10-work/`（`phase10-audit.py`、scriptpath/urls/dangerous/mitm/secrets JSON、复核脚本副本及输出、`README.md`）。
- 方法：逐项实测。script-path 48 条逐条核实；模块 URL 214 处、脚本 URL 6 处、`sources/` URL 108 处逐条分类；9 脚本危险模式逐项扫描；MITM 全量复核；全树敏感信息 grep。
- 审计中发现并纠正了自己的一处计数错误：`dangerous.json` 按行计数会低估压缩包内的 `try`/`$done` 次数，报告 §3.2 表已改用字面次数（weibo_main try=15、youtube.request try=4/done=5、youtube.response try=5/done=4），底稿 README 已注明。
- 局限（已写入报告 §11）：staging 非 git 仓库，**远端历史无法本地核查**，报告未声称核查过远端历史；真机验证全部未做；油管 protobuf 真实响应体无样本；`Sources.json` 5 条 `unverified` 未重溯源。

### 1.2 Worker 2 — 交付物核查（agent f0c1546a，完成 2026-12-10 06:09 UTC）

- 交付：`Audit/phase10-conflict-coupling.md`（328 行，按 §17.3 十一项结构）＋`Audit/phase10-deliverables-check.md`（273 行，§17 逐项核查表＋§17.4 结构性能审计摘要＋使用文档核查）＋`Audit/phase10-pr-description.md`（175 行，PR 描述草稿，第四至九阶段待定项 46 条）。
- 核查：§17.6 真实模块 SHA256 与第九阶段基线一字不差；逐段计数独立复核一致（[Rule] 2,227、[URL Rewrite] 1,441、[Body] 50、[Script] 24、[Map Local] 111、MITM 875、302 共 56 条、`max-size=2MiB` 恰 16 条）；build.py 重跑 exit 0、check.py 全过（1 条预期内 warning）。
- 关键新发现：第八阶段报告的 5 个数字未复现（45/62 掩盖数、61 对 Map Local 配对、57 条 302、175 个 https token、16 条明文行），审计底稿已随 /tmp 清除无法还原；第九阶段重算值已逐项记录在冲突报告 §11.5。
- 局限：PR 描述草稿写于安全审计交付前，内含“§17.5 尚未交付”的过期表述——协调员已逐项修正（见 §7）。

## 2. 最终安全审计结果（`Audit/phase10-security.md` 摘要）

| 审计项（§17.5） | 结论 |
|---|---|
| 全部外部依赖 | script-path 48 条（四文件合计）全部指向 `raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/`，0 例外；9 个去重 URL 的 staged 文件全部存在且与 `sources/` 字节一致 |
| 全部主动网络请求 | 模块 URL 214 处、脚本 URL 6 处、`sources/` URL 108 处逐条分类；热路径出站调用 **0**（`$httpClient`/`$task.fetch` 只存在于 Env 类定义中，0 调用） |
| 全部动态加载行为 | BoxJS httpapi 模板在 `weibo_main.js:707` Env 类 `runScript` 内（死代码，0 调用点，见 M1）；youtube.request.js 的 Worker 重定向无残留（`worker` 仅剩 1 处 Phase 4 注释）；kelee.one 全树 0 命中；恒电行已删 |
| 全部 JavaScript | 9 个脚本逐项列表；`eval` 仅 `weibo_main.js:714`（参数只来自内部路由表）；`new Function`/动态加载 0 |
| 全部持久化行为 | `$persistentStore` 只在油管 Env 类、小红书缓存、微博配置三处 |
| 敏感数据访问 | Cookie/Authorization/Token 热路径 0 访问 |
| MITM hostname | 合集 875（874 正 host + 1 排除项 `-i.vip.iqiyi.com`）；三拆分并集 == 合集、两两不交、死 host 0；`mitm-dropped.txt` 的 denylist host 去重后**恰为 76 个**，逐个核对全部不在 MITM 内，DENY 关键词全量扫描 0 命中 |
| 潜在数据泄露风险 | 全树 grep 无 API key/密码/token/订阅地址/私钥；仅发现本地绝对路径（`build.log`、3 份 phase9 构建日志、`.pyc`），已列入不推送清单 |
| 拒绝集成的资源 | 见报告 §8（Kelee 限制内容、Bilibili Workers 重定向、Sub-Store AGPL-3.0、Script-Hub GPL-3.0 等，只取需求、不并入代码） |
| 尚未解决的安全问题 | 见下表（分级） |

### 发现的问题与分级

| 级别 | 项 | 说明 |
|---|---|---|
| 高 H1 | fail-open（承接 phase9） | weibo_main/weibo_launch/youtube.request 三处入口无兜底，异常即 `$done` 0 次、请求挂起（Mock 19 FAIL 中的 17 项） |
| 高 H2 | 拼多多超线性（承接 phase9） | div 扫描 1.52MB 耗时 25.9 秒（超 timeout=5） |
| 中 M1 | **新**：weibo Env 远程执行面 | `runScript` 可向 BoxJS httpapi POST 任意脚本，`getScript`/`fetch` 同在 Env 类内——死代码但已植入生产脚本，建议删除或最小化 Env 类 |
| 中 M2 | **新**：银行 App 两条非广告命名规则 | 建行 `yunbusiness.ccb.com/clp_service/txCtrl?txcode=A3341A00(2|9)` reject-200（合集第 2385 行附近，`txCtrl`＋`txcode` 不像是广告端点命名；若为业务接口，reject 会破坏建行 App 功能）；江苏银行 `mbank5.jsbchina.cn:443` 裸 host reject-dict（整 host reject；若生效，将阻断江苏银行手机银行全部流量）。**当前因无 MITM 覆盖实际不生效，风险为潜在**。另：[URL Rewrite] 段含银行关键词的行 31 条，均为银行 App 内广告/营销端点（`queryGuidePageAds`/`getPopAds`/`qryLaunchAds`/`advertiseService`/`getAdsBySlotId`/埋点像素/开屏图片等），无登录、支付、转账、验证码类路径 |
| 中 M3 | 小红书（承接 phase9） | 缓存伪造成功响应＋homefeed 字符串 data 被改坏 |
| 低 L1–L5 | `eval(method)`（内部表，无风险）、油管未匹配路由发通知（当前不可达）、2 个明文 http 302 目标（kingdee、cn.ign.com）、油管压缩包可审计性受限、MITM denylist 须人工维护 |
| 信息 | 164 https token 无 MITM 覆盖是死规则非泄露；3 条 `http?` 行与合集头 3 个无引用携程开关承接 phase9 待定 |

## 3. 审计口径固定（`Audit/phase10-counting-definitions.md`，canonical 数字）

第九阶段 §5 的 5 个未复现数字全部重算。每个数字给定义、实测命令或脚本依据、与第八阶段数字不同的原因；作废的数字明确作废，不再引用。

| 项 | Canonical | 定义与备注 |
|---|---|---|
| 302 总数 | **56**（Base 54 + App 2） | 现文件实测；57 是去重前数（含已删恒电行）；Base 54 = 53 盗版站 + `translate.google.cn` |
| MITM 被 [Rule] REJECT 掩盖 | **78**（Base 57 + App 21） | worker 1 定义：host 落在 [Rule] REJECT DOMAIN/DOMAIN-SUFFIX 覆盖范围内；62 方法已失作废；82–83 为字面后缀近似口径；95 为子串宽口径（已重跑复现） |
| Map Local × URL Rewrite | **20 端点 / 26 对** | 严格端点口径；第九阶段的 29 对**本次重算未复现**；最接近解释为代驾 `(:443)?` 归一化（+4→30），仍差 1 未定位，已如实写明 |
| https token 无 MITM 覆盖 | **164 / 993** | 含 IP/日期型假 token 噪声（`9.29.29`、`26.08.29` 等）；175 作废 |
| mid-`*` | **32**（复核脚本口径 27） | 差 5 个尾部 `*` 条目（`*.api.weibo.*`、`*.feidee.*`、`*.pangolin-sdk-toutiao.*`、`103.41.167.*`、`api.weibo.*`） |
| [Rule] REJECT 掩盖 URL Rewrite host | **token 101 / 行 128 / 精确域名 72** | 三口径全部复现；45 作废；72 = 74 去重非通配 token − 2 截断伪 token |

其他已闭环的口径差：http:// 明文行 16 为锚定口径、全量 18；DOMAIN-KEYWORD 121 为去重前数、去重后 118；Base MITM 749 条目 = 748 正 host + 1 排除项；[Body] 61→54 为含注释行的段总行数口径；`max-size=2MiB` 脚本 16 条（第九阶段已纠正 17→16）。

## 4. §17 交付物核查结果（`Audit/phase10-deliverables-check.md` 摘要）

| §17 项 | 状态 | 说明 |
|---|---|---|
| §17.1 上游资源调研报告 | 基本齐全，2 处缺口 | 资源开销未按上游逐项量化；`Sources.json` 中 12 个条目原始文件路径未核实（记 unknown） |
| §17.2 功能覆盖矩阵 | 存在、状态诚实 | 52 条目（已实现 13、部分实现 10、暂不支持 26、因授权问题放弃 2、因安全问题放弃 1、已失效 0）；device 50 未验证 / 2 部分验证，无任何条目冒充真机通过；文件头 `counts` 字段已于本阶段按实测修正；遗留：4 个条目 notes 为空、“已失效”状态无条目使用、安全等级与性能风险未单列字段 |
| §17.3 规则冲突与耦合报告 | 齐全 | 本阶段补齐（`Audit/phase10-conflict-coupling.md`，见 §5） |
| §17.4 性能审计报告 | 齐全（静态部分） | 第九阶段成果；真机部分全部未验证，**无任何真实设备 CPU/内存/耗电/发热数字** |
| §17.5 安全审计报告 | **本阶段交付** | `Audit/phase10-security.md`（272 行，十节结构），见 §2 |
| §17.6 实际可用模块 | 齐全 | 4 个模块文件＋9 个脚本，SHA256 与第九阶段基线一字不差 |
| §17.7 使用及维护说明 | **本阶段补齐** | README 已补“当前使用形态”与“故障排查、回滚与维护”两节（见 §7） |

## 5. 冲突/耦合整合摘要（`Audit/phase10-conflict-coupling.md`，328 行）

按 §17.3 十一项结构整合第八阶段去重/解耦与第九阶段降级矩阵：

- **重复与语义冗余**：[Rule] −64（父级覆盖删除；另 4 条跨模块 KEYWORD 保留，删了会破 AppCleanup 独立可用）、[URL Rewrite] −88（归一化去重）＋恒电 1 行（§10.1 合规删除）、[Body] −7（死代码）、MITM 净 −279（`host_used` 改 token 匹配＋http-only 行不计用量；删 290、增 11）。
- **规则优先级冲突**：47 组不同动作 URL Rewrite 组全部同模块内（跨模块组 0）；29 组 reject-200 在前、reject 在后，10 组顺序相反（其余为 reject-dict/reject-img 组合）；27 条 [Rule] 子→父依赖 64/64 同模块复验通过；现文件残留多行组 0、顺序敏感 Rule 对 0。
- **脚本触发冲突**：24 条脚本逐条列出触发面；多脚本重复修改同一响应的情况集中在小红书（12 条脚本＋31 条 Body jq）与微博（4 条脚本），链式执行顺序待真机验证。
- **MITM 重复**：三拆分 MITM 两两不交、并集 == 合集 875；死 host 0。
- **模块依赖关系**：三模块无循环依赖、无隐式依赖、无跨模块状态共享；公共依赖为 `scripts/` 下 9 个脚本文件（全部托管在自有仓库 raw）；合集为三模块的并集（兼容件）。
- **故障隔离**：降级矩阵 8 种组合完成（合集为 live 形态、拆分为备选形态）；**唯一已确认的跨模块行为变化**是 A-only / A+Y 下 2 个 MITM host（pangolin 系）由“被 Base Rule REJECT”变为“由 App MITM 解密”，新增 TLS 解密面 2 个；停用安全可逆；模块文件损坏时的 Shadowrocket 处理静态无法断言（已知未知项）。
- **尚未解决的冲突**：Map Local×URL Rewrite 胜者、Body/Script×Body 链式执行、`*.x`/mid-`*` 语义三项真机待验证项（D-01~D-17）。

## 6. 性能审计摘要（第九阶段成果，静态）

- **规模**：合集 3,887 行 / 258,395 B（[Rule] 2,227、[URL Rewrite] 1,441、[Header] 1、[Body] 50、[Script] 24、[Map Local] 111、MITM 875）；较第七阶段 −3.95% 行 / −5.93% 字节；拆分合计只比合集多 28 行 / 608 B，静态代价无实质差别。
- **正则**：无灾难性回溯（Node V8 实测全部线性/平坦）；1,441 条 URL Rewrite 全量扫描一个 URL 中位 0.27–0.41 ms（**相对数，非 iOS 耗时**；Shadowrocket 在 iOS 上不用 V8）；12 条原子组 pattern 在 JS 下无法编译（ICU 下合法），Node 侧测试覆盖有 12 条缺口。
- **MITM**：死 host 0；被 [Rule] REJECT 掩盖 78 个（worker 1 定义，见 §3）。
- **脚本触发面**：24 条逐条列出；16 条有 `max-size=2 MiB + timeout=5`；7 条无体积上限（抖音 `max-size=0`、油管 3 条 `max-size=-1`、微博 4 条无字段）；9 个脚本文件内均无响应体大小守卫。
- **容错（Mock）**：95 用例 **76 PASS / 19 FAIL**（协调员独立重跑复现一致）；高风险见 §2 H1/H2；youtube.response.js（冻结逻辑）10/10 PASS，未动。
- **额外网络请求**：9 脚本热路径出站调用全为 0。
- **已优化的性能热点**：第八阶段去重（−160 行/−16,296 B、MITM −279）；第九阶段未改生产模块，只出测量与修复提案。
- **尚待验证**：CPU、内存、电池、发热**无任何真实设备数字**；对照组 A–D 规程（P-01~P-07）已备好，须真机执行。

## 7. 本阶段修正（协调员执行）

1. **`Audit/coverage-matrix.json` 文件头 `counts` 修正**：原值（22/4/2/1）与 entries 数组实测（26/2/1/0）不符；已按实测改为 implemented 13、partial 10、not_supported_yet 26、abandoned_license 2、abandoned_security 1、failed 0、total 52；重新读回核实与 entries 数组一致。4 个条目 notes 为空未填（不编造内容，列为遗留缺口）。
2. **README.md 补齐 §17.7**：新增“当前使用形态（2026-12-10）”小节——目前只用合集（dev 分支去重后 3,887 行版），拆分三模块暂不上机；合集与三模块二选一、不要同时启用。新增“故障排查、回滚与维护”一节——CA 证书要求、故障排查、性能异常处理、独立禁用、三条回滚路径（合集版本回退／形态回退／全停）、后续维护流程（§16 上游更新机制）。内容全部取自第九阶段降级报告与任务书 §16，无新编造。
3. **PR 描述草稿修正**：`Audit/phase10-pr-description.md` 中“§17.5 安全审计尚未交付”已过期——本阶段已交付，改为已交付状态并写入审计结论与 M1/M2；“README 缺 6 项”改为已补；`counts` 过期改为已修正；`phase9-build-before.txt`“含本地绝对路径”的说法有误——该文件已在第九阶段随内容 commit 推送，内容经核实仅为 4 个模块＋`mitm-dropped.txt` 的 SHA256 清单，不含本地路径；文件清单补入第十阶段 6 个文件。
4. **不推送清单核实**：`Audit/phase10-work/`（安全审计底稿）、`build.log`、3 份 phase9 构建日志、`phase9-build-before.txt`（已在库内，内容干净，见上）、全部 `__pycache__/*.pyc`、`local-agent-prompt.md`（从未推送）均不在本次推送文件集内。

## 8. 测试结果

- build.py：本阶段运行 2 次，exit 均为 0；重建输出与第九阶段字节一致（4 个模块＋`mitm-dropped.txt` SHA256 一字不差：合集 `a84fa422…`、Base `4a2c20b1…`、AppCleanup `8fb4d5ef…`、YouTube `3bd92c3b…`）。
- check.py：9 项检查全部通过，**1 条 warning**（合集头 3 个携程 arguments——开屏广告/弹窗广告/瀑布广告——已无引用，预期内；第八阶段删了唯一使用它们的携程 Body 行，合集头保留仅作无害 UI 开关）。
- script-path：48 条（四文件合计）全部指向自有仓库 raw，0 条例外；无 kelee.one 等上游残留引用。
- Mock 容错审计（第九阶段）：95 用例 76 PASS / 19 FAIL，协调员独立重跑复现一致。
- 正则计时（第九阶段）：Node V8 实测全部线性/平坦；12 条原子组 pattern 在 JS 下无法编译（ICU 下合法），Node 侧测试覆盖有 12 条缺口。
- 复核脚本：`Audit/phase9-verify.py`、`Audit/phase9-verify-mask.py` 重跑，输出与 `phase9-degradation.md` 一致（§8 逐段等价 6/6、302: 56、未锚定 25、MITM `*.` 前缀 41 个）。
- 真机验证：**全部未做**。Van 的试用反馈（去重后合集 3,887 行）未到；反馈到了纳入后续维护考量。

## 9. 推送记录

- 内容 commit：见同步记录（本次推送的 commit SHA 见本地同步记录，不在正文内自引）
- 报告 commit：见同步记录（本报告的推送 commit SHA 见本地同步记录，不在正文内自引）
- 分支：`dev/v2-rebuild`（推送前 HEAD `951f496d`，已核实；无 Mac 侧写入、无冲突、无 force push、无合并）
- PR：`dev/v2-rebuild` → `main`，只开 PR、不合并（PR 链接见同步记录与父 agent 汇报）
- 协作：云端在 `dev/v2-rebuild` 上直接写；Mac 本地 agent 从 `dev/v2-rebuild` 另开分支、走 PR 给 Van 审（Van 2026-12-10 11:37 定）。本次推送前已查远端 HEAD，无 Mac 侧写入。

## 10. 需 Van 定的事项

本阶段新增（其余见 `Audit/phase10-pr-description.md` 待定项清单 46 条，第四至九阶段全部待定项）：

1. **M1——weibo Env 远程执行面是否清理**：删除或最小化 weibo_main.js Env 类中从未调用的 `runScript` / `getScript` / `fetch`（`runScript` 可向 BoxJS httpapi POST 任意脚本；当前 0 调用点，死代码但已植入生产脚本）。
2. **M2——银行 App 两条规则是否复核/删除**：建行 `yunbusiness.ccb.com/clp_service/txCtrl?txcode=A3341A00(2|9)` reject-200 与江苏银行 `mbank5.jsbchina.cn:443` 裸 host reject-dict；当前无 MITM 覆盖、实际不生效，但若上游或 MITM 范围变化可能误伤业务。
3. **§17.1 遗留缺口**：资源开销是否按上游逐项量化；`Sources.json` 12 个 unknown 原始文件路径是否补核实。
4. **矩阵遗留**：4 个条目 notes 为空是否补；“已失效”状态是否单独为 YouTube 音乐后台播放成条；安全等级、性能风险是否单列字段。
5. **仓库自包含**：build.py/check.py/sources/reference/scripts 是否进仓库（第四至九阶段一直待定）。
6. **PR 审批与合并**：本 PR 只开、不合并；合并前须完成真机验收（至少 R-01~R-18）并由 Van 审批；合并后 main 的模块链接即为正式发布，拆分三模块是否随 main 发布一并启用、还是继续只用合集，由 Van 定。
7. **真机验证**：D-01~D-20、P-01~P-07、R-01~R-18 共 44 项可执行，须 Van 在 iPhone 上按 `Audit/phase9-device-plan.md` 执行并记录；拆分验收已冻结，不执行。
8. **其余承接**：fail-open 修复 P0–P3、max-size、L3669/L3670、check.py 补检查、G1/G2 授权口径三选一、Bilibili P0、§5.4 九条、滴滴/微博/携程/小红书待定项、双语字幕、URL 清理 Tier 2、S1 工具与 Actions、拆分粒度后续、54 条盗版站 302、Bilibili 8 行、175 个 https token——全部只作提案，未并入生产模块，详见 PR 描述待定项清单。
