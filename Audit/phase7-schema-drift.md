# 第七阶段：S1 Schema 漂移检测设计

- 日期：2026-12-10
- 针对：第六阶段审计严重项 **S1 — Schema 冻结且无失效告警**（`Audit/phase6-youtube-response-audit.md` §6、§8）
- 权威依据：项目执行任务书 §9（fail-open）、§10（供应链安全）、§11（授权溯源）、§16（安全更新及 GitHub 自动化）
- 性质：只出设计与候选工具，不改任何生产文件。本文件不改动 `Van-ADBlock.sgmodule`、`scripts/`、`sources/`、`build.py`、`check.py`；未运行 `build.py`；未做 git 操作；未推送；未给 Van 发消息。

## 0. 结论摘要

S1 的本质是：**检测只能做到“冒烟报警”，做不到“证明没漂移”**。冻结的 `youtube.response.js`（Maasea 2026/7/19 构建，SHA256 `f98483d5…`）解的是 Protobuf 二进制，而在无 Van 设备、无登录态的条件下，任何外部检测只能拿到 JSON 形态的公开响应——JSON 里看不到 Protobuf 字段号与 wire type，看不到 `get_setting` / Shorts / onesie 路径，也看不到真机上的去广告与后台播放实效。

因此本阶段交付两件候选工具，各司其职：

| 候选 | 形态 | 定位 |
|---|---|---|
| (a) 本地定时检查工具 | `Audit/phase7-proposals/yt_schema_drift_check.py`（Python 3，纯标准库） | 人工定期跑，或放进任何定时器；出 JSON 报告与基线比对 |
| (b) GitHub Actions 定期检测工作流草案 | `Audit/phase7-proposals/yt-schema-drift.yml`（DRAFT，未安装） | 每周一自动跑 (a)；只读权限；失败即告警；**不自动部署、不自动建 issue、不自动合并** |

取舍（写在前面）：

- **选 (a) 为主**：零部署成本、立刻可用、不依赖仓库配置、Van 的 Mac 或任何一台机器都能跑；缺点是靠人记得跑。
- **(b) 为辅**：解决“靠人记得跑”的问题；缺点是需要把文件放进 `.github/workflows/`（须 Van 批准），且 GitHub Actions 的运行环境同样是无登录态的数据中心出口，检测能力与 (a) 完全相同——**它不比 (a) 多检出任何东西**，只是定时化。
- **组合建议**：先用 (a)，跑顺、基线稳定后再由 Van 定是否安装 (b)。不要为了自动化而自动化：(b) 的唯一增量价值是定时提醒。
- **两者都不是银弹**：见 §4 的“不能检什么”清单。一次 PASS 不等于 schema 没变；一次 FAIL/WARN 也不等于脚本已失效——它只是一个需要人工复核的触发器，最终仲裁永远是真机对照（广告是否回来、后台播放是否还在）。

## 1. 冻结事实（复述，不重新审计）

- 构建时间戳：`// Build: 2026/7/19 16:16:39`（`scripts/youtube.response.js` 第 1 行）。
- SHA256：`f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`（`scripts/` 与 `sources/` 两份一致，phase 6 已核实）。
- 上游 Maasea/sgmodule HEAD：`65075cdb388fc5e3094afd7e7314c67b243f3525`，2026-07-19T08:33:52Z，`#100 fix ad judgment`（本阶段用 GitHub API 实时复核，仍是 HEAD，无移动）。
- 83 个消息类型、字段号与字段类型全部冻结在 2026/7/19 的 YouTube 服务端形态；关键字段号：`PlayabilityStatus.pictureInPictureRender` 21、`backgroundPlayerRender` 11、`pictureInPictureAbility` 151635310、`backgroundAbility` 64657230、`mediaHotConfig` 138536474；`get_setting` 的 `categoryId` 10135、`clientSettingEnum item` 151。
- 静默失效四种形态（phase 6 §6.2）：新增字段（漏删）、字段改名但号不变（改错位置）、字段改语义（误判/漏判）、字段号复用改 wire type（整端点 fail-open）。前三种无任何报错；第四种只有 `console.log`。

## 2. 检测原理

检测分三层，每层只能看到一部分：

| 层 | 信号源 | 能看到 | 看不到 |
|---|---|---|---|
| L1 本地完整性 | `scripts/youtube.response.js` 的 SHA256 与 Build 注释 | 本地文件是否被人/流程改过（与 phase 6 审计基线比对） | YouTube 侧的任何变化 |
| L2 上游移动 | GitHub API：Maasea/sgmodule HEAD commit | 上游是否出了新构建（新构建＝可能含 schema 更新，需重新审计） | 上游新构建到底改了什么字段（须拉取 diff 人工看） |
| L3 公开响应形态 | YouTube 公开 watch 页 `ytInitialPlayerResponse`＋公开 Innertube browse/search（均无登录） | 端点是否还活着、顶层结构是否还在（`playabilityStatus` / `streamingData` / `playbackTracking` / `captions` / `twoColumnBrowseResultsRenderer` / `twoColumnSearchResultsRenderer`） | Protobuf 字段号、wire type、字段语义、`get_setting` / Shorts / onesie、真机实效 |

L3 的关键诚实点：**它检的是 JSON 形态，不是 Protobuf schema**。JSON 的字段名（如 `playabilityStatus`、`adPlacements`）与 Protobuf 字段名同源，所以“顶层结构大改”能被 L3 抓到；但“字段号复用”“字段改语义”这类真正致命的漂移，L3 完全看不见。L3 的 PASS 只能说“今天 YouTube 还长这个样子”，不能说“冻结脚本今天还能解码”。

## 3. 候选工具 (a)：本地定时检查工具

文件：`Audit/phase7-proposals/yt_schema_drift_check.py`（v1.0.0，Python 3，纯标准库，无第三方依赖，无凭证、无 Cookie、无 Token、不读 Van 的任何数据）。

### 3.1 检查项（6 项）

| # | 检查 | 方法 | 判定 |
|---|---|---|---|
| 1 | local-integrity | SHA256 对 `scripts/youtube.response.js`，比对钉住的 `f98483d5…`；解析 `// Build:` 注释 | 不一致 → FAIL（文件已变，须重新审计）；一致 → PASS |
| 2 | upstream-maasea | GitHub API 取 Maasea/sgmodule HEAD，与钉住的 `65075cd` 比对 | 移动 → WARN（可能有新构建，拉取后人工审计，绝不自动合并）；未动 → PASS |
| 3 | player-shape:watch-page | 取公开 watch 页（默认 `dQw4w9WgXcQ`），解析 `ytInitialPlayerResponse`，核 `playabilityStatus.status == OK` 与 `streamingData` / `playbackTracking` / `captions` 是否在 | status 非 OK → WARN（先换公开视频复核）；稳定键缺失 → WARN；`adPlacements` 只记录、不判定（见 §3.2） |
| 4 | browse-shape:innertube | 公开 Innertube browse `FEwhat_to_watch`，核 `twoColumnBrowseResultsRenderer` 与树内 `richItemRenderer` / `richSectionRenderer` | 壳缺失 → FAIL；条目类型全无 → WARN |
| 5 | search-shape:innertube | 公开 Innertube search，核 `twoColumnSearchResultsRenderer` / `sectionListRenderer` | 壳缺失 → FAIL；缺 `sectionListRenderer` → WARN |
| 6 | player-shape:innertube-direct | 直接调 Innertube player 端点 | **仅 INFO，永不 FAIL**（见 §3.3） |

退出码：0＝无 FAIL；1＝有 FAIL（漂移或本地文件已变）；2＝基础设施错误（网络等）；3＝用法错误。

用法：`--help`、`--dry-run`（只打印计划，不联网）、`--live`（跑检查）、`--json`（机器可读报告）、`--save-baseline PATH` / `--compare-baseline PATH`（基线比对）、`--video-id`（换公开视频）、`--module-root`（指定工作区根）。

### 3.2 `adPlacements` 为什么只记录、不判定

实测发现（2026-12-10，同一视频 `dQw4w9WgXcQ`、同一天、数分钟间隔）：一次 watch 页返回 `adPlacements`（1 条），另一次返回的 `ytInitialPlayerResponse` 里根本没有 `adPlacements` 键。原因是**该次浏览有没有广告中标，取决于广告竞价，不是 schema**。因此：

- `adPlacements` 出现＝确认该字段今天还存在（弱阳性信号）；
- `adPlacements` 缺失＝什么都证明不了（可能只是这次没广告）；
- 把它当 FAIL/WARN 条件会制造大量误报，误报一多，人就会无视真正的告警。

脚本因此只把它写进 detail 文本，不参与判定。第一版曾把它判 WARN，实测后已修正（见 §6 测试记录）。

### 3.3 直接 Innertube player 端点为什么只能 INFO

2026-12-10 实测：从本机（数据中心出口）直接调 `youtubei/v1/player`，WEB / WEB_REMIX / ANDROID / IOS 四种客户端、加 `racyCheckOk` / `contentCheckOk` / `playbackContext` 后，**全部视频一律返回 `UNPLAYABLE / "The page needs to be reloaded"`**，无 `streamingData`、无 `adPlacements`。而同一视频的公开 watch 页 HTML 正常返回 `status OK` 的 `ytInitialPlayerResponse`（含 `adPlacements`、`streamingData`、`playbackTracking`、`captions`）。

最可能的解释是出口 IP 被 YouTube 视为数据中心/自动化流量（直接 player 端点比 watch 页更严格）。这意味着：**这条探针无法区分“schema 漂移”和“出口被限流”**，判 FAIL 只会误报。因此它只记录状态，永不 FAIL；真正的 player 形态信号走 watch 页。

### 3.4 基线机制

- `--save-baseline` 把本次 6 项检查的 status＋detail 写成 JSON；`--compare-baseline` 逐项比对 detail 文本，输出变化行。
- 基线文件**不进仓库**（它是运行产物，不是源码）；建议存在跑检查的那台机器上，或随 drift 报告 artifact 保存。
- 注意：基线比对是“文本变化检测”，不是“语义漂移检测”——detail 里的时间戳类噪音已刻意排除（detail 只含结构性结论，不含时间），但 `adPlacements` 的有无仍会进 detail，属于已知噪音，见 §3.2。

## 4. 不能检什么（诚实清单，脚本每次运行都会打印）

1. **Protobuf 字段号 / wire type**：JSON 响应里不可见。字段号复用改 wire type 会导致整端点 fail-open，而本工具完全看不见——这是最大的盲区。
2. **字段语义**：`isAd`、`eml`、`pagead` 改含义但保名字，工具只看键在不在，看不出含义变了。
3. **`get_setting`**：`categoryId` 10135 / `item` 151 需 App 客户端；无登录态的公开请求拿不到设置响应。
4. **Shorts `reel_watch_sequence`**：`isAd` 判定需 App 客户端；公开 Innertube 拿不到。
5. **`get_watch` / `config` / `log_event`**：onesie hot config 需 App 客户端。
6. **真机实效**：去广告是否还在工作、后台播放是否还在工作，只能真机看。
7. **上游新构建的内容**：L2 只能发现“上游动了”，新构建改了哪些字段须拉取后人工 diff。

推论：**本工具的 PASS 不是“脚本仍有效”的证明**；它的价值在于把“上游动了”和“顶层结构大改”这两类可观测信号变成定时告警，把 S1 从“完全静默”降级为“部分可观测”。最终仲裁仍是 Van 在真机上的观察（广告是否回来、后台播放是否还在），与 phase 6 §6.4 的征兆清单对照。

## 5. 候选工具 (b)：GitHub Actions 定期检测工作流草案

文件：`Audit/phase7-proposals/yt-schema-drift.yml`（**DRAFT，未安装**；若批准，落点为仓库根目录 `.github/workflows/yt-schema-drift.yml`）。

- 触发：每周一 03:00 UTC（11:00 CST）＋手动 `workflow_dispatch`。
- 权限：`contents: read`，仅此一项；无写权限、无 secrets。
- 三个第三方 Action 全部钉死完整 commit SHA（2026-12-10 经 GitHub API 实时核实；合并前须重新核实，SHA 会随大版本切割而变）：
  - `actions/checkout@v4` → `11d5960a326750d5838078e36cf38b85af677262`
  - `actions/setup-python@v5` → `a26af69be951a213d495a4c3e4e4022e16d87065`
  - `actions/upload-artifact@v4` → `ea165f8d65b6e75b540449e92b4886f43607fa02`
- 步骤：checkout → setup-python 3.12 → 运行 (a)（`--live --json`）→ 始终上传 drift 报告 artifact（保留 30 天）。检查返回 1 即 job 失败，失败本身就是告警。
- **明确不做的事**（任务书 §16 红线）：不自动部署、不自动提交基线回仓库（那需要写权限，本草案不给）、不自动建 issue（草案里有一段注释掉的可选步骤，启用它需要 `issues: write`，须 Van 另行批准）、不自动合并、不执行任何上游代码（job 只跑仓库内的检查脚本；检查脚本只取公开 YouTube 页面与公开 GitHub API，不发凭证）。
- 已知局限：Actions 运行器同样是无登录态的数据中心出口，检测能力与 (a) 完全相同；它的唯一增量价值是“不用人记得跑”。另：工作流跑在公开仓库上，drift 报告 artifact 不含任何敏感内容（公开视频 ID、公开响应结构、公开 commit SHA），可公开。
- YAML 已验证：`yaml.safe_load` 解析通过；触发器、权限、4 个步骤、10 分钟超时均核实无误（`on` 键按 YAML 1.1 解析为布尔 True 是已知解析 quirks，GitHub Actions 可正常处理）。

## 6. 测试结果（静态/模拟验证，未做真机验证）

测试环境：Muse VM，Python 3.12.3，2026-12-10。

| 测试 | 命令 | 结果 |
|---|---|---|
| `--help` | `python3 yt_schema_drift_check.py --help` | 通过：完整用法输出，退出 0 |
| `--dry-run` | `python3 yt_schema_drift_check.py --dry-run` | 通过：打印 6 步计划＋7 条 NOT CHECKABLE，不联网，退出 0 |
| 无参数 | `python3 yt_schema_drift_check.py` | 通过：打印用法＋提示，退出 3 |
| `--live`（第一轮，旧版） | `python3 yt_schema_drift_check.py --live` | **暴露两个 bug**（见下），退出 1 |
| `--live`（修正后） | 同上 | 通过：6 项 5 PASS＋1 INFO，退出 0（详见 §6.1） |
| `--live --json`＋基线往返 | `--live --json --save-baseline` 后 `--live --compare-baseline` | 通过：JSON 报告 6 项＋7 条 not_checkable；二次运行比对无 diff，退出 0 |
| `py_compile` | `python3 -m py_compile yt_schema_drift_check.py` | 通过 |
| 工作流 YAML 解析 | `yaml.safe_load` | 通过（触发器/权限/步骤/超时均核实） |

### 6.1 修正后 `--live` 实测输出（2026-12-10）

```
result: OK
[PASS] local-integrity: SHA256 matches pinned value; Build 2026/7/19 16:16:39
[PASS] upstream-maasea: HEAD still 65075cdb388f (2026-07-19T08:33:52Z); no upstream movement
[PASS] player-shape:watch-page: status OK; adPlacements=absent (no ad served for this view -- not a drift signal); streamingData=present; playbackTracking=present; captions=present
[PASS] browse-shape:innertube: twoColumnBrowseResultsRenderer present; richItemRenderer=False, richSectionRenderer=True
[PASS] search-shape:innertube: twoColumnSearchResultsRenderer + sectionListRenderer present
[INFO] player-shape:innertube-direct (INFO only): direct innertube player status='UNPLAYABLE' -- expected from datacenter egress; use the watch-page check instead, not a drift signal
```

附注：browse 首页首屏只有 `richSectionRenderer`、无 `richItemRenderer`（须翻页/展开才出现），脚本接受两者任一存在即 PASS；search 首屏 26 条里出现的是 `officialCardViewModel` / `gridShelfViewModel` / `shelfRenderer` 等新形态 ViewModel——这是 Web JSON 形态，与 App 的 Protobuf 形态未必一一对应，脚本只核对壳结构，不深究条目类型。

### 6.2 第一轮实测暴露并已修复的两个问题

1. **路径 bug**：`--module-root` 默认值算错一层（`Audit/` 当成了工作区根），`local-integrity` 报 `missing file` FAIL。已修复为 `here.parent.parent.parent`，修正后 PASS。
2. **`adPlacements` 误判**：第一版把 `adPlacements` 缺失判 WARN；实测同一视频数分钟内一次有、一次无（广告竞价导致），证明它不是漂移信号。已改为只记录、不判定（见 §3.2）。

两个 bug 都是被实测抓出来的，不是靠想的——这正是“候选脚本须真实可跑”的意义。

## 7. 运行建议与告警后的人工流程

- **频率**：本地 (a) 每周跑一次即可（与 (b) 的周一 cadence 对齐）；上游 Maasea 已停滞近 5 个月，YouTube 服务端结构也不会天天大改；跑得太勤只会积累 `adPlacements` 噪音。
- **告警后流程**（任一 FAIL/WARN 出现时）：
  1. 先复核：换 `--video-id` 重跑一次，排除单个视频受限/单次网络抖动；
  2. 再看 L2：上游是否移动——若移动，按任务书 §16 流程走（拉取候选资源 → 固定 SHA → 生成差异 → 授权核查 → 安全审计 → 适配 → 测试 → 候选 PR → 人工审核 → 真机验收），**绝不自动合并**；
  3. 再对照 phase 6 §6.4 征兆清单：在真机上看广告是否回来、后台播放开关是否还在；
  4. 若确认漂移：S1 的根治仍是重写脚本（新 schema 重新生成 Protobuf 定义），检测工具本身修不了漂移。
- **不建议**：把检查频率提到每天（噪音↑、价值不↑）；把 FAIL 接到自动回滚/自动换脚本（违反任务书 §10.2 禁止自动部署）；用 Van 的登录态跑检查（会把账号 Cookie 卷入检测流程，违反最小权限，且登录态本身会改变响应形态）。

## 8. 未做事项

- 未安装工作流草案到 `.github/workflows/`（须 Van 批准后由后续阶段做）。
- 未做真机验证（本任务不做真机验证；检测工具的真机仲裁价值只能由 Van 的使用反馈验证）。
- 未核实 GitHub Actions 运行器出口访问 `youtube.com` 是否与本机一致（若 Actions 出口也被限流，watch 页检查可能 FAIL——届时应在工作流里把该检查降级为 WARN，或改用 Innertube browse/search 为主信号；安装后第一次运行须人工看结果再定）。
- 未把基线文件纳入版本管理（有意为之，见 §3.4）。
