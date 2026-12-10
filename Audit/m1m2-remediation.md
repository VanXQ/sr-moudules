# M1＋M2 整改（2026-12-10）

第十阶段安全审计（`Audit/phase10-security.md` §10）新增中风险 M1、M2。Van 2026-12-10 15:13 接受建议、要求开始动手。本轮只做 M1＋M2 两项；其余待定项（fail-open P0–P3、G1/G2 等）未动，仍只作提案。

## 0. 结论

- **M1 已闭环**：微博 `weibo_main.js` 的 Env 类已替换为最小实现，远程执行面彻底删除；Mock 容错 harness 复跑，微博 16 用例 6/16、全量 76/95，与改前基线一字不差，fail-open 状态没有变差。
- **M2 已闭环**：两条银行交易端点 URL Rewrite 已删除（默认建议，无保留理由）；合集 3,887 → 3,885 行，Base 3,047 → 3,045 行；MITM（875 host）、[Rule]、其余各段零变化。
- `build.py` 3 次运行输出字节一致，`check.py` ALL CHECKS PASSED（1 条预期内 warning）。新 commit 自动进入已开的 PR #1（未合并）。

## 1. M1 — 微博 Env 类远程执行面删除

### 1.1 调用情况核实（改前，独立 grep 复核第十阶段结论）

热路径实际使用的 Env 方法只有 3 个：

| 方法 | 调用点 | 用途 |
|---|---|---|
| `$.getdata('mainConfig')` | `weibo_main.js:4` | 读持久化配置 |
| `$.getdata('itemMenusConfig')` | `weibo_main.js:5` | 读持久化配置 |
| `$.done({ body })` | `weibo_main.js:720` | 返回处理后的响应 |

其余 Env 方法在热路径中 0 调用（全文件除定义外无调用点）：

| 方法 | 状态 | 说明 |
|---|---|---|
| `runScript(t, e)` | 删除 | 向 BoxJS httpapi `http://<host>/v1/scripting/evaluate` POST `{script_text, mock_type:"cron"}` 并带 `X-Key`；`host`/`key` 来自 `$persistentStore` 的 `@chavy_boxjs_userCfgs.httpapi`（`key@host` 形）。未被调用，但一旦被调用即为远程执行面 |
| `getScript(t)` | 删除 | 任意 URL GET |
| `get(t, e)` / `post(t, e)` | 删除 | 通用出站方法（`$httpClient` / `$task.fetch` / Node `got` 三分支） |
| 内层 `class s`（`send` / `get` / `post`）及 `this.http` | 删除 | 仅供 `getScript`/`runScript` 间接使用；热路径无 `$.http` 引用 |
| `initGotEnv` | 删除 | Node `got` / `tough-cookie` 初始化，仅供 Node 分支 |
| `loaddata` / `writedata` | 删除 | Node `box.dat` 文件存储，仅供 Node 分支 |
| `toObj` / `toStr` / `getjson` / `setjson` | 删除 | 未被调用的 JSON 辅助方法 |
| `time` / `queryStr` / `msg` / `logErr` / `wait` | 删除 | 未被调用的辅助方法（`logErr` 仅被 `runScript` 的 catch 与 Node 错误分支调用） |
| `isShadowrocket` / `isStash` | 删除 | 未被调用的环境检测 |

### 1.2 保留的最小实现

改后 Env（`sources/weibo_main.js:707–772`，可读形式，不再是单行压缩）：

- 保留：`constructor`、`isNode`、`isQuanX`、`isSurge`、`isLoon`、`lodash_get`、`lodash_set`、`getdata`、`setdata`、`getval`、`setval`、`log`、`done`。
- `getdata` / `setdata` / `getval` / `setval` / `lodash_get` / `lodash_set` / `log` 的逻辑与改前一字不差（逐行对照）。
- `getval` / `setval` 的 Node 分支改写：不再调用已删除的 `loaddata` / `writedata`，改为回退到内存 `this.data`（`this.data && this.data[t] || null`）。本脚本只在 Shadowrocket 内运行（Surge 路径：`$persistentStore`），Mock harness 同样走 Surge 路径（`$httpClient` 已定义、`$task`/`$loon`/`module`/`require` 均未定义），两处行为与改前一致；Node 的 `box.dat` 文件存储支持随之取消。
- `done` 的 Node 分支（`process.exit(1)`）一并删除；Surge / QuanX / Loon 分支不变。
- 入口逻辑（`eval(method)` 路由表、`JSON.parse(body)`、各 handler、`$.done({body})`）未动。L1（`eval(method)`）不在本轮范围。

### 1.3 分叉点

- 来源：上游 zmqcherish/proxy-script 的 `weibo_main.js`（HEAD `1d9f51bc`，无许可证）。
- 分叉：本次改写后，`sources/weibo_main.js` 与 `scripts/weibo_main.js` 与上游不再同步；后续上游更新不得直接覆盖，须重新走差分审计。
- 记录位置：本文件；`THIRD_PARTY_NOTICES.md` 的 zmqcherish 条目（分叉行）；`Audit/Sources.json` 的 `weibo_main.js` 条目（`modification`、`sha256`、`known_limitations` 已更新）。
- `sources/weibo_launch.js` 未动（无 Env 类）。

### 1.4 复跑验证（第九阶段 Mock 容错 harness）

基线：`Audit/m1m2-work/baseline-results.json`（第九阶段 `results.json` 原件，生成于 2026-12-10T05:47:49Z）。改后复跑：微博 16 用例（`--only wbm`）＋全量 95 用例；复跑明细见 `Audit/m1m2-work/post-results-wbm.json`、`post-results-full.json`。

| 范围 | 改前基线 | 改后复跑 | 是否变差 |
|---|---|---|---|
| 微博 `weibo_main.js`（wbm-01~16） | 6/16 PASS，FAIL：wbm-06、07、08、09、10、11、12、13、15、16 | 6/16 PASS，FAIL id 一字不差 | 否 |
| 全量（9 脚本 95 用例） | 76/95 PASS，FAIL 19 项 | 76/95 PASS，FAIL id 一字不差 | 否 |
| 出站调用（`httpCalls`） | 微博 0，全量 0 | 微博 0，全量 0 | 否 |
| `$done` 调用次数 / 返回摘要 | 与基线逐项一致 | 逐项一致 | 否 |

10 项 wbm FAIL 是改前已有的 fail-open 缺陷（H1，未在本轮范围；P0 修复待 Van 另批），不是本次改动引入。`node --check sources/weibo_main.js` 通过。

### 1.5 改后残留面核查（全仓库 9 脚本）

- `runScript` / `getScript`：仅 `scripts/weibo_main.js` 头部注释（删除记录文字）各 1 处，无可执行代码；其余 8 脚本 0 处。
- `$task.fetch`：`youtube.request.js`、`youtube.response.js` 各 1 处——均为 Maasea Env 类定义内的 QuanX 分支（定义、零调用；热路径不触发），与 M1 无关，油管脚本冻结、未动。
- `require(`：9 脚本全部 0 处。`$httpClient.get/post` 调用：9 脚本全部 0 处。

## 2. M2 — 两条银行交易端点 URL Rewrite 删除

### 2.1 定位

| 规则 | 改前模块位置 | 来源 |
|---|---|---|
| `^https?:\/\/yunbusiness\.ccb\.com\/clp_service\/txCtrl\?(?:[^#?&]+&)*txcode=A3341A00(2|9) - reject-200` | 合集:2385，Base:1955 | `sources/adlite.module:164`（[URL Rewrite]）与 `reference/adultramax.module:2962`（[URL Rewrite]）字节一致，去重后剩 1 条 |
| `^https?:\/\/mbank5\.jsbchina\.cn:443 - reject-dict` | 合集:2885，Base:2408 | `reference/adultramax.module:3362`（[URL Rewrite]） |

### 2.2 性质核实与删除理由

- `txCtrl`（交易控制）＋`txcode=A3341A00(2|9)` 是建行交易端点命名，不是广告端点命名；上游 adultramax 对同一 host 的 `txCtrl` 另有 `ccblife` http-response 脚本（`reference/adultramax.module:6931`，txcode SB16/C147/MB22 等、第三方 script-path，本项目未收），即上游也是按 txcode 选择性处理、而非整端点 reject；本项目的 blanket `reject-200` 无选择性。
- `mbank5.jsbchina.cn:443` 是裸 host＋端口、无路径，即整 host reject；若生效，将阻断江苏银行手机银行全部流量。
- 缓解现状已核实：两 host 均不在本模块 [MITM] 内（全模块 grep 0 命中），故两规则对 https 流量当前实际不生效，风险为潜在而非现实。两 host 不进 MITM 的机制是 denylist：`mitm-dropped.txt` 第 41 行 `mbank5.jsbchina.cn`（bank 关键词）、第 76 行 `yunbusiness.ccb.com`（ccb 关键词）。删除规则后，denylist 条目保留，仍防将来误补 MITM。
- 结论：无保留的实质理由，按默认建议删除。银行交易端点不应出现在去广告模块里。

### 2.3 实施方式

- 未直接改上游源文件（`sources/adlite.module`、`reference/adultramax.module` 保持原样，下次上游同步不受影响）。
- 在 `build.py` 的 [URL Rewrite] 装配段、phase6-cleanup 之后新增 `PHASE_M2_URLRW_DROPS`（精确字符串匹配＋断言，各恰好出现一次，与 phase6-cleanup 同一做法）。构建日志：`[m1m2] [URL Rewrite] 1530 -> 1528 (net -2, expected -2)`。
- 转义注意：两行在源文件中使用单反斜杠转义（`\/`、`\.`）；初版误写双反斜杠致断言 0 命中、构建失败，已按实测字节纠正（`Audit/m1m2-work/build-run1.log` 末尾可见该次失败记录，构建本身未写出任何产物）。

### 2.4 diff 核对（改前 = 远端 dev/v2-rebuild 顶端 c3f4ea79 的文件，SHA 已核对一致）

| 文件 | 变化 | 其余内容 |
|---|---|---|
| `Van-ADBlock.sgmodule` | 仅删 2 行（2385 txCtrl、2885 mbank5） | 其余 3,885 行一字不差 |
| `Van-Base.sgmodule` | 仅删 2 行（1955 txCtrl、2408 mbank5） | 其余 3,045 行一字不差 |
| `Van-AppCleanup.sgmodule` | 0 变化（SHA 不变） | — |
| `Van-YouTube.sgmodule` | 0 变化（SHA 不变） | — |
| `mitm-dropped.txt` | 0 变化（SHA 不变） | denylist 两行保留 |
| `scripts/weibo_main.js` | 仅 Env 替换（1 行 → 66 行，见 §1） | 其余 718 行一字不差（单 hunk `707c707,772`） |

## 3. 改动文件清单（本次推送）

| 文件 | 变化 |
|---|---|
| `sources/weibo_main.js` | M1：Env 最小化（719 → 784 行） |
| `scripts/weibo_main.js` | 同上（build.py 原样复制；SHA `806263b9…`） |
| `build.py` | M2：新增 `PHASE_M2_URLRW_DROPS` |
| `Van-ADBlock.sgmodule` | M2：3,887 → 3,885 行（SHA `ed1d4378…`） |
| `Van-Base.sgmodule` | M2：3,047 → 3,045 行（SHA `be1d2a3e…`） |
| `THIRD_PARTY_NOTICES.md` | M1 分叉记录 |
| `Audit/Sources.json` | M1：`weibo_main.js` 条目（`modification`、`sha256`、`known_limitations`） |
| `Audit/m1m2-remediation.md` | 本文件 |
| `Audit/Reports/m1m2-report-2026-12-10.md` | 本轮阶段报告 |

不推送：`Audit/m1m2-work/`（基线/复跑明细、构建日志、改前改后副本）、`Audit/phase9-proposals/failopen-harness/results.json`（复跑后已恢复为第九阶段原件，一字未动）、`build.log`、`__pycache__`、`local-agent-prompt.md`。

## 4. 测试结果

- `python3 build.py`：3 次运行，exit 均为 0，输出字节一致（4 模块＋`mitm-dropped.txt` SHA 一字不差）。
- `python3 check.py`：ALL CHECKS PASSED（1 条预期内 warning：合集头 3 个携程开关无引用）；等价性 7 项全过；MITM 875 host 不变；denylist 扫描 clean；无残留上游 script-path。
- Mock harness：见 §1.4（wbm 6/16、全量 76/95，与基线一字不差；出站调用全量 0）。
- `node --check sources/weibo_main.js`：通过。

## 5. 未动范围与待定

- 其余待定项（fail-open P0–P3、G1/G2 授权口径、Bilibili P0、§5.4 九条、滴滴/微博/携程/小红书待定项、双语字幕、URL 清理 Tier 2、S1 工具与 Actions、拆分粒度后续、54 条盗版站 302、Bilibili 8 行、max-size、L3669/L3670、check.py 补检查、真机 44 项）全部未动，仍只作提案。
- 真机验证全部未做；Van 的合集试用反馈未到。
- PR #1（dev/v2-rebuild → main）已开、未合并；本轮新 commit 自动进入 PR #1，未合并。
- 本轮无新增待 Van 定的事项；M1/M2 已闭环。
