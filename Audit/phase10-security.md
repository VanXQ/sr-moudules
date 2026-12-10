# 第十阶段 · 最终安全审计报告

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第十阶段（安全审计、回归测试、更新机制、维护文档及 GitHub PR）之安全审计部分；**只审计、不改生产模块**
- 分支：`dev/v2-rebuild`（顶端 `951f496d`，第九阶段终态）
- 权威依据：项目执行任务书 §10（供应链安全硬性红线）、§11（授权溯源）、§17.5（安全审计报告结构）
- 审计对象：`~/workspace/shadowrocket-module/`（staging 目录，非 git 仓库）内 4 个生产模块 + `scripts/` 内 9 个脚本 + `sources/` 参考副本 + `build.py` / `check.py`
- 审计方法：逐项实测。`check.py` 重跑通过（ALL CHECKS PASSED，1 条预期内 warning）；自写测量脚本 `Audit/phase10-work/phase10-audit.py`；复核脚本为第九阶段脚本的逐字副本（`phase10-verify-mask.py`、`phase10-mitm.py`，输出见 `Audit/phase10-work/`）。
- 生产模块零改动证明：审计前后 4 个模块 SHA256 与第九阶段基线一致——合集 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`、Base `4a2c20b181805425b542c6d949ca9dbff994fcd07462a3defd00d012ef2c8308`、AppCleanup `8fb4d5ef8ab81e87d47c0b3b75d5abd3d31234891764b5fb47185e305c14e451`、YouTube `3bd92c3b7567aed91ddf92e3ce3997d99eee925477673e28bc262b04f7ad858b`。

## 0. 结论先行

- **供应链（§10.1）通过**：48 条 script-path 全部指向自有仓库 `raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/`，0 例外；9 个 staged 脚本全部存在且与 `sources/` 字节一致；模块与脚本中无第三方动态脚本引用（恒电行已于第八阶段删除；kelee.one、Worker 重定向均已确认无残留）。
- **主动网络请求：热路径为 0**。9 个脚本的热路径均不发起任何出站请求（第九阶段 Mock 11 个油管用例全程记录为 0，本次静态复核一致）。唯一的出站能力是微博 `weibo_main.js` 第 707 行 Env 类内未被调用的死代码（`$httpClient` / `$task.fetch` / `runScript`），见 M1。
- **MITM 通过**：合集 875 个 host（874 正 + 1 排除项）；三拆分模块并集 == 合集、两两不交；76 个银行/支付/金融/微信安全域名全部不在 MITM 内（与 `mitm-dropped.txt` 的 denylist 记录逐项核对，0 命中）；无认证/支付类 host。
- **敏感信息：未发现凭证泄露**。全树 grep 未发现 token/key/密码/订阅地址/私钥；仅发现本地绝对路径（`build.log`、第九阶段构建日志、若干 `.pyc`），已列入 §9 不推送清单。
- **未发现高危远程执行面处于激活状态**。但有 2 项高（承接第九阶段 fail-open）、3 项中、5 项低，详见 §10。**没有一项需要在本阶段擅自修复——全部只记录、分级、给处置建议，修复须 Van 拍板。**
- **真机验证仍全部未做**。本报告所有结论均为静态/模拟审计，不得误读为真机验收。

## 1. 全部外部依赖（§17.5 之「所有外部依赖」）

### 1.1 script-path 供应链核查（48 条逐条核实）

- 方法：对 4 个模块文件逐行提取 `script-path=`，核实前缀、staged 文件存在性、SHA256、与 `sources/` 字节一致性。结果文件：`Audit/phase10-work/scriptpath.json`。
- 结果：**48 条全部通过**。前缀全部为 `https://raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/`；9 个去重 URL（见表）；staged 文件 9/9 存在、非空；与 `sources/` 对照文件 9/9 字节一致（`check.py` 第 4 项亦通过）。
- 注：`phase9-verify.py` 的 naive 切分报“去重 10 个 URL”，系把 2 条带 `,argument="{...}"` 的条目尾巴误算为独立 URL（youtube.request.js 的 argument 与 youtube.response.js 的 argument 各 1 条），不是真实的第 10 个脚本。去重 URL 数以 9 为准。

| # | 脚本 URL（去重后 9 个） | staged 文件 | 大小 | SHA256（前 16 位） | 与 sources/ 字节一致 |
|---|---|---|---|---|---|
| 1 | `…/scripts/douyin-adblock.js` | `scripts/douyin-adblock.js` | 68 行 | `e2582a48…` | 是（`sources/douyin-adblock.js`） |
| 2 | `…/scripts/jd.js` | `scripts/jd.js` | 195 行 | `a8c2ac0c…` | 是（`sources/ukix-jd.js`） |
| 3 | `…/scripts/pinduoduo.js` | `scripts/pinduoduo.js` | 51 行 | `a12d8c81…` | 是（`sources/ukix-pinduoduo.js`） |
| 4 | `…/scripts/taobao.js` | `scripts/taobao.js` | 50 行 | `a8f972ae…` | 是（`sources/ukix-taobao.js`） |
| 5 | `…/scripts/weibo_launch.js` | `scripts/weibo_launch.js` | 38 行 | `1ebea73a…` | 是（`sources/weibo_launch.js`） |
| 6 | `…/scripts/weibo_main.js` | `scripts/weibo_main.js` | 719 行 | `8c9fd6cf…` | 是（`sources/weibo_main.js`） |
| 7 | `…/scripts/xiaohongshu.js` | `scripts/xiaohongshu.js` | 414 行 | `8ebc2e29…` | 是（`sources/ukix-xiaohongshu.js`） |
| 8 | `…/scripts/youtube.request.js` | `scripts/youtube.request.js` | 3 行（压缩包） | `1bb97f63…` | 是（`sources/youtube.request.js`） |
| 9 | `…/scripts/youtube.response.js` | `scripts/youtube.response.js` | 3 行（压缩包） | `f98483d5…` | 是（`sources/youtube.response.js`） |

- 各模块条目数：合集 24 条；Base 0 条；AppCleanup 21 条；YouTube 3 条（合集 = 拆分并集，24 = 21 + 3）。
- 各脚本在模块内的挂载数（合集口径）：抖音 1、油管响应 1、油管请求 2（init + log_event）、淘宝 2、京东 1、拼多多 1、小红书 12、微博 4（weibo_main 1 + weibo_launch 1 + 皮肤 2）。`max-size` 分布与第九阶段一致：16 条 `max-size=2097152`（2 MiB）+ `timeout=5`；7 条无上限（抖音 `max-size=0`、油管 3 条 `max-size=-1`、微博 4 条无字段）。油管 3 条 `max-size=-1` 是否补上限须 Van 定（player 响应可能超 2 MiB，贸然加会截断正常处理）。
- 溯源：9 个脚本的上游来源、pin commit、许可证见 `Audit/Sources.json`（40 条 sources 记录）与 `THIRD_PARTY_NOTICES.md`。其中小红书脚本头部注释引用的 `RuCu6/Loon` 仓库已不可达（2026-12-10 核查 404），记入 Sources.json `unverified`；该注释仅为出处引用，不构成运行时依赖（见 §2）。

### 1.2 其他外部依赖

- **规则集**：无远程 rule-provider、无 RULE-SET 外链。全部 [Rule] 均为内联行（合集 2,227 行），不从网络拉取。
- **静态响应 / Map Local**：111 条均为内联 `data="{}"` / `data-type=text` stub，无外链。
- **构建工具**：`build.py`、`check.py` 为本地 Python 脚本，无网络调用（grep `urllib` / `requests` / `urlopen` / `socket` 0 命中；`https://raw.githubusercontent.com/VanXQ/...` 仅作为字符串常量出现）。无 GitHub Actions（staging 内无 `.github/` 目录）；自动同步机制不存在，符合 §10.2。
- **字体/图片等二进制依赖**：无。模块内唯一的外部图片引用是 `sources/` 内上游副本的图标 URL（如 `adlite.module` 的 `startingad.png`），不在生产模块内。

## 2. 全部主动网络请求与动态引用扫描（§17.5 之「所有主动网络请求」「所有动态加载行为」）

### 2.1 模块文件中的 URL（214 处，89 个去重）

- 构成：48 处为 script-path（§1.1，自有仓库）；4 处为模块头 `homepage=https://github.com/VanXQ/sr-moudules`（元数据，不加载）；其余为 [URL Rewrite] 302 目标（56 行，54 个不同目标，全部为各软件官网首页/产品页，见计数口径文档 §1）与 URL Rewrite / Rule 的匹配 pattern 文本（pattern 不是请求）。
- **无第三方代码/配置依赖**：模块内无任何 `raw.githubusercontent.com` 非 VanXQ 地址、无 jsDelivr/unpkg、无 `kelee.one`（`check.py` 第 8 项通过；本次全树 grep `kelee.one` 在模块 + 脚本中 0 命中）。

### 2.2 脚本文件中的 URL（6 处，5 个去重）

| 位置 | URL | 定性 |
|---|---|---|
| `scripts/douyin-adblock.js:8` | `https://github.com/dmulle12/surge/raw/main/modules/douyin-adblock.sgmodule` | 注释内的出处引用（“配套模块”），不加载 |
| `scripts/weibo_main.js:459` | `https://h5.sinaimg.cn/upload/1007/25/2018/05/03/timeline_icon_ad_delete.png` | 注释内的判断逻辑说明（按广告图标 URL 特征删 trend），不加载；代码实际读的是响应体内 `btn_picurl` 字段 |
| `scripts/weibo_main.js:707` | `` http://${n}/v1/scripting/evaluate ``（模板字符串） | **BoxJS httpapi 地址模板**，位于 Env 类 `runScript` 内；见 M1。`n` 来自 `$persistentStore` 中的 `@chavy_boxjs_userCfgs.httpapi`，须用户自行配置 BoxJS 才存在 |
| `scripts/xiaohongshu.js:2` | `https://raw.githubusercontent.com/RuCu6/Loon/main/Scripts/xiaohongshu.js` | 注释内的“引用地址”，不加载；且该仓库已 404（Sources.json `unverified`） |
| `scripts/youtube.request.js:3`、`scripts/youtube.response.js:3` | `https://github.com/timostamm/protobuf-ts/blob/v1.0.8/MANUAL.md#bigint-support` | protobuf-ts 报错字符串内的文档链接，不加载 |

### 2.3 核查点逐项结论

- **weibo Env `runScript` BoxJS httpapi**：确认存在（`weibo_main.js` 第 707 行，Env 类内）。但**从未被调用**：除第 707 行定义外，全文件无 `runScript(` / `getScript(` / `.http.get(` / `.http.post(` / `.fetch(` 调用点（grep 排除 707 行后 0 命中）；Env 仅实例化 1 次（`new Env("微博去广告")`），热路径只用其 `log` / `done` / `getdata('mainConfig'/'itemMenusConfig')`。构成**潜在远程执行面**（若被调用，可向用户自配的 BoxJS 地址 POST 任意脚本并执行），不是已激活的执行面。处置见 M1。
- **youtube.request.js Worker 重定向**：确认无残留。全文 `worker` 仅出现 1 次，即 Phase 4 注释（“no-worker route … author's Cloudflare Worker redirect was removed per task-book §10.1”）；无 `cloudflare`、`workers.dev` 字样；`initplayback` 分支返回本地空 200（`$done({response:{status:200,…,body:new Uint8Array}})`），不是重定向；全文无任何第三方 URL（除 protobuf-ts 文档链接，见 §2.2）。
- **kelee.one Map Local 行**：确认已删除。模块 + 脚本全树 grep `kelee.one` 0 命中；`check.py` 第 8 项通过。
- **恒电 302 行**：确认已删除（第八阶段删 1 行；现文件 302 行 56 条中无 hengdian 目标）。

### 2.4 运行时主动网络请求（热路径）

- **0 次**。9 个脚本热路径均不调用 `$httpClient` / `$task.fetch` / `fetch` / `XMLHttpRequest`；第九阶段 Mock 全程记录油管 11 用例出站调用为 0，本次静态复核一致（§3）。模块的 302 重定向是 Shadowrocket 客户端行为（把盗版站请求重定向到官网），不是脚本发起的请求；[Rule] REJECT 是阻断，不是请求。
- 例外（死代码，非热路径）：仅 `weibo_main.js` Env 类内的方法定义（`get` / `post` / `getScript` / `runScript` / `fetch`），从未被调用（见 §2.3）。

## 3. 全部 JavaScript 清单与危险代码扫描（§17.5 之「所有 JavaScript」）

### 3.1 清单（9 个脚本，见 §1.1 表）

- 可读源码 7 个：douyin-adblock.js（68 行）、jd.js（195 行）、pinduoduo.js（51 行）、taobao.js（50 行）、weibo_launch.js（38 行）、weibo_main.js（719 行，含第 707 行压缩的 Env 类）、xiaohongshu.js（414 行）。
- 压缩包 2 个：youtube.request.js、youtube.response.js（各 3 行，esbuild 风格打包的 protobuf-ts + Env 适配层 + 业务逻辑；构建头分别为 `2026/7/12` 与 `2026/7/19`；上游 Maasea/sgmodule，Sources.json 有 pin 记录；**冻结逻辑，本阶段未动**）。
- 语法：9 个脚本均通过第九阶段 Mock harness 加载（node `vm`），无语法错误。

### 3.2 危险模式逐脚本结果

| 模式 | douyin | jd | pdd | taobao | weibo_launch | weibo_main | xiaohongshu | yt.request | yt.response |
|---|---|---|---|---|---|---|---|---|---|
| `eval(` | 0 | 0 | 0 | 0 | 0 | **1（L714）** | 0 | 0 | 0 |
| `new Function` / `Function(` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `$httpClient` | 0 | 0 | 0 | 0 | 0 | 1（Env 定义） | 0 | 1（Env 定义） | 1（Env 定义） |
| `$task.fetch` | 0 | 0 | 0 | 0 | 0 | 1（Env 定义） | 0 | 1（Env 定义） | 1（Env 定义） |
| `$persistentStore` | 0 | 0 | 0 | 0 | 0 | 1（Env 定义） | **6** | 1（Env 定义） | 1（Env 定义） |
| `$prefs` | 0 | 0 | 0 | 0 | 0 | 1（Env 定义） | 0 | 1（Env 定义） | 1（Env 定义） |
| `$notification` / `$notify` | 0 | 0 | 0 | 0 | 0 | 1（Env 定义） | 0 | 1（Env 定义） | 1（Env 定义） |
| `require(` | 0 | 0 | 0 | 0 | 0 | 1（Env Node 分支） | 0 | 0 | 0 |
| Base64 字母表字面量 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| `try {`（字面出现次数） | 1 | 4 | 2 | 1 | **0** | 15 | 3 | 4 | 5 |
| `$done(`（字面出现次数） | 3 | 4 | 3 | 6 | 1 | 1 | 5 | 5 | 4 |

- 注：上表计数为字面出现次数（`findall`），不是按行计数——压缩包（油管两脚本、weibo_main.js 第 707 行 Env 类）单行内含多个 `try {` / `$done(`，按行计数会严重低估（初版曾误记油管 `try`/`$done` 各 1 次，已纠正）。油管两脚本的 `$httpClient` / `$task.fetch` / `$persistentStore` / `$prefs` / `$notification` 各 1 次，全部位于 Env 适配类的方法定义内；热路径（`Et()` / 响应改写）不调用其中任何一个。
- `Cookie` / `Authorization` / `Token` 访问：9 脚本热路径 0 命中。仅 `weibo_main.js` Env Node 分支含 `tough-cookie` 的 `CookieJar`（`require("tough-cookie")`，仅 `isNode()` 时走，Shadowrocket 下不走）与 `headers.Cookie` 的透传处理；`pinduoduo.js:24` 的 “opaque tokens” 只是注释（div 扫描的说明文字）；无任何脚本读取、转发或上传 Cookie / Authorization / Token。

### 3.3 逐项说明

- **`eval(method)`（weibo_main.js:714，低 L1）**：`method = getModifyMethod(url)`，`getModifyMethod` 为内部固定路由表（URL → 内部函数名映射）；`eval` 的参数只来自该表，不来自响应体、请求体或任何外部输入。实测无风险，记一笔。建议（P3）：改为查表调用，消除 `eval` 字样。
- **Base64（jd.js:14，油管两脚本）**：jd.js 的字母表 + `decodeBase64` / `encodeBase64` 是自写的编解码实现，用于处理京东接口“明文或 base64 JSON”两种响应体（文件头注释即此意），用途可解释、无隐藏 payload。油管两脚本的字母表属于 protobuf-ts 的 base64 编解码（`Z` / `ye` 函数），用途可解释。未发现不可解释的 Base64 大串（全文件无长度 > 200 的可疑 base64 常量）。
- **混淆**：除油管两脚本的打包压缩（变量名缩短、单行化，属 esbuild 打包产物，非刻意混淆；上游源码可溯）与 `weibo_main.js:707` 的 Env 类压缩行外，无混淆代码。油管脚本可审计性受限，记为 L4。
- **动态代码加载**：除上述 `eval` 与 Env 死代码外，无动态加载。无 `import()`、无远程脚本 `getScript` 调用。
- **`$persistentStore`（xiaohongshu.js 6 处）**：见 §5；键均为本地缓存键，无敏感内容。

## 4. MITM 范围复核（§17.5 之「所有 MITM hostname」）

- **总数**：合集 **875**（874 正 host + 1 排除项 `-i.vip.iqiyi.com`）；Base 749（748 正 + 1 排除项）；AppCleanup 124；YouTube 2。命令：`python3 check.py`（MITM 行输出）与 `phase10-mitm.out` 一致。
- **并集与不交**：三拆分模块 MITM 并集 == 合集（875），两两交集均为 0（`check.py` 第 9 项通过；本次独立重算一致）。
- **死 host**：0（`phase10-mitm.out`：Collection/Base/AppCleanup/YouTube dead 均为 0）。即每个正 host 至少被一条同模块 https 行引用。
- **76 个银行/支付/金融/微信安全域名**：`mitm-dropped.txt` 中以 denylist 原因被丢弃的 host 去重后**恰为 76 个**（`bank/payment keyword` 64 + `bank-hotline-955xx` 10 + 微信相关 4，类别有重叠、去重后 76），逐个核对**全部不在当前 MITM 内**（0 命中）。另用 `check.py` 的 DENY 关键词表（含 `bank` / `alipay` / `tenpay` / `955\d\d` / `weixin110.qq.com` / `security.wechat.com` 等）全量扫描当前 MITM，0 命中。结论：**无银行/支付/认证类 host 在 MITM 内**。
- **MITM 完整清单**：875 个 host 全文在模块文件 `[MITM]` 段内（合集第 3887 行起，单行 `hostname = %APPEND% …`），本报告不全文复抄；机器可读清单见 `Audit/phase10-work/mitm.json`（`mitm` 字段，4 模块全量）与 `Audit/phase9-mitm.txt`。
- **被 [Rule] REJECT 掩盖的 MITM host**：canonical 78 个（Base 57 + App 21），即这些 host 的连接在 TCP 层即被 REJECT，MITM 实际不生效——属“双保险”冗余，无害（删了会破 AppCleanup 单装时的等价性，见 dedup §5）。口径固定见计数口径文档 §2。
- **跨模块掩盖变化（pangolin，第九阶段 §4.1 承接）**：A-only / A+Y 组合下，2 个 MITM host 由“被 Base Rule REJECT”变为“由 App MITM 解密”：
  - `*.pangolin-sdk-toutiao.*`（App MITM 内；Base 有 `DOMAIN-KEYWORD,pangolin-sdk-toutiao,REJECT` 掩盖）
  - `api-access.pangolin-sdk-toutiao.*com`（App MITM 内；同上）
  - 其余 pangolin 系 MITM host（`*.pangolin-sdk-toutiao.com`、`api-access.pangolin-sdk-toutiao.com`、`api-access.pangolin-sdk-toutiao-b.com`、`api-access.pangolin-sdk-toutiao1.com`、`ether-pack.pangolin-sdk-toutiao.com`）在合集形态下均被同模块 Rule 掩盖，不新增解密面。A-only 时新增 TLS 解密面 2 个 host，属已知、可逆的行为变化（停用 AppCleanup 即恢复）；是否接受由 Van 定。
- **通配符冗余**：被另一 `*.` 通配符覆盖的 MITM host 70 个（冗余候选）；裸域同时被 `*.` 同域覆盖 65 个；mid-`*` 32 个（canonical，见计数口径文档 §5）。能否删除取决于 `*.x` 是否含裸 `x`、mid-`*` 语义，须真机验证，本阶段不动。

### 4.1 银行类端点的规则侧说明（不在 MITM 内，但须定性）

- [Rule] 段含银行关键词的行 9 条，其中真正与银行相关的仅 2 条（均为子域名级 REJECT，非 apex 封堵）：`DOMAIN-SUFFIX,events.pingan.com,REJECT`（平安遥测/事件域名）、`DOMAIN-SUFFIX,ads.95516.com,REJECT`（银联广告子域）。其余 7 条为误命中（华为 dbankcloud、facebook、IPv6 地址含 `9554` 片段等）。
- [URL Rewrite] 段含银行关键词的行 31 条，均为银行 App 内广告/营销端点（`queryGuidePageAds` / `getPopAds` / `qryLaunchAds` / `advertiseService` / `getAdsBySlotId` / `utm.gif` 埋点像素 / 开屏图片等），**无登录、支付、转账、验证码类路径**；但有 2 条须复核（见 §10 M2）。因这些 host 不在 MITM 内，31 条对 https 流量当前实际不生效（见 §6）。

## 5. 全部持久化行为（§17.5 之「所有持久化行为」）

| 脚本 | 持久化 API | 键 | 内容 | 去向 |
|---|---|---|---|---|
| youtube.request.js / youtube.response.js | Env `getJSON` / `setJSON` → `$persistentStore`（Surge/Loon）或 `$prefs`（QuanX） | `YouTubeConfig`、`YouTubeAdvertiseInfo` | 油管客户端密钥配置（encryptedClientKey 缓存状态）与广告信息 | 仅本机 Shadowrocket 持久化存储，不上传 |
| weibo_main.js | Env `getdata` / `setdata` | `mainConfig`、`itemMenusConfig` | 微博去广告的本地配置（用户在 BoxJS/脚本内配的开关） | 仅本机 |
| weibo_main.js（死代码） | Env `getdata("@chavy_boxjs_userCfgs.httpapi")` | BoxJS httpapi 地址 + key + 超时 | 仅 `runScript` 内读取；`runScript` 从未被调用 | 不触发 |
| xiaohongshu.js | `$persistentStore.read` / `.write` | `redBookLivePhoto`、`redBookVideoFeed`、`redBookVideoFeedUnlock`、`redBookCommentLivePhoto` | 小红书视频/实况照片的响应数据缓存（供 `live_photo/save` 等分支伪造成功响应与去水印复用） | 仅本机 |
| 其余 6 脚本 | — | — | 无持久化 | — |

- 无脚本向任何服务器写入数据；无统计上报；无使用数据上传。
- 注意：小红书缓存的是**响应体派生数据**（视频信息、评论区实况照片），非用户账号、Cookie 或 Token；但 `live_photo/save` 分支会用缓存伪造成功响应（功能设计，第九阶段已记录），属本地数据完整性问题，见 §10 M3。

## 6. 敏感数据访问（§17.5 之「敏感数据访问」）

- **请求体/响应体读取**：全部 24 条 [Script] 均为 http-response（22 条）或 http-request（2 条，油管 init/log_event）改写，读取的是**所挂载 App 自身业务接口**的请求/响应体（微博时间线、小红书信息流、淘宝/京东/拼多多开屏与信息流、抖音 feed、油管 player/browse）。不读取短信、通讯录、相册、定位、剪贴板等系统数据；不读取其他 App 的流量（pattern 均限定到具体 host + 路径）。
- **Cookie / Token / Authorization**：热路径 0 访问（§3.2）。油管脚本改写请求头时仅**删除** `content-encoding` 与（无 clientKey 缓存时）`x-youtube-hot-hash-data`，不读取、不复制、不外发任何认证头。
- **设备标识**：无脚本读取设备 ID、IDFA、UDID、序列号等。
- **MITM 解密范围**：仅限 874 个业务 host（§4）；银行/支付/认证/NAS/Tailscale/EasyTier/局域网管理类 host 均不在内。
- **抓包数据**：staging 内未发现未脱敏抓包文件（pcap/har/原始响应样本）；第九阶段 Mock harness 的 `cases.js` 为手写模拟样本，非真实抓包。

## 7. 潜在数据泄露风险（§17.5 之「潜在数据泄露风险」）

| # | 风险 | 现状 | 等级 |
|---|---|---|---|
| R1 | weibo Env `runScript`：若被调用，可向 BoxJS 地址 POST 任意脚本并执行 | 死代码，从未被调用；触发条件须用户自行在持久化存储中配好 BoxJS httpapi 地址+key | 中（M1） |
| R2 | 油管压缩包可审计性差（单行 132KB 级 bundle） | 上游 Maasea/sgmodule 有 pin 记录（Sources.json）；本次静态扫描 + 第九阶段 Mock 10/10 PASS 未见异常行为；但 bundle 内 protobuf-ts 之外的业务逻辑无法逐行审读 | 低（L4） |
| R3 | MITM 解密面 874 host | 每个 host 均被至少一条同模块规则引用（死 host 0）；但 78 个被 Rule 掩盖、70 个被通配符覆盖——冗余而非泄露；A-only 下 pangolin 2 host 新增解密（§4） | 低 |
| R4 | 302 重定向把盗版站请求导向官网 | 目标全部为官网；重定向本身不携带请求体/凭证；其中 2 个目标为明文 `http://`（kingdee、cn.ign.com），存在降级风险 | 低（L3） |
| R5 | 小红书本地缓存伪造成功响应 | 仅本机持久化存储，不上传；但伪造的响应会进入 App 正常流程 | 中（M3） |
| R6 | 银行 App 广告规则（31 条 URL Rewrite）若未来补 MITM 将开始解密银行 host | 当前无 MITM 覆盖、实际不生效；补 MITM 须逐项审批（164 缺口不批量补） | 低（流程） |
| R7 | 公开仓库误推敏感文件 | 本次扫描未发现凭证；仅本地路径（§9 清单） | 低（流程，见 §9） |

- **未发现**向第三方上传用户请求、响应、聊天内容、账号、设备标识、Cookie、Token、浏览记录、视频观看记录的行为。

## 8. 拒绝集成的资源（§17.5 之「拒绝集成的资源」）

- **可莉插件中心（hub.kelee.one）**：仅作功能参考，未集成任何 kelee.one 动态模块；Map Local 行已确认删除（§2.3）；部分插件存在明确的修改/再分发限制，须独立重写或放弃（任务书 §5.1）。
- **恒电 302 行**：第八阶段删除（重定向到第三方仓库 raw 脚本，违反 §10.1）。
- **作者 Cloudflare Worker 重定向（油管）**：第四阶段删除，改为本地空 200 回退 v1/player（§2.3）。
- **G1 URL Rewrite 兜底（akiralereal GPL-3.0 原文）**：未并入，授权口径三选一待 Van 定（原样并入注 GPL-3.0 / 自行重写 / 不要这层兜底）。
- **SponsorBlock / 在线字幕翻译等须额外远程 API 的功能**：默认不进入常驻模块（任务书 §5.4、§8.6）；双语字幕仅作独立可选模块提案。
- **RuCu6/Loon 小红书脚本**：上游仓库已 404，无法溯源验证；现用脚本以 VanXQ/ukix fork（MIT）为准，RuCu6 引用仅留注释，记 `unverified`。
- **GPL/AGPL 代码**：一律不并入（Van 2026-12-10 10:59 定版，Sources.json `license_policy`）；blackmatrix7（GPL-2.0）、AWAvenue（GPL-3.0）、iab0x00（无许可证、作者明文禁止转载）均仅作参考/差集对照。
- **Bilibili P0、腾讯视频、喜马拉雅等**：未立项或提案阶段，未集成。

## 9. 敏感信息扫描与不推送清单

- **扫描范围**：整个 staging 树（4 模块、`scripts/`、`sources/`、`Audit/`、`reference/`、`research/`、README、`build.log`、`build.py`、`check.py`、`mitm-dropped.txt`、`local-agent-prompt.md`）。模式：`api_key` / `password` / `ghp_` / `token|secret|passwd` 赋值、订阅 URL、机场协议 URL、私网 IP、Tailscale IP、邮箱、手机号型数字。结果文件：`Audit/phase10-work/secrets.json`。
- **结论：未发现凭证类泄露**（0 个 API key / 密码 / GitHub token / 订阅地址 / 私钥 / NAS 凭据 / Tailscale 认证信息）。
- **误报说明**：
  - “手机号型”命中 3 处均为数字常量子串：`scripts/taobao.js:28` 的 `3818332800000`（`respTimeInMs` 远期时间戳毫秒数）、油管两脚本的 `18446744073…`（2^64−1 的 BigInt 常量）、`reference/adultramax.module` 与 `sources/adlite.module` 的同类数字。均不是手机号。
  - 私网 IP 命中均为文档/规则中的网段写法（如 `192.168.1.0`、`10.72.25.0`、`100.64.0.0`，出现在审计报告与规则注释中），无真实内网拓扑、私人设备 IP 或 NAS 地址。
  - `dualsubs.github.io` / `sub-store-org` 命中为“订阅管理工具”的项目名引用（研究文档），不是 Van 的订阅地址。
- **不推送清单（明确不得进入公开仓库；推送文件集须排除）**：
  1. `Audit/phase9-build-run1.log`、`Audit/phase9-build-run2.log`、`Audit/phase9-build-run3.log`——含本地绝对路径 `/home/hatch/workspace/...`（各 4 处），第九阶段报告已定不推送；本次复核确认路径仍在。
  2. `Audit/phase9-build-before.txt`——构建过程记录（第九阶段报告已定不推送）。
  3. `build.log`——含本地绝对路径 5 处；且为构建日志，非生产资产。
  4. `Audit/__pycache__/*.pyc`、根目录 `__pycache__/*.pyc`——编译产物，其中 `phase9-verify-mask.cpython-312.pyc` 内含本地绝对路径字符串；不得推送。
  5. `Audit/phase10-work/`——本次审计工作目录（含 `secrets.json`，其内复抄了扫描命中的路径片段；以及复核脚本副本与中间输出）。**仅作审计底稿留 staging，不推送。**
  6. `Audit/Reports/phase9-report-2026-12-10.md:175` 有一处 `/home/hatch/workspace/...`（引文内提及不推送原因本身）——该文件已推送（第九阶段报告 commit），路径片段已公开；此处仅记录，不可再以“删除历史”为由重写历史（任务书 §10.5：不得未经授权执行 Git 历史重写）。后续报告避免写入绝对路径。
- **本次推送文件集核查**：staging 非 git 仓库，**远端历史无法本地核查**（见 §11 局限）。协调员推送时须以本节清单为准逐项排除，不得凭印象全量推送。

## 10. 尚未解决的安全问题（分级）

### 高

- **H1 — 三处 fail-open 缺陷：异常即请求挂起（承接第九阶段，Mock 76/95 PASS）**
  - `weibo_main.js`：顶层 `JSON.parse`（第 8、42 行，持久化配置损坏即 20+ 条微博接口同时挂起）与入口 `JSON.parse(body)`（第 715 行）及 `removeTimeLine` / `removeHome` / `skinPreviewHandler` / `removePage` / `removeSearchMain` / `topicHandler` 均无兜底，全程只有一个 `$done` 出口（第 720 行），异常时到不了；Mock 10 项 FAIL。
  - `weibo_launch.js`：全文件 0 个 try/catch；sdkad.php 畸形 JSON、wbpullad.lua 非 JSON、body 缺失均致 `$done` 0 次；挂起即微博开屏链路受阻；Mock 3 项 FAIL。
  - `youtube.request.js`：入口 `Et()` 无 try/catch；缺 user-agent、损坏的 YouTubeConfig、畸形 `$argument` 均致 `$done` 0 次；`initplayback` 分支挂起直接影响视频起播；Mock 4 项 FAIL。
  - 处置建议（P0，未实施）：三处入口加 try/catch，失败时原样返回 / 损坏配置回退默认。须 Van 拍板（触及油管冻结逻辑的部分另批）。
- **H2 — 拼多多超线性耗时（承接第九阶段）**
  - `pinduoduo.js:27` div 扫描 `while (tags.exec(body))`：1.52MB HTML / 2 万 div 在 Mock 中耗时 25.9 秒，远超模块 `timeout=5`（0.15MB→131ms、0.37MB→1.5s、0.75MB→6.3s、1.52MB→25.9s，约平方级）；1.52MB 在模块 `max-size=2MB` 之内，即允许进入脚本的体量本身就足以超时。
  - 处置建议（P1，未实施）：重写为线性算法，或超大体直接放行。

### 中

- **M1 — weibo Env 类含未调用的远程执行面（`runScript` / `getScript` / `fetch`）**
  - 位置：`weibo_main.js:707` Env 类。`runScript(script)` 读 `$persistentStore` 中的 `@chavy_boxjs_userCfgs.httpapi`（`key@host` 形），向 `http://<host>/v1/scripting/evaluate` POST `{script_text, mock_type:"cron"}` 并带 `X-Key`；`getScript(url)` 任意 URL GET；`fetch` / `http.get` / `http.post` 为通用出站方法。
  - 现状：全文件除定义外 0 调用点（§2.3），热路径不触发；触发须用户自行配好 BoxJS httpapi（Van 未配置）。风险在于：它是**已植入生产脚本的远程执行原语**，一旦未来某分支误调或上游同步带入调用，即成 RCE 面；且 Env 类是整段从 chavy 模板复制的样板代码，超出本脚本实际需要的最小权限。
  - 处置建议（P3）：删除 `runScript` / `getScript` / `fetch` 及 `get` / `post` 的出站分支，仅保留本脚本实际使用的 `log` / `done` / `getdata` / `setdata`；或将 Env 类替换为最小实现。须 Van 拍板（改脚本文件）。
- **M2 — 银行 App 两条非广告命名规则须复核**
  - `yunbusiness.ccb.com/clp_service/txCtrl?txcode=A3341A00(2|9) - reject-200`（合集第 2385 行附近）：`txCtrl`（交易控制）+ `txcode` 不像是广告端点命名；若为业务接口，reject 会破坏建行 App 功能。
  - `mbank5.jsbchina.cn:443 - reject-dict`（合集 URL Rewrite 内）：裸 host + 端口、无路径，即整 host reject；若生效，将阻断江苏银行手机银行全部流量。
  - 缓解现状：两 host 均不在 MITM 内，对 https 流量当前实际不生效（§6），故当前风险为**潜在**而非现实。处置建议：核实两端点性质；`txCtrl` 行若非广告则删除；`mbank5` 行改为精确广告路径或删除。须 Van 定。
- **M3 — 小红书缓存伪造与字符串 data 改坏（承接第九阶段）**
  - `live_photo/save` 分支用 `$persistentStore` 缓存伪造成功响应（功能设计）；`/v6/homefeed` 分支 `data` 为字符串时被逐字符拆成数组返回（第 338 行缺 `Array.isArray` 守卫），响应被改坏而非放行（Mock xhs-07 FAIL）。
  - 处置建议（P2）：homefeed 分支加 `Array.isArray(obj.data)` 守卫；伪造响应行为由 Van 确认是否保留。

### 低

- **L1 — `eval(method)`（weibo_main.js:714）**：参数只来自内部固定路由表，非外部输入；实测无风险。建议改为查表调用（P3）。
- **L2 — youtube.response.js 未匹配路由时发系统通知**：当前模块 pattern 已收窄到 10 条已知路径，与脚本路由表完全对应，不可达；放宽 pattern 后会通知刷屏。处置建议：改为静默退出（触及冻结逻辑，须另批）。
- **L3 — 2 个明文 http 302 目标**：`http://www.kingdee.com/`、`http://cn.ign.com/ccpref/us`。重定向目标为明文，存在降级/劫持风险；建议改为 `https://`（须核实目标站支持 https）。
- **L4 — 油管两脚本为压缩包，可审计性受限**：单行 bundle、变量名缩短；本次静态扫描 + Mock 未见异常，但无法逐行审读全部业务逻辑。缓解：上游 Maasea/sgmodule 有 pin 记录（Sources.json），SHA256 已登记；后续上游更新须重新审计，不得自动同步。
- **L5 — MITM denylist 为关键词表，须人工维护**：`check.py` DENY 表为关键词子串匹配（如 `bank` 会误伤 `dbankcloud` 类非银行 host，见 §4.1）；新增银行/支付 host 须人工补表。流程性低风险。

### 信息

- **I1 — 164 个 https token 无 MITM 覆盖**：死规则（对 https 不生效），不是泄露；不得批量补 MITM（见计数口径文档 §4）。
- **I2 — 3 条 `http?` 行（L3669–L3671）**：L3669（wallpaper.soutushenqi）建议删（L2518 有同动作 `https?` 孪生行）；L3670（tianqi.2345）疑似笔误；L3671（pglstatp-toutiao）有 Rule 兜底。承接第九阶段 §6，需 Van 定。
- **I3 — 合集头 3 个携程 arguments 无引用**（`开屏广告` / `弹窗广告` / `瀑布广告`，`check.py` 1 条 warning，预期内）：仅 UI 显示，无害。

## 11. 局限与未做

- **staging 非 git 仓库，远端历史无法本地核查**：`git status` 报 `not a git repository`；推送走连接器快照。本报告**未核查、也不声称核查过**远端 `dev/v2-rebuild` 的提交历史、既往推送文件集、或历史中是否含敏感信息。历史审计须在能访问远端仓库的环境下另做；不得未经授权执行 Git 历史重写（任务书 §10.5）。
- **真机验证全部未做**：MITM 语义（`*.x` 是否含裸 `x`、mid-`*` 语义、Map Local×URL Rewrite 胜者、Body jq 链式执行）、fail-open 的真机表现、pangolin 掩盖变化的实际影响，均须按 `Audit/phase9-device-plan.md` 的 44 项在 iPhone 上执行。
- **油管 protobuf 响应体**：无合法 player/browse 样本，Mock 未覆盖真实 protobuf 体。
- **Sources.json 的 5 条 `unverified`**（含 RuCu6 404 与 11 个未核实原始路径的条目）未在本阶段重新溯源。
- **计数口径**：Map Local 29 对未复现（本次 26 对，见计数口径文档 §3）；MITM 掩盖 62 与 URL Rewrite 掩盖 45 的原始方法已失，作废。

## 附录 A · 审计证据索引

| 证据 | 路径 |
|---|---|
| 本报告 | `Audit/phase10-security.md` |
| 计数口径固定 | `Audit/phase10-counting-definitions.md` |
| 审计主脚本 | `Audit/phase10-work/phase10-audit.py` |
| script-path 核查结果 | `Audit/phase10-work/scriptpath.json` |
| 模块/脚本/sources URL 扫描 | `Audit/phase10-work/urls-modules.json`、`urls-scripts.json`、`urls-sources.json` |
| 危险代码逐脚本扫描 | `Audit/phase10-work/dangerous.json` |
| MITM 全量与 denylist 核对 | `Audit/phase10-work/mitm.json` |
| 敏感信息扫描 | `Audit/phase10-work/secrets.json` |
| 掩盖复核（verify-mask 副本输出） | `Audit/phase10-work/phase10-verify-mask.out` |
| MITM 复核（mitm 副本输出） | `Audit/phase10-work/phase10-mitm.out`、`phase10-mitm.json` |
| 第九阶段报告（承接 H1/H2/M3） | `Audit/Reports/phase9-report-2026-12-10.md` §3、§5 |
| 第九阶段容错审计 | `Audit/phase9-failopen.md`、`Audit/phase9-proposals/failopen-harness/` |
| 上游溯源 | `Audit/Sources.json`、`THIRD_PARTY_NOTICES.md` |
| 构建与检查脚本 | `build.py`、`check.py`（本次重跑：ALL CHECKS PASSED，1 warning） |

## 附录 B · MITM 摘要（875）

- 正 host 874 + 排除项 1（`-i.vip.iqiyi.com`）。
- 通配符条目 70 个（含 `*.` 前缀 41 个、mid-`*` 32 个——41 与 32 有重叠，mid-`*` 含 `*.x.*` 形；口径见计数口径文档 §5）。
- 含 IP 字面量 host 9 个（含 `103.41.167.*`、`103.41.167.237` 等）。
- pangolin 系 7 个（见 §4）。
- 被 [Rule] REJECT 掩盖 78 个；被另一 `*.` 覆盖 70 个；死 host 0 个。
- 完整清单以模块文件 `[MITM]` 段为准；机器可读版见 `Audit/phase10-work/mitm.json`。
