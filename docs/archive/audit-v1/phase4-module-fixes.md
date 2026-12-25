# 第四阶段模块修复记录（Phase 4 Module Fixes）

- 日期：2026-12-10
- 执行人：Shadowrocket 项目第四阶段模块外科修复员
- 任务书：`~/workspace/user/files/Shadowrocket-Agent-_E5_AE_8C_E6_95_B4_E4_BB_BB_E5_8A_A1_E4_B9_A6.md`（§4 / §6.1 / §7 / §8 / §10 / §11；§12 配置部分另有人做，本记录只含模块侧）
- 依据：`Audit/Reports/phase1-audit-2026-12-10.md` §5/§6、`Audit/Reports/phase2-synthesis-2026-12-10.md` §3、`research/video.md`（Maasea 部分）、`Audit/Sources.json`（DiDiClean、Maasea 各条）
- 分支：`dev/v2-rebuild`（集成与推送另有人做，本阶段不推送）
- 原则：只改 build.py 的输入侧（`sources/` 与 build.py 本身的显式增补逻辑），不手改生成物 `Van-ADBlock.sgmodule` 与 `scripts/`；不碰 `-Mac.conf`；不碰其他 App 脚本；不碰 `scripts/youtube.response.js` 与 `sources/youtube.response.js`；不碰场景配置文件。

## 0. 改动总览

| # | 事项 | 输入侧改动 | 生成物变化 |
|---|---|---|---|
| 1 | 补 `ads.google.com` | `build.py` 新增 `PHASE4_RULE_ADDITIONS`（`DOMAIN,ads.google.com,REJECT`） | `[Rule]` 2111 → 2112 |
| 2 | 删 kelee.one 外部依赖 | `build.py` 新增 `MAPLOCAL_DROP_EXTERNAL`（剔除 data 含 kelee.one 的 Map Local）＋ `MITM_DROP_EXPLICIT = {'am.didistatic.com'}` | `[Map Local]` 112 → 111；MITM 1155 → 1154 |
| 3 | 去 Maasea Worker 重定向 | `sources/youtube.request.js` 重写（6 处手术，见 §3） | `scripts/youtube.request.js` 由 build.py 同步复制，字节一致；44,024 B → 43,431 B |

重建前后计数（`Van-ADBlock.sgmodule`，重建前 → 重建后）：

| 段 | 重建前 | 重建后 | 变化 |
|---|---|---|---|
| 总行数 | 3,873 | 3,873 | 0（+1 规则 −1 Map Local 抵消，MITM 为单行） |
| 文件大小 | 267,418 B | 267,142 B | −276 B |
| [Rule] | 2,111 | 2,112 | +1（ads.google.com） |
| [URL Rewrite] | 1,535 | 1,535 | 0 |
| [Header Rewrite] | 1 | 1 | 0 |
| [Body Rewrite] | 57 | 57 | 0 |
| [Script] | 24 | 24 | 0 |
| [Map Local] | 112 | 111 | −1（kelee.one） |
| MITM host | 1,155（含 1 排除项） | 1,154（含 1 排除项） | −1（am.didistatic.com） |

- 重建前模块 SHA256：`2fc2f30fae28a715d479b67faf04f28baff9b99bcd7421ef12841cd7e9fa16fb`
- 重建后模块 SHA256：`86077fce6e1c81f0f08cef12f10a5c5d388368b0ee8086ecdde937b7ea6f0e79`
- `build.py` 共跑 3 次（含一次复核），三次输出字节一致，构建确定。
- `check.py`：8 项自查全过，0 warning（见 §4）。

---

## 1. 补 `ads.google.com`：形式选择与证据

### 1.1 缺口

phase-1 审计 §5 已定性：`-Mac.conf` §4 有 `DOMAIN,ads.google.com,REJECT`，模块只有 `DOMAIN-SUFFIX,mobileads.google.com,REJECT`（生成文件第 538 行），无 `ads.google.com` 独立规则。核查确认 `mobileads.google.com` 的规则不覆盖 `ads.google.com`（不同主机），且模块内无任何 `DOMAIN-SUFFIX,google.com` 类兜底规则（`google.com` 相关的只有 URL Rewrite 的 302 跳转）。

### 1.2 证据

| 来源 | 写法 | 结论 |
|---|---|---|
| `~/workspace/user/files/-Mac.conf` §4 | `DOMAIN,ads.google.com,REJECT`；同节三个同类 Google 广告域（`adservice.google.com`、`mobileads.google.com`、`ogads-pa.clients6.google.com`）也全是 `DOMAIN` | 底本配置口径＝精确主机匹配 |
| `reference/AWAvenue.list` | `DOMAIN,adservice.google.com`（第 152 行）、`DOMAIN,ogads-pa.clients6.google.com`（第 654 行）；**无 `ads.google.com` 条目** | AWAvenue 对 Google 广告域用 `DOMAIN`，且未收录 `ads.google.com`——不能从它抄形式，只能取其同类域的 `DOMAIN` 惯例作旁证 |
| `reference/AdvertisingLite.list`、`reference/BlockHttpDNS.list` | 均无 `ads.google.com` | 无旁证 |
| anti-AD（privacy-protection-tools/anti-AD，2026-12-10 网页检索） | Surge 版通写法为 `DOMAIN-SUFFIX`；但其 easylist 明确把 `ads.google.com` 列为**例外**：`@@||ads.google.com^` | anti-AD 有意**不拦截**该域（它是 Google Ads 广告主后台入口，非广告投放端点）。这是反向信号，见 §1.4 待 Van 定事项 |

### 1.3 决定：`DOMAIN,ads.google.com,REJECT`

- 取最窄的精确主机匹配，与底本配置 §4 一字不差，也与 AWAvenue 对同类 Google 广告域的 `DOMAIN` 惯例一致。
- 不用 `DOMAIN-SUFFIX`：会额外拦截 `*.ads.google.com` 下的全部子域，超出底本配置的意图，且后台子域存在正常业务用途的可能。
- 落点：`build.py` 的 `PHASE4_RULE_ADDITIONS`（gap-fill 之后、[URL Rewrite] 之前），重建后仍保留；未写进生成文件，未动 `-Mac.conf`。
- 验证：重建后生成文件第 2121 行 `DOMAIN,ads.google.com,REJECT`；`[Rule]` 2111 → 2112。

### 1.4 待 Van 定：是否应继续拦截 `ads.google.com`

anti-AD 把 `ads.google.com` 列为例外（`@@||ads.google.com^`），理由是该域是 Google Ads 广告主后台入口而非投放端点。本阶段仍按底本配置口径补入（任务书 §12 迁移要求模块接手 §4 广告域，配置与模块须一致），但若 Van 决定跟随 anti-AD 放行该域，删 `PHASE4_RULE_ADDITIONS` 里这一条即可，无其他连带改动。

---

## 2. 处理 kelee.one 外部依赖：抓取尝试与删除决定

### 2.1 目标条目

生成文件原第 3870 行（[Map Local]，源自 `reference/adultramax.module` 的 [Map Local] 段，经 build.py 的 `VAN_DOMAINS` 过滤保留）：

```
(?i)^https:\/\/am\.didistatic\.com\/static\/am\/cf-terminal\/epower\/epower-thanos-app\/\d+\.\d+\.\d+\/pages\/people\/index\.js$ data-type=file data="https://kelee.one/Resource/JavaScript/XiaojukejiCharge/XiaojukejiCharge_remove_ads.js" status-code=200 header="Content-Type:text/plain"
```

功能：滴滴小桔充电页（`am.didistatic.com` 的 `epower-thanos-app/.../people/index.js`）返回该第三方 JS 以去广告。违反任务书 §10.1（自有 GitHub 为唯一正式资源来源，不得引用第三方动态 JavaScript）。

### 2.2 抓取尝试过程

| 时间 | 方式 | 结果 |
|---|---|---|
| 2026-12-09（phase-1 已实测） | 外网 curl | Cloudflare 拦截，无法拉取托管 |
| 2026-12-10（本阶段） | `browser.open` 直取 `https://kelee.one/Resource/JavaScript/XiaojukejiCharge/XiaojukejiCharge_remove_ads.js` | **HTTP 403，access denied**（一次尝试即止，未重复请求） |

两次独立方式均确认无法取得该脚本源码。另：`research/kelee.md` §7.1 已核实 kelee.one 站方声明禁止爬取、二次修改与公开分发——即使能拉到，也不能直接托管进自有仓库公开分发。托管路线已死，只剩删除。

### 2.3 决定：删除该条 Map Local（输入侧删除）

- 落点：`build.py` 在 `kept_map` 生成后新增 `MAPLOCAL_DROP_EXTERNAL = ('kelee.one',)`，剔除 data 字段含 `kelee.one` 的 Map Local 行，并记日志；未手改生成文件，未动 `reference/adultramax.module`（上游参考文件保持原样）。
- 构建日志确认：`[Map Local] dropped external kelee.one dependency: 1 line(s)`。
- 功能影响：**滴滴小桔充电页去广告暂缺**。该页将恢复显示原始内容（含广告/推广入口），直至日后有人按可莉需求独立重写本地脚本。滴滴其余净化（Body Rewrite 的 5 条 JQ、URL Rewrite 的 9 条 reject、[Rule] 的 `hd/gwp.xiaojukeji.com`）不受影响。
- 附带核查：`reference/adultramax.module` 里另有一条含 kelee.one 的 Map Local（`cn.iot.dreame.tech`，追觅），但 build.py 的 `VAN_DOMAINS` 过滤本就未将其收入模块，不在本阶段处理范围内；adultramax [Script] 段里的大量 kelee.one script-path 引用从未进入模块（build.py 只取 [Map Local]），无需处理。

### 2.4 MITM 连带处理：剔除 `am.didistatic.com`

- 引用核查（对生成文件与全部构建输入做精确匹配，含正则转义还原）：
  - `am.didistatic.com` 在构建输入中只出现在两处：被删的这条 Map Local（转义形式 `am\.didistatic\.com`）与 MITM 并集（`reference/adultramax.module` 的 MITM 行）。
  - 模块内其余 `didistatic.com` 引用是 `pt-starimg.didistatic.com`（URL Rewrite 第 2705 行 reject-200 规则），属**不同 host**，与 `am.didistatic.com` 无关。
  - 结论：被删 Map Local 是 `am.didistatic.com` 的唯一真实引用。
- 处理：`build.py` 新增 `MITM_DROP_EXPLICIT = {'am.didistatic.com'}`，在 MITM 保留循环中显式剔除，记入 `mitm-dropped.txt`（unused 清单）与构建日志（`[MITM] dropped explicit (phase4, orphaned by kelee.one removal): am.didistatic.com`）。
- 为什么必须显式剔除：build.py 的 `host_used()` 与 check.py §7 的用量检查都有注册域回退（`didistatic.com` 在模块其余文本中出现即判为已使用），不加显式剔除会被 `pt-starimg.didistatic.com` 的存在误判为仍被使用而保留。注：check.py §7 的用量检查未通过时只是 WARN（非 FAIL），但按任务书 §8.4（每个 MITM host 必须对应至少一个实际使用的净化功能），留下一个无功能对应的 host 仍应剔除。
- 验证：重建后生成文件内 `kelee` 出现 0 次，`am.didistatic` 出现 0 次；`pt-starimg.didistatic.com` 仍在 MITM（被 URL Rewrite 第 2705 行引用）且仍在 [URL Rewrite]，未受影响。

---

## 3. 去掉 Maasea Worker 重定向：改动前后行为对照

### 3.1 读懂的逻辑（`sources/youtube.request.js`，Maasea 构建 2026/7/12，44,024 B）

文件是压缩 bundle，决策逻辑集中在末尾的 `He / kt / xt / Ot / It / Qe / Et`：

- `He(n)`：按 URL 分流——含 `log_event` → `kt(n)`；含 `initplayback` → `xt(n)`；其他 → `{action:"exit"}`。
- `kt(n)`（log_event）：删 `content-encoding` 头（及无 clientKey 时删 hot-hash 头），返回 `{action:"headers"}`。**未动。**
- `xt(n)`（initplayback，改动处）：
  - 原逻辑：从持久化配置（`YouTubeConfig` 的 `youtube` / `youtubeMusic` 项）取 `clientKey` / `encryptKey`；若请求体是 Protobuf（`OnesieRequest`，字段 3 `encryptedInnertubeRequest` → 字段 5 `encryptedClientKey`），且解出的 key 与 `Z(encryptKey)`（base64 解码）字节相等（`It` 比较），即**缓存命中**，返回 `{action:"redirect", redirectUrl: Ot(workerUrl, clientKey, url, params)}`；否则返回 `{action:"empty"}`。
  - `Ot(n,e,t,r)`：拼 Worker URL：`{workerUrl}?ck={clientKey}&target={url}&captionLang=...&blockUpload=...&...`。
  - `Qe`：`"https://init-stream.maasea.workers.dev/"`，全文件唯一一处出现。
- `Et()`（主入口）：`switch(n.action)`——`headers` → `$done({headers})`；`redirect` → `$done({url: n.redirectUrl})`（把**整个请求重定向到作者的 Cloudflare Worker**，请求中带原始 URL、clientKey 与全部参数）；`empty` → `$done({response:{status:200, headers:{"Content-Type":"text/plain"}, body: 空 Uint8Array}})`（App 回退到 `v1/player`，再由响应脚本清洗）；默认 → `R.exit()`（`$done({})`）。
- 后台播放逻辑在 `youtube.response.js`（`PlayerMessage.addPlayAbility` / `SettingMessage.pure`），**本阶段未读、未改该文件**；触发 pattern（`YouTube.Enhance.sgmodule` 的三条 [Script]：`youtube.response`、`youtube.request.init`、`youtube.request.log_event`）**未改**；广告净化主逻辑（Protobuf 字段级手术在 response 脚本内）**未动**。

### 3.2 改动（6 处，均在 `sources/youtube.request.js` 内）

| # | 位置 | 改前 | 改后 |
|---|---|---|---|
| 1 | `It` 定义 | 字节数组相等比较辅助函数（仅供重定向分支用） | 删除整段定义 |
| 2 | `Ot` 定义 | Worker URL 拼接函数（仅供重定向分支用） | 删除整段定义 |
| 3 | `xt(n)` | 缓存命中时返回 `{action:"redirect", redirectUrl: Ot(...)}`，否则 `{action:"empty"}` | 恒返回 `{action:"empty", ...}`，并加一行注释说明 no-worker 路线与任务书 §10.1 依据 |
| 4 | `Qe` 常量 | `Qe="https://init-stream.maasea.workers.dev/"` | 删除 |
| 5 | `Et()` 调用 | `He({... , workerUrl: Qe})` | 删 `workerUrl: Qe` 参数 |
| 6 | `Et()` switch | `case"redirect": ... $done({url: n.redirectUrl}); break;` | 删除整支 |

- 保留未动的辅助项：`Z`（base64 解码，文件他处仍在用）、`ze`（Protobuf 运行时实例 `new xe`，保留为惰性绑定，未引用即无副作用）、`Nt`（empty 路径仍用它清理过期配置键）。
- 文件 SHA256：`3ecca15e06e76a31720092c581180f648ef2c45e494644941ba985c878efbb26` → `1bb97f635eedeb87dc1414e3cfb421860b70f647209cf7e7b806c04759829181`；大小 44,024 B → 43,431 B。
- grep 验证：`maasea` / `workers.dev` / `init-stream` / `workerUrl` / `Qe` 在新文件内均为 0 次；`redirect` 仅剩 1 次，在新增注释文字里（"the author's Cloudflare Worker redirect was removed"），非代码。
- 原文件备份：`/tmp/youtube.request.js.orig-20260712`（仅供本次对照，staging 内不留副本；上游原件仍可从 Maasea 提交 `65075cd` 取回）。

### 3.3 行为对照（Node 模拟 harness，Surge 路径 mock）

测试方法：在 Node 下 mock Shadowrocket 运行环境（`$request` / `$response` / `$persistentStore` / `$done` / `$argument`），以 Surge 平台路径（`H` 类，`bodyBytes`↔`body` 适配）执行脚本，捕获 `$done` 参数。Harness 存于 `/tmp/yt_req_harness*.js`（临时验证脚本，不进仓库）。注意两个 mock 细节（实测踩到的坑）：Surge 路径下 `$request.body` 须给 `Uint8Array`（`bodyBytes` 是经 `clientAdapter` 映射到 `body` 的同名访问，不做类型转换）；缓存命中测试须按 Protobuf 手工编码 `OnesieRequest`（字段 3 → `EncryptedInnertubeRequest` 字段 5 `encryptedClientKey`）并种子化 `YouTubeConfig`（`clientKey` / `encryptKey=base64(key)`）。

| 场景 | 改前（原版） | 改后（新版） | 判定 |
|---|---|---|---|
| `initplayback`，**缓存命中**（种子化配置＋匹配的加密 key） | `$done({url: "https://init-stream.maasea.workers.dev/?ck=test-client-key&target=https%3A%2F%2Frr1---sn.googlevideo.com%2Finitplayback%3Fabc%26ack%3D1&captionLang=off&blockUpload=true&blockImmersive=true&blockShorts=false"})`——整个请求（URL、clientKey、全部参数）发往作者 Worker | `$done({response: {status: 200, headers: {"Content-Type": "text/plain"}, body: 空 Uint8Array}})`——空响应，App 回退 `v1/player`，无任何第三方请求 | ✅ 核心改动生效 |
| `initplayback`，缓存未命中（无持久化配置） | 空 200 | 空 200 | ✅ 不变 |
| `initplayback`，音乐 UA（`youtubeMusic` 平台键） | 空 200（本例无种子配置） | 空 200 | ✅ 不变 |
| `log_event` | 返回 headers（`content-encoding` 已剥离，其余头保留） | 同左，一字不差 | ✅ 未动 |
| 其他 URL（如 `v1/player`） | `$done({})`（exit） | `$done({})` | ✅ 未动 |

- 语法校验：`node --check sources/youtube.request.js` 通过（Node v24.22.1）。
- 未做：真机验证（见 §5）。模拟 harness 只能证明脚本分支行为，不能证明 YouTube App 在真机上经 `v1/player` 回退后播放与去广告效果与改前一致。

---

## 4. 测试结果汇总

| 测试 | 结果 |
|---|---|
| `node --check sources/youtube.request.js` | 通过（v24.22.1） |
| `node --check` / AST 解析 `build.py` | 通过 |
| `python3 build.py`（重建） | 成功；`[Rule]=2112 [URL Rewrite]=1535 [Header Rewrite]=1 [Body Rewrite rules]=57 [Script]=24 [Map Local]=111 [MITM]=1154`；三次运行输出字节一致 |
| `python3 check.py`（8 项自查） | **ALL CHECKS PASSED（0 warning）**：头部字段、段顺序、script-path 指向自有仓库且文件存在、脚本与 sources 字节一致、arguments 占位符已定义、脚本名唯一、MITM 含 `%APPEND%` 且银行/支付/微信安全域干净且每 host 至少被一条规则引用、无上游残留 script-path |
| youtube.request.js 行为 harness（见 §3.3） | 5 个场景全部符合预期；缓存命中前后对照确证重定向已去除 |
| 生成文件 grep 复核 | `DOMAIN,ads.google.com,REJECT` 在第 2121 行；`kelee` 0 次；`am.didistatic` 0 次；`maasea`/`workers.dev` 在模块内 0 次；`pt-starimg.didistatic.com` 仍在 MITM 与 [URL Rewrite]，未受影响 |

---

## 5. 卡住的地方 / 需 Van 定的事

1. **是否继续拦截 `ads.google.com`**（见 §1.4）：anti-AD 把它列为例外（广告主后台入口）。本阶段按底本配置口径补入；若 Van 决定跟随 anti-AD 放行，删 `PHASE4_RULE_ADDITIONS` 这一条即可。
2. **滴滴小桔充电页去广告暂缺**（见 §2.3）：kelee.one 脚本拿不到也不可转载，该页净化只能日后独立重写。是否立项重写、优先级如何，由 Van 定。
3. **真机验证未做**：`initplayback` 空响应回退 `v1/player` 的路线在社区 no-worker 分叉已有验证（`research/video.md` §2.2），且本阶段模拟 harness 已证分支行为，但**真机上播放是否正常、去广告是否完整，须 Van 或测试机实测**。同样，`ads.google.com` 的 REJECT 是否误伤 Google Ads 后台正常使用，也须真机确认。
4. **`youtube.response.js` 仍未逐行审计**（phase-1 §6 第 2 项遗留）：本阶段按任务红线未读未改。132 KB 压缩 bundle 的行为审计留给后续阶段。
5. **无其他卡点**：三项任务均已完成，无阻塞；未动仓库分支，未推送。

## 6. 改动文件清单

- `sources/youtube.request.js`（重写，见 §3）
- `build.py`（`PHASE4_RULE_ADDITIONS`、`MAPLOCAL_DROP_EXTERNAL`、`MITM_DROP_EXPLICIT` 三处显式增补逻辑＋注释）
- `Van-ADBlock.sgmodule`（build.py 重建产物）
- `scripts/youtube.request.js`（build.py 复制产物，与 sources/ 字节一致）
- `Audit/Sources.json`（更新 4 条目：`sources/youtube.request.js`、`scripts/youtube.request.js`、`sources/DiDiClean.sgmodule`、`Van-ADBlock.sgmodule` 的 SHA256 / 改动说明 / 审计与测试状态）
- `build.log`（追加本次 phase4 构建输出）
- `Audit/phase4-module-fixes.md`（本文件）
- 未动：`sources/youtube.response.js`、`scripts/youtube.response.js`、其他全部 App 脚本与模块、`reference/*`、`~/workspace/user/files/-Mac.conf`、场景配置文件、仓库分支。
