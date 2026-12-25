# 第五阶段 · 小红书 RuCu6 引用链分析与 jq 转 JS 范围评估

- 日期：2026-12-10
- 范围：只出分析，不并入模块、不改脚本、不改生产文件
- 对象：
  - `sources/ukix-xiaohongshu.js`（414 行）与 `scripts/xiaohongshu.js`（414 行）
  - `sources/Xiangwan-Xiaohongshu.sgmodule`（66 行）
  - `Van-ADBlock.sgmodule` 内小红书相关段（[Rule] / [URL Rewrite] / [Body Rewrite] 3869–3903 行 / [Script] 3919–3931 行 / [Map Local] 3985–3989 行 / [MITM] 4052 行）
  - `Audit/provenance-2026-12-10.json`、`Audit/Sources.json`、`Audit/coverage-matrix.json`、`research/compat.md`
  - 任务书 `~/workspace/user/files/Shadowrocket-Agent-_E5_AE_8C_E6_95_B4_E4_BB_BB_E5_8A_A1_E4_B9_A6.md` §8.1、§8.4 及许可证核查节
- 结论速览：
  1. RuCu6 引用是**纯静态出处标注＋一个自包含的本地哨兵字符串**，不是功能性远程依赖；脚本不发起任何网络请求、不加载任何远程代码。
  2. 推荐 **(a) 维持原状、引用继续记 unverified**；(b) 不推荐（删头注释无实际收益、删哨兵字符串会断功能）；(c) 自有代码重写是长期正确方向，但须列为后续专项，先抓包、后重写，本阶段不动。
  3. 小红书 jq 共 **35 条**（全部来自向晚，与 `sources/Xiangwan-Xiaohongshu.sgmodule` 逐字节一致），其中 15 条与现有 12 条 JS 脚本行端点重叠、20 条是 jq 独有端点；按 `research/compat.md` 定论，Shadowrocket 下 Body Rewrite / jq 无官方确认，仓库内一律用 JS 做 JSON 改写，因此这 35 条目前应视为**大概率静默失效**，转 JS 不是等价重构而是**新激活 20 个端点的过滤能力**，必须逐端点抓包验证后才能做。

---

## 1. 引用定性（逐行证据）

### 1.1 RuCu6 痕迹：全仓库共 3 处，全部在两个 JS 文件内

`sources/ukix-xiaohongshu.js` 与 `scripts/xiaohongshu.js` 经 SHA256 核对**字节一致**：

```
8ebc2e29b48d68200765405b239bc016d73059a391f9d9fcef30b2243d179b15  sources/ukix-xiaohongshu.js
8ebc2e29b48d68200765405b239bc016d73059a391f9d9fcef30b2243d179b15  scripts/xiaohongshu.js
```

两文件内 "rucu6"（不区分大小写）命中共 3 处（行号两文件相同）：

**第 1 处 — 文件头注释（出处标注），第 2 行：**

```js
/*
引用地址 https://raw.githubusercontent.com/RuCu6/Loon/main/Scripts/xiaohongshu.js
*/
// 2026-02-14 15:00
```

**第 2 处 — 读哨兵，第 246 行（`/v4/note/videofeed` 分支内）：**

```js
      let videoFeedUnlock = readCache("redBookVideoFeedUnlock"); // 禁止保存的视频 读取持久化存储
      if (videoFeedUnlock?.gayhub === "rucu6") {
```

**第 3 处 — 写哨兵，第 388 行（`/v10/note/video/save` 分支内）：**

```js
      videoFeedUnlock = { gayhub: "rucu6" };
      $persistentStore.write(JSON.stringify(videoFeedUnlock), "redBookVideoFeedUnlock");
```

模块本体 `Van-ADBlock.sgmodule` 内 "rucu6" 命中 **0 次**：12 条小红书脚本行的 `script-path` 全部指向自有仓库（`https://raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/xiaohongshu.js`），无任何 RuCu6 直引。phase1 报告亦有同样结论（check.py 第 8 项残留名单未含 RuCu6 是因为模块内无 RuCu6 直引）。

### 1.2 哨兵字符串的语义：自包含的本地标记，不是外部依赖

第 2、3 处构成一个**闭环的本地状态机**，与 RuCu6 的服务器、仓库没有任何运行时关系：

- 写侧（第 388–389 行）：每次 `/v10/note/video/save` 响应经过脚本时，无条件把 `$persistentStore` 的 `redBookVideoFeedUnlock` 键覆写为 `{"gayhub":"rucu6"}`。
- 读侧（第 246 行）：`/v4/note/videofeed` 响应处理时，只有当该键的 `gayhub` 字段等于 `"rucu6"`，才把"禁止保存的视频"的下载地址收集进 `unlockDatas` 并写回同一键。
- `gayhub` 是 "github" 的故意错拼（原作者的玩笑写法），值 `"rucu6"` 是原作者 RuCu6 的名字小写。本质上是一个**来源水印**：标记"这份缓存是由 RuCu6 派生流程写入的"。
- 该值**只由本脚本自身写入、只由本脚本自身读取**，从不来自网络响应、从不发往任何地方。即使把字符串改名，只要读写两侧同步改、且处理好已存旧值的迁移，行为可以完全等价——但这正是 (b)/(c) 方案必须注意的迁移点（见 §2.2、§2.3）。

### 1.3 网络请求 / 远程代码加载检查：阴性

对两文件全文 grep `fetch(`、`XMLHttpRequest`、`$httpClient`、`$httpRequest`、`eval(`、`import(`、`require(`、`github`、`http`：

- 命中只有三类：① 第 2 行头注释的引用 URL；② 第 9 行 URL 守卫正则中的 `xiaohongshu.com` 域名；③ 第 104 行对缓存 URL 做 `^https?:\/\//` 格式校验。
- **无任何对外网络请求、无动态加载、无 `eval`、无 `@require` / `script-path` 嵌套引用。**
- 脚本只使用 Shadowrocket/Loon 通用 Script API：`$request`、`$response`、`$done`、`$persistentStore`（读/写 4 个键：`redBookLivePhoto`、`redBookVideoFeed`、`redBookVideoFeedUnlock`、`redBookCommentLivePhoto`）。
- 结论：即使 `RuCu6/Loon` 仓库被删、被投毒、被劫持，**本脚本的运行时行为不受任何影响**。风险只在许可证溯源层面，不在运行安全层面。

### 1.4 引用链现状（provenance 记录）

`Audit/provenance-2026-12-10.json` 的记录（`records[17]`、`records[29]`、`unverified[0]`）：

- 直接上游是 `Reukix/ukix`（MIT，`original_path: js/adblock/xiaohongshu.js`，`upstream_commit_sha: 4e11acfe2c2c6a7920580eeaecd358d7765067f1`，2026-12-09 获取），`original_author` 记为 `Reukix（引用 RuCu6/Loon）`。
- `RuCu6/Loon` 于 2026-12-10 核查时 `list_commits` 与 `get_file_contents` 均返回 **404 Not Found**（仓库不可达，可能已删除/改名/设为私有），头注释引用的 `https://raw.githubusercontent.com/RuCu6/Loon/main/Scripts/xiaohongshu.js` **无法溯源验证，记 unverified**。
- 文件内 `?v=8ebc2e29b48d` 版本戳与本文件 SHA256 前 12 位一致（自洽，未验证上游）。
- `Sources.json` 同步记录：`"RuCu6/Loon": "unverified"`；另 `research/kelee.md` 显示 RuCu6 是可莉插件中心第三方作者中数量第一（18 条），其小红书插件条目作者为 `RuCu6; fmz200`，与本文件的引用链互相印证（同一作者、同一功能域）。

### 1.5 定性结论

| 维度 | 结论 |
|---|---|
| 引用性质 | **静态出处标注**（头注释）＋**本地哨兵字符串**（`gayhub: "rucu6"`），不是功能性依赖 |
| 远程依赖 | 无。无网络请求、无远程代码加载、无运行时引用 |
| 失效半径 | RuCu6/Loon 404 对运行时**零影响**；仅许可证溯源断链 |
| 许可证状态 | 直接上游 ukix 为 MIT；但原始出处 RuCu6/Loon **无法验证许可证**，按任务书"对于无许可证、来源不明或明确限制修改再分发的资源，不得直接进入公开生产仓库"，该文件在公开仓库中的合规状态是**存疑、非已确认干净** |
| 现状 | 两文件已在公开仓库 `VanXQ/sr-moudules` 的 `dev/v2-rebuild` 分支上被 12 条脚本行引用并实际分发；本报告不改变这一事实，只定性、只给方案，是否继续分发由 Van 定 |

---

## 2. 三种处理分析＋推荐

### 2.1 (a) 维持原状（引用记 unverified）

**涉及改动：** 零改动。两文件、12 条脚本行、`Sources.json` / provenance 的 unverified 记录全部保持现状；本报告作为第五阶段 Audit 提案留存。

**改了会断什么：** 什么都不改，什么都不断。

**风险：**
- 许可证风险未消除：RuCu6 原始文件的许可证无法验证。若其原始授权是"仅限 Loon 使用、禁止转换/再分发"类限制（可莉插件中心的 hub 首页确有"禁止爬取、二次修改及公开分发""所有插件均为 Loon 专用，不建议其他工具转换使用"等声明，但那是 hub 的声明，不能直接套用到 RuCu6 的单个文件上），则继续公开分发存在合规瑕疵。风险无法量化——404 意味着既不能证实、也不能证伪。
- 声誉风险低：文件头注释如实标注了出处，未冒充原创；直接上游 ukix 为 MIT。
- 运行风险：零（见 §1.3）。

**成本：** 零。

### 2.2 (b) 删掉该引用

必须拆成两个子项讨论，因为它们的性质完全不同：

**子项 B1 — 只删文件头第 2 行注释（出处 URL）：**
- 改动：两文件各删 1 行注释（须同步改 `sources/` 与 `scripts/`，否则 check.py 的字节一致检查会失败）。
- 会断什么：**运行时不断任何东西**（注释不执行）。但会断**溯源链**：文件将失去唯一指向原始作者的线索，后续任何人都无法再核查其来源；且在实质上构成"去署名后继续分发他人代码"，比保留引用更不合规。属于"为掩盖问题而删证据"，收益为负。
- 风险：check.py 字节一致检查须同步更新两文件，否则构建失败；`Sources.json` / provenance 中"头部注明引用地址"的审计描述将与文件现状不符，须同步修订记录。
- 成本：极低，但方向错误。**不推荐。**

**子项 B2 — 删/改哨兵字符串 `"rucu6"`（第 246、388 行）：**
- 改动：须读写两侧同步改（只改一侧必断，见下）；且须处理 Van 设备上 `$persistentStore` 里已存的旧值 `{"gayhub":"rucu6"}`。
- 会断什么：
  - 只改第 388 行（写侧）不改第 246 行（读侧）：写侧此后写入新标记，读侧永远匹配不上旧标记，`/v4/note/videofeed` 的"禁止保存视频"解锁收集分支**永久静默失效**（`unlockDatas` 恒为空）。
  - 只改第 246 行（读侧）不改第 388 行（写侧）：写侧每次经过 `/v10/note/video/save` 都会把标记覆写回旧值，读侧匹配不上，同样失效；且写侧的覆写会不断"复活"旧标记。
  - 两侧同步改名：功能可恢复等价，但存在**迁移窗口**：已存的旧值在下一次 `/v10/note/video/save` 响应经过之前仍是旧标记，读侧在此期间匹配不上，解锁收集暂停（窗口长短取决于 Van 下次触发视频保存接口的时间，不可控）。
  - 彻底删除哨兵机制（删第 246 行的 `if` 判断、删第 388–389 行的写回）：`/v4/note/videofeed` 分支将**无条件**收集解锁数据并写入 `redBookVideoFeedUnlock`，改变原有"仅当上游流程确认过才收集"的守卫语义；`/v10/note/video/save` 分支不再写标记，`redBookVideoFeedUnlock` 的内容来源改变。属于行为变更，须真机验证。
- 风险：中。改动虽小，但跨请求、有状态（`$persistentStore` 持久化）、涉及时序，静态检查无法完全覆盖。
- 成本：低（2 行），但收益几乎为零——删掉字符串并不能改变"代码逻辑源自 RuCu6"这一事实，许可证状态纹丝不动。**不推荐。**

**(b) 总评：** 无论 B1 还是 B2，都是"只动引用、不动代码"，许可证问题一个字都没解决，却分别引入溯源损失和功能回归风险。**不推荐。**

### 2.3 (c) 以 ukix 自有代码重写该脚本

即：按"需求重述 → 自有实现"重写 `xiaohongshu.js`（414 行、17 个端点分支、4 个 `$persistentStore` 键、跨请求的实况照片/视频地址接力流程），删掉头注释与哨兵字符串，改为自有实现（MIT）。

**涉及改动：**
- 新写一份约 400–500 行的 JS（若同时合并 §3 的 jq 转 JS，约 700–900 行，见 §3.5），覆盖现有 17 个端点分支的全部行为；
- 哨兵机制须重新设计：用自有键名/自有标记值替代 `{"gayhub":"rucu6"}`，并写明旧值迁移策略（方案一：新脚本首次运行时主动把旧键读出并按新格式重写；方案二：保留读取旧键的兼容分支一个版本周期后再删；方案三：不迁移，接受解锁收集在下一次视频保存前暂停）；
- 同步更新 `sources/` 与 `scripts/`、`Sources.json`（`original_author` 改为自有、`modification` 改为"自有重写"、引用链改为指向本报告）、provenance 记录、`Van-ADBlock.sgmodule` 内 12 条脚本行的版本戳（`?v=` 须随新文件 SHA 更新，若有）；
- 12 条脚本行的 URL pattern 与 `requires-body` / `max-size` / `timeout` 参数原则上可原样保留（pattern 是接口事实，不是著作表达）。

**改了会断什么（若重写有偏差）：**
- 17 个端点分支中任何一个字段处理错了，对应功能即失效或误伤正常内容。最高危的三处：
  1. 实况照片接力（`/v1/note/imagefeed` → 缓存 `redBookLivePhoto` → `/v1/note/live_photo/save` 换 URL；评论区 `/v5/note/comment/list` → 缓存 `redBookCommentLivePhoto` → `/v1/interaction/comment/video/download` 换 URL）：跨请求时序，任一键名/字段名错即断，且 CDN 签名 `?` 处理（第 104–107 行注释：保留旧 query 会导致两个 `?` 而 403）是实测得来的细节，重写时极易丢。
  2. 视频保存解锁流（`/v4/note/videofeed` 收集 → `/v10/note/video/save` 换 `download_url`、删 `disable`/`msg`）：涉哨兵迁移，见上。
  3. `/v6/homefeed` 广告过滤：`live_v2` / `ads_info` / `card_icon` / `goods` / `has_related_goods` 五类判定，漏一类即广告复活、错一类即正常笔记被删。
- 现状是该脚本**未实测**（provenance `test_status: 未实测`），即当前行为基线本身未经真机验证；重写后无法与"已知正确"的基线做差分对比，只能与抓包样本做对比——因此重写的前提是先有抓包基线。

**风险：** 高（工作量）＋中高（回归风险）。不是因为逻辑有多难，而是因为状态跨请求、细节靠实测、且无真机基线。

**成本：** 约 1–2 个专注工作段：先抓 17 个端点的真实响应样本并做成回归夹具（约半天量级，取决于 Van 刷出各端点的难易），再重写＋静态自测（半天），再真机验证（须 Van 配合刷 App，逐端点确认）。另：重写不改变 MITM 范围、不改变 12 条脚本行的 pattern，合规收益是"许可证链干净"，功能收益为零（行为应与现在完全一致）。

### 2.4 推荐

**推荐 (a)：现阶段维持原状，引用继续记 unverified；把 (c) 列为后续专项，前置条件满足后再做；明确不做 (b)。**

理由：
1. **风险分层**：RuCu6 引用当前唯一的实际风险是许可证溯源断链，而非运行安全（§1.3 已证阴性）。在 404 无法证实也无法证伪的前提下，为一个"存疑但未证实违规"的引用去做一次高成本、高回归风险的重写，是用确定的工程风险去换不确定的合规收益，时机不对。
2. **直接上游是干净的**：文件来自 MIT 的 `Reukix/ukix` fork，头注释如实标注了更上游的出处。保留引用是诚实做法；删引用（B1）反而让合规状态更差。
3. **(b) 是假动作**：删注释不断链、删字符串会断功能，两者都不解决许可证问题。
4. **(c) 的正确打开方式是"先抓包、后重写"**：重写最大的成本不是写代码，而是建立 17 个端点的真实响应基线。没有基线，重写就是盲写。基线建设（抓包＋回归夹具）本身也是 §3 jq 转 JS 的前置工作——两件事的前置工作是同一份，可以合并立项，一次抓包、两次复用。
5. **与 Van 已定口径一致**：2026-12-10 11:44 Van 定"未定项一律只做分析与推荐、写入 Audit/ 提案留存，不并入模块"。本报告即按此执行；(c) 的实施本身也须 Van 另行拍板（涉及公开仓库分发物的许可证定性）。

**推荐方案实施后的验证（静态检查项，适用于 (a) 的持续监督与 (c) 完成后的验收）：**

对 (a) 维持原状的每轮复核（无需 Van 配合，可静态完成）：
- [ ] `sources/ukix-xiaohongshu.js` 与 `scripts/xiaohongshu.js` 的 SHA256 仍为 `8ebc2e29…`（或变更后两文件仍字节一致）；
- [ ] 全仓库 grep `"rucu6"`（不区分大小写）命中仍只在两 JS 文件内的 3 处，`Van-ADBlock.sgmodule` 内命中为 0；
- [ ] 全仓库 grep `fetch\(|XMLHttpRequest|\$httpClient|eval\(|import\(|require\(` 在两 JS 文件内无新增命中；
- [ ] 12 条脚本行的 `script-path` 仍全部指向 `VanXQ/sr-moudules` 自有仓库，无上游残留；
- [ ] `Sources.json` 与 provenance 中 RuCu6 条目仍为 `unverified`，未被误写为已验证；
- [ ] （可选）复查 `RuCu6/Loon` 是否恢复可达：若恢复，立即按任务书溯源节重新核查其许可证并更新本报告结论；若仍 404，维持 unverified。

对 (c) 重写完成后的验收（除以上各项把"3 处"改为"0 处"外，另加）：
- [ ] 新文件全文无 `rucu6` / `RuCu6` / `gayhub` 字符串；
- [ ] 新文件全文无 `raw.githubusercontent.com/RuCu6` 引用；
- [ ] `Sources.json` / provenance 的 `original_author`、`modification`、`known_limitations` 已更新为自有重写口径；
- [ ] 哨兵迁移策略已书面写明并实现（旧值处理方式三选一，见 §2.3）；
- [ ] 17 个端点分支均有抓包样本回归夹具，且新旧脚本在同一批样本上的输出 diff 为空（除哨兵键名等有意变更外）；
- [ ] 真机验证：Van 刷 App 逐端点确认（开屏、信息流、视频流、评论区实况照片保存、视频保存、搜索）行为与重写前一致。

---

## 3. jq 转 JS 范围评估（只做范围评估，不实际转换）

### 3.1 计数与来源

- 模块 `[Body Rewrite]` 段位于 `Van-ADBlock.sgmodule` 3842–3904 行；其中小红书 jq 行为 **3869–3903 行，共 35 条**（行 3868 为 `# ---- 小红书·向晚 ----` 注释）。
- 模块内 jq 总计 57 条，小红书占 35 条（其余 22 条为其他 App，不在本报告范围）。
- 来源：35 条与 `sources/Xiangwan-Xiaohongshu.sgmodule` 的 35 条 `http-response-jq` **逐行字节一致**（diff 仅证明模块 3869–3902 行的 34 条与向晚文件前 34 条相同，第 35 条 `payment_marketing` 在模块 3903 行、向晚文件末行，内容相同）。
- 覆盖矩阵已定性：`"12 条 Script + 35 条 jq + Map Local 5 条；jq 在 SR 下无官方确认，重写阶段须转 JS"`；向晚来源标注为"无许可证头"（`auth: ukix MIT（Reukix）；向晚无许可证头`），其原始文件路径未核实（provenance `unverified` 列表）。

### 3.2 逐条摘要（35 条：端点＋变换内容）

端点均指 `http-response-jq` 的 URL 正则所匹配接口；变换内容为 jq 程序的等价描述。

**A 组 · 信息流过滤（11 条）**

| # | 行 | 端点 | 变换内容 |
|---|---|---|---|
| A1 | 3869 | `(edith\|rec\|www)/api/sns/v\d+/homefeed` | 删 `model_type` 以 `live` 开头的项（直播） |
| A2 | 3870 | 同上 homefeed | 删含 `ads_info`、或 `is_ads=true`、或 `recommend.track_id` 含 `pgy`（不区分大小写）的项 |
| A3 | 3871 | 同上 homefeed | 删 `note_attributes` 数组含 `goods\|cooperate\|pgy` 的项 |
| A4 | 3872 | `(edith\|rec\|www)/api/sns/v\d+/localfeed` | 删含 `ads_info` 或 `is_ads=true` 的项 |
| A5 | 3873 | 同上 localfeed | 删 `note_attributes` 含 `goods\|cooperate\|pgy` 的项 |
| A6 | 3874 | `(edith\|rec\|www)/api/sns/v\d+/note/videofeed` | 每项删 `illegal_info`、`note_statement` 字段 |
| A7 | 3875 | 同上 videofeed | 删 `model_type` 以 `live` 开头的项 |
| A8 | 3876 | 同上 videofeed | 删含 `ad` 或 `order_cooperate` 字段的项 |
| A9 | 3877 | 同上 videofeed | 删 `note_attributes` 含 `goods\|cooperate\|pgy` 的项 |
| A10 | 3899 | `rec/api/sns/v\d+/user/followings/dualfeed` | 删 `type` 以 `live` 开头、或 `live` 对象非空的 `note_infos` 项 |
| A11 | 3898 | `live-room/api/sns/v\d+/live/feed/waterfall` | 删 `ads_live=true` 或 `ads_info` 非 `"{}"` 的 `feeds` 项 |

**B 组 · 搜索（6 条）**

| # | 行 | 端点 | 变换内容 |
|---|---|---|---|
| B1 | 3879 | `(so\|edith)/api/sns/v\d+/search/notes` | 只留 `model_type=="note"` 且 `note.note_attributes` 不含 `goods\|cooperate\|pgy` 的项 |
| B2 | 3889 | `edith/api/sns/v\d+/search/trending` | `data.data` 只留 `title`、`type`、`queries`、`hint_word`、`word_request_id` 五键 |
| B3 | 3890 | 同上 search/trending | `data` 只留 `data`、`show_line_cnt`、`template_info`、`data_id` 四键 |
| B4 | 3900 | `search/api/search/fls/placeholder` | `data.placeholder` 置 `[]` |
| B5 | 3901 | `so/api/sns/v\d+/search/recommend` | `data.items` 置 `[]` |
| B6 | 3902 | `www/api/sns/v\d+/tag/ads_engage` | 删 `data.default_img_list` |

**C 组 · 笔记详情 / 组件（6 条）**

| # | 行 | 端点 | 变换内容 |
|---|---|---|---|
| C1 | 3885 | `edith/api/sns/v\d+/note/widgets` | 若 `data.second_jump_bar.type=="ads"`，删 `second_jump_bar` |
| C2 | 3886 | 同上 note/widgets | 删 `goods_card_comment_guide`、`goods_comment_section_card`、`generic.pin_search_highlights`、`widget_list`、`widget_summary`、`widgets_nbb`、`widgets_ncb` 七处 |
| C3 | 3887 | 同上 note/widgets | 全树遍历，删 key 匹配 `^(pgy\|ads\|cooperate)_comment_component$` 的条目（`walk`） |
| C4 | 3884 | `edith/api/sns/v\d+/note/user/posted` | 删 `note_attributes` 含 `goods\|cooperate\|pgy` 的 notes 项 |
| C5 | 3882 | `edith/api/sns/v\d+/content/frame_config` | 删 `data.left_sidebar` |
| C6 | 3883 | `edith/api/sns/v\d+/content/video/get_ads_info` | `data` 置 `{}` |

**D 组 · 系统配置 / 开屏 / 侧边栏（3 条）**

| # | 行 | 端点 | 变换内容 |
|---|---|---|---|
| D1 | 3892 | `edith/api/sns/v\d+/system_service/config` | 删 `data.loading_img`、`splash`、`store`、`home_banner`、`home_top_banner`、`my_banner`、`setting_banner` 七键 |
| D2 | 3893 | `edith/api/sns/v\d+/system_service/splash_config` | `data.ads_groups` 与 `data.bidding_ads` 置 `[]` |
| D3 | 3891 | `edith/api/sns/v\d+/system/service/ui/config` | 个人页侧边栏只留 8 项白名单（`sidebar_config_cart`、`creator_center_profile`、`draft`、`download_profilepage`、`order`、`scan`、`setting`、`wallet`），`divider` 按"仅保留有效分隔符"规则修剪；同时处理 `hierarchy.structure.body` 与 `footer` |

**E 组 · 直播带货 / 营销组件（4 条）**

| # | 行 | 端点 | 变换内容 |
|---|---|---|---|
| E1 | 3878 | `(live-room\|live-mall)/api/sns/red/livemall/app/widgets/v\d+/all_widgets_info` | 删 `widget_code` 含 `COUPON\|LOTTERY\|RED_PACKET\|MARKETING` 的 widgets |
| E2 | 3897 | `live-mall/api/sns/red/livemall/app/marketing/get_config` | 删 `data.coupon_config`、`flash_buy` |
| E3 | 3895 | `live-go/api/sns/red/live/app/v\d+/ecology/inform_card/active_card` | `data.inform_cards` 置 `[]` |
| E4 | 3896 | `live-mall/api/sns/red/live/rank/entrance/list` | `data.entrances` 置 `[]` |

**F 组 · 其他（5 条）**

| # | 行 | 端点 | 变换内容 |
|---|---|---|---|
| F1 | 3880 | `edith/api/im/v\d+/get_banner_list` | `data.banner_info_list` 置 `[]` |
| F2 | 3881 | `edith/api/sns/v\d+/ads/resource` | `data` 置 `[]` |
| F3 | 3888 | `edith/api/sns/v\d+/recommend/user/follow_recommend` | 若 `rec_users` 非空，`data` 置 `{}` |
| F4 | 3894 | `edith/api/usergrowth/task/query` | `taskDetailList` 每项的 `terminalConfig`（JSON 字符串）解析后删 `reminder` 再序列化写回 |
| F5 | 3903 | `www/api/store/jpd/edith/native/payment_marketing` | `data` 置 `{}` |

### 3.3 与现有 12 条 JS 脚本行的重叠分析

12 条脚本行（模块 3920–3931 行，`# ---- 小红书 ----`，3919 行起）覆盖的端点：

| 脚本行 | 端点（pattern 摘要） |
|---|---|
| 3920 | `edith/api/sns/v1/note/(imagefeed\|live_photo/save)` 图片/实况照片水印 |
| 3921 | `edith/api/sns/v1/system/service/ui/config` 整体配置 UI |
| 3922 | `edith/api/sns/v1/system_service/config` 开屏 config |
| 3923 | `edith/api/sns/v2/system_service/splash_config` 开屏 splash_config |
| 3924 | `edith/api/sns/v2/(note/widgets\|user/followings/followfeed)` 详情页小部件、关注页感兴趣的人 |
| 3925 | `edith/api/sns/v4/followfeed` 信息流广告 |
| 3926 | `edith/api/sns/v5/recommend/user/follow_recommend` 详情页感兴趣的人 |
| 3927 | `edith/api/sns/(v1/interaction/comment/video/download\|v5/note/comment/list)` 评论区实况照片水印 |
| 3928 | `edith/api/sns/(v2/note/feed\|v3/note/videofeed)` 图片和视频水印 |
| 3929 | `(edith\|rec)/api/sns/v6/homefeed` 信息流广告 2 |
| 3930 | `(edith\|so)/api/sns/v10/search/notes` 搜索页广告 |
| 3931 | `(edith\|rec\|www)/api/sns/(v4/note/videofeed\|v10/note/video/save)` 视频水印 |

**重叠 15 条**（jq 端点已被某条 JS 行覆盖，但 jq 的过滤条件多为补充/更严）：
- homefeed A1–A3（JS 3929 已做五类过滤；jq 追加 `pgy` track_id 与 `note_attributes` 判定）；
- videofeed A6–A9（JS 3928/3931 已做广告/水印处理；jq 追加 `illegal_info`/`note_statement` 删除、`order_cooperate` 判定、`note_attributes` 判定）；
- search/notes B1（JS 3930 只留 `model_type=="note"`；jq 追加 `note.note_attributes` 判定）；
- system_service/config D1（JS 3922 删 4 键；jq 删 7 键，多 `home_banner`、`home_top_banner`、`my_banner`、`setting_banner`）；
- splash_config D2（JS 3923 把起止时间推到 2090；jq 直接清空两个广告数组——手法不同、目标相同）；
- ui/config D3（JS 3921 只清空 `sidebar_config_cny_2025`；jq 做 8 项白名单修剪——范围不同、目标互补）；
- note/widgets C1–C3（JS 3924 删 7 键；jq 追加 `second_jump_bar` 条件删除与 `walk` 式评论组件清理）；
- follow_recommend F3（JS 3926 按标题 `你可能感兴趣的人` 清空；jq 按 `rec_users` 非空清空——条件不同）。

**jq 独有 20 条**（无 JS 行覆盖，转换后为新增能力）：
- localfeed A4–A5（同城/附近信息流，JS 完全未覆盖）；
- dualfeed A10、waterfall A11；
- search/trending B2–B3、fls/placeholder B4、search/recommend B5、tag/ads_engage B6；
- note/user/posted C4、frame_config C5、get_ads_info C6；
- livemall widgets E1、livemall get_config E2、inform_card E3、rank entrance E4；
- im get_banner_list F1、ads/resource F2、usergrowth task/query F4、payment_marketing F5。

### 3.4 任务书 §8.1 与 compat.md 的结论如何落到这 35 条上

任务书 §8.1 技术优先级（默认工程原则，非性能绝对排名）：

> 1. 精准原生 Rule；2. 精准 URL Rewrite；3. 静态响应改写；4. 原生 JQ 或其他结构化改写能力；5. 简单 JavaScript；6. 复杂 JavaScript；7. Protobuf 或其他复杂二进制处理。

按字面顺序，jq（第 4 级）优先于 JS（第 5–6 级）。但 §8.1 同节明确："实际选择必须结合 Shadowrocket 客户端机制及测试结果。"

`research/compat.md` §5.6.3 的定论（证据冲突后单列）：

> Shadowrocket：**没有官方确认**。Script-Hub README 称"Surge/Shadowrocket 支持 Loon Rewrite Action 的 `response.json.*`……JSON 映射为 Body Rewrite 的 jq"，这是转换器作者的说法，但本调研未找到 Shadowrocket 官方或可验证的社区实测证明 Shadowrocket 原生支持 `[Body Rewrite]` / jq。
> **本调研的定论**：在 Van 的仓库里，**一律用 JavaScript 脚本做 JSON 改写，不用 `[Body Rewrite]` / jq**。理由：脚本路径在四客户端上都有等价物，可审计、可单测；Body Rewrite 一旦在 Shadowrocket 上不被识别，就是静默失效（JSON 原样放过，广告复活），而脚本失效至少会在日志里留下超时/异常痕迹。若日后在真机上证实 Shadowrocket 支持 `[Body Rewrite]`，再由任务书下一阶段评估是否引入。

对照总表（§5.6.9）亦记：`Body Rewrite / JQ | 未证实，仓库内禁用`；检查清单第 14 项：`[Body Rewrite]` / jq 一律不用，JSON 改写已改由 JavaScript 脚本实现；若上游用了 jq，先记录、后重写，不得直搬。

**落到本案的结论：**
- §8.1 的第 4 级（原生 JQ）在 Shadowrocket 下**因机制未证实而不可用**，优先级表在此处让位于 compat.md 的实证定论：35 条 jq 全部须转 JS。
- 现状是这 35 条很可能**已经静默失效**（模块装载时 Shadowrocket 若不识别 `[Body Rewrite]`，整段被忽略，无报错、无日志）。因此当前小红书的实际生效能力只是：12 条 JS ＋ [Rule] ＋ [URL Rewrite] ＋ [Map Local] 5 条。转 JS 不是"等价迁移"，而是**把 20 个独有端点的过滤从"纸面有、实际无"变为"实际执行"**——行为会变，必须按新能力做真机验证，不能只做静态等价检查。
- 另注意 §8.2（最小化 JS 执行）：转 JS 后不要为这 35 条另起第二个脚本重复解析同一响应；应并入现有 `xiaohongshu.js` 的同一分支结构（一次 `JSON.parse`、一次 `JSON.stringify`），否则同一响应会被两个脚本各解析一次，违反 §8.2"多个脚本重复解析同一响应"的禁令。
- 还须注意：现有 JS 的 URL 守卫只放行 `edith|rec|so|www` 四个 host（第 9 行），而 jq 独有端点中有 `live-go`、`live-mall`、`live-room`、`search` 四个 host（E1–E4、A11、B4）。转 JS 时须放宽守卫；MITM 侧这四个 host 已在模块 4052 行 hostname 清单内（`live-go/live-mall/live-room/search.xiaohongshu.com` 均在列），MITM 无需新增，只须确认每个新增 host 都至少被一条实际执行的规则引用（任务书 §8.4：每个 MITM hostname 必须能够对应至少一个实际使用的净化功能——转 JS 后即满足；转换前这四个 host 仅被可能失效的 jq 行引用，处于"有名无实"状态）。

### 3.5 工作量评估

按"逐条转写为 JS 分支、并入现有 `xiaohongshu.js`、配静态自测"估算（不含抓包与真机验证时间）：

| 档 | 条目 | 单条工作量 | 说明 |
|---|---|---|---|
| 简单（置空/删键/简单过滤） | F1、F2、F3、E2、E3、E4、B4、B5、B6、C5、C6、D2（12 条） | 每条约 5–10 行 JS，约 10 分钟 | `setpath`/`delpaths` 的直译；多为 `if (obj?.data) …` 守卫 |
| 中等（数组过滤、条件组合） | A1–A5、A7–A11、B1、C4、D1（15 条） | 每条约 10–20 行 JS，约 20–30 分钟 | `Array.filter` + 正则；A 组多条可与现有 JS 分支合并，边际成本更低 |
| 复杂（嵌套结构/递归/字符串内 JSON） | C3（`walk` 全树遍历）、D3（侧边栏白名单＋`reduce` 修剪）、F4（`terminalConfig` 字符串内 JSON 往返）、B2–B3（`search/trending` 白名单两件套）、C2（七处 `delpaths` 含深路径）、A6（与现有分支的字段删除合并） | 每条约 20–45 行 JS，约 0.5–1 小时 | 须逐行对照 jq 语义；D3 的 `def prune` 含分隔符状态机，最易译错；C3 的 `walk` 须写递归并注意不要误删非目标 key |
| 整合 | 35 条并入现有脚本 | 约 1–2 小时 | 统一守卫、合并同端点分支（如 homefeed/videofeed/widgets 各 3–4 条 jq 并入同一 JS 分支）、统一 `max-size`（现有 12 条行均为 `max-size=2097152`；homefeed/videofeed 大响应须复核该上限是否够用）、更新 `Sources.json`/provenance |

**总量估算：** 纯转写约 **350–550 行新增 JS**（现有脚本 414 行；合并同端点分支后净增约 300–450 行，文件将接近 800–900 行），约 **1–1.5 个专注工作段**（不含抓包与真机验证）。若与 §2.3 的 RuCu6 重写合并做，总量约 700–900 行新 JS，但两件事的前置抓包工作可共用同一批样本。

**不建议的拆法：** 不要把 35 条另写成第二个独立脚本文件。理由：① 同一响应会被两个脚本重复解析，违反 §8.2；② 两个脚本共享 4 个 `$persistentStore` 键的读写时序会变得不可控（现有脚本的实况照片/视频接力依赖单脚本内的执行顺序）；③ 12 条脚本行的 pattern 与新分支的 pattern 会重叠，Shadowrocket 对同一 URL 命中多条脚本行的执行顺序无官方保证。

### 3.6 最高价值与最高风险的条目

**最高价值（按"独有端点 × 流量 × 广告密度"排序）：**
1. **A4–A5 localfeed（2 条）**：同城/附近信息流是 JS 完全未覆盖的 feed 入口，广告密度与 homefeed 同级；转换后直接新增一个 feed 面的过滤。
2. **A1–A3 homefeed 补充（3 条）**：`pgy` track_id 与 `note_attributes` 两类判定是现有 JS 3929 行没有的，homefeed 是最高频接口，边际收益最大。
3. **A7–A9 videofeed 补充（3 条）**：`order_cooperate` 与 `note_attributes` 判定是现有 JS 没有的；视频流是第二高频接口。
4. **B1 search/notes 补充（1 条）**：搜索是高频入口，`note.note_attributes` 判定补上后搜索推广过滤更完整。
5. **C4 note/user/posted（1 条）**：用户主页作品列表的带货过滤，独有端点。

**最高风险（按"误伤正常功能概率 × 难以静态验证程度"排序）：**
1. **F5 payment_marketing（3903 行）**：`/api/store/jpd/edith/native/payment_marketing` 是**支付相关接口**。任务书明确"银行、金融、支付、认证等敏感接口默认禁止 MITM 和响应改写"（§8.4 同款表述见任务书 632 行附近）。该 jq 行把 `data` 整体置 `{}`——若该接口返回的 `data` 里除营销内容外还含支付页必需字段，清空即可能破坏支付流程。且该行在当前疑似静默失效的状态下从未真正执行过，一旦转 JS 就会**首次真正执行**，风险是全新的。建议：转换时**默认不转这条**，或 Van 明确拍板后再单独评估；至少须先抓包确认 `data` 的字段构成。
2. **D3 ui/config 侧边栏白名单（3891 行）**：jq 的 `def prune` 是带分隔符状态机的 `reduce`，且同时改 `componentConfig` 与 `hierarchy.structure.body/footer` 三处。译错一个条件就会误删侧边栏入口（购物车、订单、钱包、设置等均为功能入口，删错即断功能）。须抓包拿到真实 `sideConfigPersonalPage` 结构后逐字段对照。
3. **C3 note/widgets `walk`（3887 行）**：`walk` 递归遍历整棵响应树删 key，正则 `^(pgy|ads|cooperate)_comment_component$` 若在 JS 里写错边界（如漏 `^$` 锚点）会误删名字相近的正常组件；且 `walk` 会访问到 `generic` 等深层节点，须用真实样本回归。
4. **F4 usergrowth/task/query（usergrowth 行）**：`terminalConfig` 是**字符串内嵌 JSON**，须 `fromjson → del(.reminder) → tojson` 往返。字符串转义、非 JSON 的 `terminalConfig` 值、数组为空等情况都须守卫；一旦序列化出错，整条任务数据损坏。
5. **B2–B3 search/trending（3889–3890 行）**：白名单式只留 4–5 个 key。若小红书 App 升级后该接口新增了热搜展示必需的字段，白名单会把新字段一并丢掉（属于"未来脆弱性"），须在转换时注明"白名单须随 App 版本复核"。

### 3.7 哪些须抓包验证响应结构

**全部 35 条都须至少一个真实响应样本**（当前 jq 从未被证实执行过，没有任何一条有可信的运行时基线）。按优先级分三档：

**P0（转 JS 前必须有样本，否则不转）：**
- F5 payment_marketing（支付相关，先确认 `data` 字段构成与是否含支付必需字段）；
- D3 ui/config（确认 `sideConfigPersonalPage.componentConfig` 与 `hierarchy.structure` 的真实结构与 key 全集）；
- C3 note/widgets（确认 `walk` 会触及的 key 全集与 `*_comment_component` 的真实命名）；
- F4 usergrowth/task/query（确认 `terminalConfig` 是否恒为 JSON 字符串、有无非 JSON 值）；
- A4–A5 localfeed（确认 `localfeed` 响应结构与 homefeed 是否同构，`note_attributes`/`ads_info` 字段是否存在）。

**P1（转 JS 时须有样本做回归夹具）：**
- A1–A3、A7–A9（确认 `recommend.track_id`、`note_attributes`、`order_cooperate`、`illegal_info` 的真实出现形态）；
- B2–B3（确认 `search/trending` 的 `data.data` 与 `data` 的 key 全集，白名单外的 key 是否可安全丢弃）；
- E1–E4、A10–A11（直播相关端点，确认 `widget_code`、`ads_live`、`ads_info` 的取值集合）；
- C1–C2、C4–C6（确认 widgets 各字段的真实形态）。

**P2（有样本最好，可用合成样本先行静态自测、真机复核）：**
- F1、F2、B4、B5、B6、D1、D2、F3（置空/删键类，结构简单，合成样本即可覆盖主要分支，但仍须至少一次真机确认"删了之后 App 不报错"）。

**抓包方法建议（供后续阶段参考，不在本报告执行）：** 在 Van 的 iPhone 上开 Shadowrocket 抓包/MITM 日志，正常刷小红书触发各端点后导出响应体；或用现有 JS 脚本临时加 `$notification`/`$persistentStore` 采样（须 Van 批准，因涉及修改脚本）；样本脱敏后存入 `Audit/` 作为回归夹具。注意：抓包本身不改模块，只读响应。

---

## 4. Van 待定事项

以下事项须 Van 拍板，本报告不代定：

1. **RuCu6 引用链的最终定性**：是否接受 (a) 维持原状（引用继续记 unverified，公开仓库继续分发该文件）？还是要求启动 (c) 自有代码重写专项？若选 (c)，哨兵迁移策略三选一（主动重写旧值 / 兼容读旧值一个版本 / 不迁移）亦须一并定。
2. **jq 转 JS 是否立项**：35 条是否全部转 JS？还是先转 A 组（信息流）＋B 组（搜索）等高价值部分，其余暂缓？（建议分批：先 A/B/C 组，E 组直播与 F5 另议。）
3. **F5 payment_marketing 行的去留**：支付相关接口，默认建议不转；是否转、是否保留在模块内，须 Van 单独定。
4. **抓包授权**：为 §3.7 的 P0/P1 样本，是否同意在 Van 的 iPhone 上做一次小红书响应采样（只读响应体、脱敏存档）？采样方式（Shadowrocket 日志导出 vs 临时采样脚本）亦须他定。
5. **(c) 重写与 jq 转 JS 是否合并立项**：两者前置抓包工作可共用；若合并，总量约 700–900 行新 JS，须排进后续阶段计划；若分开做，先做哪一件？
6. **向晚来源的许可证备注**：35 条 jq 的上游向晚模块无许可证头、原始路径未核实；转 JS 时是否以"按本报告逐条表重述需求、自有实现"的方式立项（而非机械翻译 jq 原文），以降低"翻译无许可代码"的争议？建议按后者执行，但须 Van 认可该口径。

---

## 附录：核查命令与证据索引（供复核）

```bash
# 两文件字节一致
sha256sum sources/ukix-xiaohongshu.js scripts/xiaohongshu.js
# 8ebc2e29b48d68200765405b239bc016d73059a391f9d9fcef30b2243d179b15（两文件相同）

# RuCu6 命中（全仓库，非 Audit）：仅两 JS 文件各 3 处
grep -rn -i "rucu6" sources/ukix-xiaohongshu.js scripts/xiaohongshu.js
# 第 2 行头注释；第 246 行读哨兵；第 388 行写哨兵

# 模块内无 RuCu6
grep -c -i "rucu6" Van-ADBlock.sgmodule   # 0

# 无网络请求 / 远程代码加载
grep -n -E "fetch\(|XMLHttpRequest|httpClient|httpRequest|eval\(|import\(|require\(" \
  scripts/xiaohongshu.js   # 无命中（除头注释 URL 与域名正则外）

# 小红书 jq 计数与一致性
sed -n '3869,3903p' Van-ADBlock.sgmodule | grep -c "http-response-jq"   # 35
grep -c "http-response-jq" sources/Xiangwan-Xiaohongshu.sgmodule        # 35
grep -c "http-response-jq" Van-ADBlock.sgmodule                          # 57（全模块）
grep -c "scripts/xiaohongshu.js" Van-ADBlock.sgmodule                    # 12（脚本行）
```

证据文件索引：
- `Audit/provenance-2026-12-10.json`：`records[17]`、`records[29]`、`unverified[0]`（RuCu6/Loon 404，2026-12-10 核查）
- `Audit/Sources.json`：`"RuCu6/Loon": "unverified"`；ukix-xiaohongshu 条目（`original_author: Reukix（引用 RuCu6/Loon）`）
- `Audit/Reports/phase1-audit-2026-12-10.md` §2、§4（ukix 引用链初审、check.py 第 8 项未含 RuCu6 的说明）
- `Audit/Reports/phase4-report-2026-12-10.md` §110（两文件 SHA 未动，RuCu6 引用链留第五阶段）
- `Audit/coverage-matrix.json` 小红书条目：`12 条 Script + 35 条 jq + Map Local 5 条；jq 在 SR 下无官方确认，重写阶段须转 JS`
- `research/compat.md` §5.6.3（Body Rewrite/JQ 定论：仓库内一律用 JS）、§5.6.9 对照总表、检查清单第 14 项
- 任务书 §8.1（技术优先级）、§8.2（最小化 JS 执行）、§8.4（最小化 MITM 开销）、许可证核查节（"对于无许可证、来源不明或明确限制修改再分发的资源，不得直接进入公开生产仓库"）
