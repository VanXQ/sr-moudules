# Phase 5 微博 W-1 / W-2 提案

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第五阶段（只出提案与审计，不并入模块）
- 对象：`Van-ADBlock.sgmodule`（4,052 行，分支 `dev/v2-rebuild`，HEAD `06ce1ff3`）
- 前置文件：`Audit/phase4-splash-proposals.md` §1.11（W-1、W-2 提案原文出处）
- 范围声明：本文只做分析与推荐，不修改任何生产文件；W-1/W-2 是否采纳由 Van 定。

## 0. 结论先行

| 项 | 结论 |
|---|---|
| W-2（`bootpreload.uve.weibo.com` REJECT） | **有条件采纳**。顺序约束已精确核实（见 §2）：必须排在模块第 1,419 行 `DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 之前。**但以 `DOMAIN` 形式显式增补时，重建位置不稳定**（见 §2.3）；若采纳，建议改写为 `DOMAIN-SUFFIX` 形式（见 §2.4），顺序由升序排列本身保证，并由构建后断言复核。 |
| W-1（三端点 URL-REGEX REJECT-DROP） | **推荐 (c)：放弃 Rule 提案，维持现有 URL Rewrite 的 `- reject-dict`**。其中 `ad/preload` 已被模块第 3,251 行覆盖，W-1 的净新增只有 `push/active`（推送注册，用户可见风险）与 `client/addlog_batch`（日志上报，无广告价值）；且 REJECT-DROP 的静默丢弃对启动期请求不如立即返回空字典（见 §3）。 |
| 微博脚本只读审计 | **未发现外发、窃取凭证或恶意行为**。发现 3 项须在下次重写时修的问题（`eval`、无保护的 `JSON.parse`、`+ 'OK'` 拼坏 JSON）与 1 项卫生问题（单行压缩的 Env 工具类含未调用的联网能力），详见 §4。 |

## 1. 现状核查（模块内微博各段盘点，行号以 HEAD 为准）

### 1.1 [Rule] 段（第 9 行 `[Rule]` ～第 2,301 行 `[URL Rewrite]`）

含微博字样的 Rule 行共 **11 条**（phase4 称 "Rule 8 条"应为开屏关键词子集计数，本文以实测 11 条为准）：

| 行号 | 规则 | 作用 |
|---|---|---|
| 1,419 | `DOMAIN-SUFFIX,uve.weibo.com,DIRECT` | **关键行**：uve.weibo.com 全后缀直连（W-2 的顺序约束对象） |
| 1,420 | `DOMAIN,huodong.weibo.cn,REJECT` | 活动域 |
| 1,421 | `DOMAIN-SUFFIX,biz.weibo.com,REJECT` | 商业域 |
| 1,439 | `DOMAIN,dns.weibo.cn,REJECT` | 微博自有 DNS |
| 1,552 | `DOMAIN,gw5.push.mcp.weibo.cn,REJECT` | 推送网关（与 W-1 的 push 影响评估相关，见 §3.2） |
| 1,553 | `DOMAIN,gw6.push.mcp.weibo.cn,REJECT` | 推送网关 |
| 2,060 | `DOMAIN-SUFFIX,alitui.weibo.com,REJECT` | 推广 |
| 2,113 | `DOMAIN-SUFFIX,dp.im.weibo.cn,REJECT` | — |
| 2,220 | `DOMAIN-SUFFIX,promote.biz.weibo.com,REJECT` | 推广 |
| 2,277 | `DOMAIN-SUFFIX,tui.weibo.com,REJECT` | 推广 |
| 2,298 | `DOMAIN-SUFFIX,zymo.mps.weibo.com,REJECT` | — |

模块内**没有任何一行**提及 `push/active` 或 `addlog_batch`（全文 grep 零命中），也没有 `bootpreload.uve.weibo.com` 的 Rule 行。

### 1.2 其余各段的微博覆盖（与 W-1/W-2 直接相关）

- **URL Rewrite**：第 3,251 行 `^https?:\/\/api\.weibo\.cn\/\d\/ad\/preload - reject-dict`（**W-1 的 ad/preload 部分已被覆盖**，`\d` 含 `/2/`）；第 3,003 行 `push/daily - reject-dict`；第 3,248 行 `push/info - reject-200`；第 3,203 行 `boot.*weibo.com/v\d/ad/realtime - reject-200`。
- **Map Local**：第 4,017 行 `bootpreload.uve.weibo.com/v1/ad/preload` 空 JSON（W-2 的同主机已有机制）；第 4,035 行 `bootrealtime.uve.weibo.com/v[23]/ad/realtime` 空 JSON；第 4,021 行 `api.weibo.cn/2/(ug/checkin/list|push/daily|push/info)` 空 JSON。
- **Script**：第 3,933～3,936 行 4 条（`微博去广告`、`微博去广告1`、`微博去广告2`、`微博去广告3`），与 `sources/weiboad.module` 的 4 条一一对应，脚本路径均指向本仓库 `scripts/weibo_main.js` / `scripts/weibo_launch.js`（审计见 §4）。
- **MITM**：第 4,052 行 hostname 列表含 `api.weibo.cn`、`*.uve.weibo.com`、`bootpreload.uve.weibo.com`、`*.weibo.cn`、`*.weibo.com` 等——`api.weibo.cn` 在 MITM 内，故 Rule 层 URL-REGEX 对其 HTTPS 路径可见，W-1 在技术上可生效（不是 W-1 被否的原因，见 §3）。

## 2. W-2：顺序核查与重建稳定性

### 2.1 约束的精确表述

- **约束行**：模块第 1,419 行 `DOMAIN-SUFFIX,uve.weibo.com,DIRECT`。
- **邻行**：第 1,418 行 `DOMAIN,app.tubemaxapp.com,PROXY`；第 1,420 行 `DOMAIN,huodong.weibo.cn,REJECT`；第 1,421 行 `DOMAIN-SUFFIX,biz.weibo.com,REJECT`。
- **约束原因**：Shadowrocket 的 [Rule] 按文件顺序首条匹配胜出。`bootpreload.uve.weibo.com` 是 `uve.weibo.com` 的子域，会被第 1,419 行的后缀规则命中；`DOMAIN,bootpreload.uve.weibo.com,REJECT` 只有排在第 1,419 行**之前**才生效，排在其后即为死规则。
- **模块内 5 条非 REJECT 行**（全段扫描）：第 10 行 `DOMAIN,ad.12306.cn,DIRECT`、第 1,285 行 `DOMAIN,bsbsb.top,PROXY`、第 1,418 行 `DOMAIN,app.tubemaxapp.com,PROXY`、第 1,419 行（本行）、第 1,428 行 `DOMAIN,dorangesource.alicdn.com,DIRECT`。除第 1,419 行外，其余 4 条与 W-2 无交集。

### 2.2 [Rule] 段不是一张全局有序表

实测结构（[Rule] 段共 2,292 行）：

- 第 10～约 1,390 行：基本按**降序**排列（相邻对 1,226/1,282 为降序，约 95.6%），其余为例外行（置顶行、IP-CIDR 块、URL-REGEX 行、AND 行穿插其中）。
- 其后是若干按**升序**排列的分块：12 行级 DOMAIN 小组、第 1,493～1,621 行 129 条 DOMAIN 升序块、第 1,685～2,012 行 328 条 DOMAIN-SUFFIX 升序块、第 2,013～2,298 行 286 条 DOMAIN-SUFFIX 升序块。
- 结论：[Rule] 段是**多源分块拼接**，每块内部有序、块间无全局顺序。任何"插在某行之前"的显式增补，都依赖构建时把该行放进正确的块、正确的位置，**不是放进去就自动稳定**。

### 2.3 关键发现：v2 域名层输入文件是"类型分块"的

P5 构建的域名层输入 `reference/base-ad-domains-v2.txt`（头注释明言：P5 构建阶段用它替换 [Rule] 段的 DOMAIN / DOMAIN-SUFFIX 行）：

- **A 节（1,472 行）类型分块**：先是 1,091 条 DOMAIN-SUFFIX（升序），其后是 381 条 DOMAIN（升序）。`DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 在后缀块内序号 1008/1091。
- **B 节（328 行）、C 节（287 行）**：全部为 DOMAIN-SUFFIX（升序）。
- **D 节（2 行）**：DOMAIN。

**推论**：若构建按该文件顺序输出域名层，则**全部 DOMAIN 行都在全部 DOMAIN-SUFFIX 行之后**。W-2 若以 `DOMAIN,bootpreload.uve.weibo.com,REJECT` 形式增补进域名层，将落在 `uve.weibo.com,DIRECT` 所在的后缀块之后——**首条匹配胜出，W-2 到货即死**。

**不确定性声明**：`build.py` 不在本阶段工作范围内（未读），无法确认构建是否对域名层做全局重排、是否把 DOMAIN 行排在 SUFFIX 行之前、或是否有"置顶例外"机制。上述推论基于 v2 输入文件的实际排列；只要构建忠实按文件顺序输出，结论成立。**在未核实构建行为前，不得假定显式增补的位置稳定。**

### 2.4 推荐：改写为 DOMAIN-SUFFIX 形式，让排序本身保证顺序

- **推荐形式**：`DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT`（而非 phase4 原文的 `DOMAIN` 形式）。
- **依据**：在 A 节后缀块（升序）内，`bootpreload.uve.weibo.com` 的插入位置为序号 255，远在 `uve.weibo.com`（序号 1008）之前；B、C 节亦为后缀升序块。只要增补进入任一后缀块并参与排序，顺序约束**由排序本身保证**，不依赖构建的块间顺序。
- **覆盖等价性**：`bootpreload.uve.weibo.com` 是单一 API 主机，无实际意义的子域；后缀匹配与精确匹配在真实请求上等价，无扩大拦截面。
- **配套要求**（构建阶段执行，本文件只记录）：
  1. 增补须写入 v2 输入文件的后缀块（或构建的等效位置），而非以 DOMAIN 行追加在文件末尾；
  2. 构建后断言：`DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT` 的行号 < `DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 的行号（建议写入 check 流程）；
  3. 若构建最终采用 DOMAIN 形式，须另设显式"置顶例外"机制并同样断言，否则不采纳。
- **连带影响**：W-2 生效后，第 4,017 行 Map Local（bootpreload 空 JSON）与 MITM 列表中的 `bootpreload.uve.weibo.com` 将不可达（请求在 Rule 层即被丢弃，不再进入 MITM）。属无害冗余，可留作纵深、也可由 P5 构建清理，二者皆可，本提案不作硬性要求。收益是省去该主机的 MITM 解密开销。
- **仍须抓包验证**：W-2 拦截后微博冷启动是否正常（开屏是否消失、有无功能回归），见 §5。

## 3. W-1：三端点分析与三选一推荐

### 3.1 先拆开看：三端点不是一回事

| 端点 | 业务作用（按端点名与微博客户端行为的公开常识推断，须抓包证实） | 模块现状 |
|---|---|---|
| `api.weibo.cn/2/ad/preload` | 开屏/广告预加载：客户端启动时拉取开屏广告素材与配置 | **已覆盖**：第 3,251 行 URL Rewrite `- reject-dict`（`\d` 含 `/2/`），立即返回空字典 |
| `api.weibo.cn/2/push/active` | 推送注册/激活：客户端向微博服务端登记设备推送令牌（APNs token 绑定），是服务端能向该设备发推送的前提 | **零覆盖**：模块内无任何相关行 |
| `api.weibo.cn/2/client/addlog_batch` | 客户端日志批量上报：崩溃/行为/性能日志打包上传，属遥测类 | **零覆盖**：模块内无任何相关行 |

**核心事实**：W-1 的三端点中，只有后两个是净新增；`ad/preload` 的 Rule 化是重复建设。

### 3.2 push/active：用户可见风险

- 拦截 `push/active` 最可能的后果是**微博推送通知收不到**：服务端收不到令牌登记，就不会向该设备推送（点赞/评论/私信提醒等）。这是用户可直接感知的功能损失，不是"广告少了"。
- 不能用"推送网关已拦"来论证风险不存在：模块第 1,552～1,553 行 REJECT 的是 `gw5/gw6.push.mcp.weibo.cn`（微博自有长连接推送通道域名），而 `push/active` 走的是 `api.weibo.cn` 上的令牌登记接口（APNs 路径的前提）。两条是不同的推送机制，拦了前者不等于后者已失效；当前模块下微博推送是否正常，须实测，不能推断。
- 另有间接证据需注意：`weibo_launch.js` 把开屏配置里的 `show_push_splash_ad` 置为 `false`（见 §4.5），说明"推送开屏"这个产品形态确实存在，`push/active` 与开屏推送之间可能存在联动——拦截注册接口是否影响开屏推送的下发、是否反而导致客户端重试，均属未知，须抓包看。

### 3.3 client/addlog_batch：无广告价值，有重试风险

- 该端点是遥测上报，拦它不减少任何广告，只减少数据外发（隐私收益），且须注意两点：
  1. 客户端对上报失败常有重试/补发逻辑；REJECT-DROP（静默丢弃）会让客户端等到自身超时才放弃，比立即返回空响应更容易引发重复请求与电量消耗；
  2. 若 Van 想要的是"少上报"，更合适的动作是立即失败（URL Rewrite `- reject-dict` / `- reject`），而非静默丢弃。

### 3.4 对 phase4 "Rule 层 REJECT-DROP 更彻底"的商榷

- REJECT-DROP 的含义是静默丢弃连接、不返回任何响应；客户端须等自身超时。对开屏预加载这类**启动期、延迟敏感**的请求，静默丢弃可能拖慢应用启动（等超时），而现有 `- reject-dict` 是立即返回空字典、客户端立即走无广告分支。
- "更彻底"只在"不让服务端收到请求"的意义上成立；从客户端体验看，立即失败优于静默超时。因此即便只看 `ad/preload`，Rule 化也不是纯收益。

### 3.5 三选一推荐

**推荐 (c)：放弃 Rule 提案，维持现有 URL Rewrite 的 `- reject-dict`。**

| 选项 | 内容 | 利 | 弊 | 结论 |
|---|---|---|---|---|
| (a) 按原样采纳 | 三端点 URL-REGEX REJECT-DROP | 一条规则全拦；省去三端点的 MITM 开销 | `ad/preload` 重复建设；`push/active` 可能杀死推送通知；`addlog_batch` 静默丢弃易致重试；REJECT-DROP 可能拖慢启动 | **不推荐**：收益为零新增广告拦截，风险为用户可见功能损失 |
| (b) 拆分为仅 ad/preload | 只拦 `ad/preload` | 零副作用（只做已在做的事） | 与第 3,251 行完全等效，纯重复；Rule 化后反而把立即返回变静默丢弃，是退步 | **不推荐**：按字面执行等于无新规则；若理解为"其余两端点不动"，则现状即已满足，无需动作 |
| (c) 放弃 Rule 提案 | 维持第 3,251 行 `- reject-dict` | 零新增风险；开屏预加载已有立即失败的覆盖；推送与上报行为保持现状 | `push/active` 与 `addlog_batch` 继续放行（遥测外发不拦） | **推荐**：W-1 的广告价值为零，风险全在另两个端点上 |

- **若 Van 明确想要拦遥测**：把 `addlog_batch` 单独拆出，另立提案，动作改用立即失败（URL Rewrite `- reject-dict` 或 Rule `REJECT`，不用 `REJECT-DROP`），并抓包确认无重试风暴。这是隐私向的独立决策，不应搭在开屏提案里顺带通过。
- **若 Van 明确想要拦 push/active**：同样单独立项，先做 §5 的推送基线测试，确认当前模块下推送是否正常、拦截后是否停止，再决定。

## 4. 微博脚本只读审计

审计对象（均为只读检查，未修改）：

| 文件 | 大小 | 来源对照 |
|---|---|---|
| `scripts/weibo_main.js` | 25,783 字节，`version = 'v0515.1'` | 与 `sources/weibo_main.js` 逐字节一致（diff 无差异） |
| `scripts/weibo_launch.js` | 999 字节 | 与 `sources/weibo_launch.js` 逐字节一致（diff 无差异） |
| `sources/weiboad.module` | 1,628 字节，作者 ddgksf2013（cherish 上游） | 4 条 Script 与模块第 3,933～3,936 行一一对应；MITM 主机名（`api.weibo.cn, mapi.weibo.com, *.uve.weibo.com, new.vip.weibo.cn`）与模块 MITM 列表一致 |

审计方法：全文通读两脚本；grep 核查 `eval` / `new Function` / `$httpClient` / `$task.fetch` / `getScript` / `runScript` / `Cookie` / `headers` / `token` 的全部命中；逐条确认主流程实际调用的函数。

### 4.1 结论：未发现外发、窃取凭证或恶意行为

- **外部网络请求**：主流程中**无任何外部网络请求**。两脚本只读 `$request.url` 与 `$response.body`，只做本地 JSON 清洗后 `$done({body})`。未访问 `$request.headers`，未读取 Cookie / Token / 认证信息（grep 命中 "header" 均为响应 JSON 体内的 `data.header` 字段访问，不是 HTTP 头）。
- **混淆代码**：广告清洗逻辑本身可读（具名处理函数、`mainConfig` 开关表）。唯一近似混淆的是 `weibo_main.js` 第 707 行的单行压缩 Env 工具类（见 §4.3）。
- **Cookie/Token 读取**：无。`$.getdata` 只读脚本自身持久化存储的两个配置键 `mainConfig`、`itemMenusConfig`（Shadowrocket `$persistentStore`，脚本作用域内），不含任何凭证。
- **Fail-open**：部分显式、部分隐式（见 §4.4）。

### 4.2 问题 1：`eval(method)`（weibo_main.js 第 714 行，低风险但应消除）

```js
let method = getModifyMethod(url);
if(method) {
	var func = eval(method);
	let data = JSON.parse(body);
	new func(data);
	body = JSON.stringify(data);
}
```

- `method` 来自 `getModifyMethod(url)`，返回值只能是 `modifyCardsUrls` / `modifyStatusesUrls` / `otherUrls` 三张硬编码表里的固定字符串（如 `'removeCards'`、`'removeMain'`），**不源自响应体、请求头或任何外部输入**，因此本次审计认定为低风险、无注入可能。
- 但 `eval` 本身是不必要的：应改为函数表映射（如 `const handlers = {removeCards, removeMain, …}; handlers[method](data);`），在下次重写脚本时消除。另注意 `new func(data)` 的写法：函数靠原地修改 `data` 生效，返回值被丢弃，可读性差但无害。

### 4.3 问题 2：Env 工具类含未调用的联网能力（weibo_main.js 第 707 行，卫生问题）

- 第 707 行是整段单行压缩的 chavy BoxJs Env 模板（含 `get` / `post` / `getScript` / `runScript` / `msg` 等方法），可读性差，审计时须逐段展开确认。
- 经确认，该类定义的联网能力**在本脚本主流程中均未被调用**：`this.http`（`$httpClient` / `$task.fetch` / Node `got`）、`getScript(url)`（拉取远程脚本执行）、`runScript`（向 BoxJs 本地 HTTP API `http://<host>/v1/scripting/evaluate` POST 脚本，带 `X-Key`）均为死代码。主流程实际只用了 `$.getdata`、`$.done` 与 `log`。
- 另含 Node 环境分支（`require("fs")` / `require("got")` / `box.dat` 文件读写），在 Shadowrocket 内不执行。
- 建议：下次重写时把 Env 精简为仅 `getdata` / `done` / `log` 的最小实现，删除全部联网与 Node 分支，消除"脚本自带外发能力"的审计噪音。**本次只记录，不改文件。**

### 4.4 问题 3：JSON 解析失败时无显式 fail-open（两脚本均有）

| 位置 | 现状 | 后果 |
|---|---|---|
| `weibo_main.js` 主流程 `JSON.parse(body)` | 无 try/catch | 响应体非 JSON（如服务端返回错误页、空体）时抛异常，`$done` 不执行；能否放行原始响应完全依赖运行时的异常回落，非代码内保证 |
| `weibo_main.js` 顶部 `JSON.parse(storeMainConfig)` / `JSON.parse(storeItemMenusConfig)` | 无 try/catch | 持久化存储值损坏时脚本在启动即抛错，全部处理失效 |
| `weibo_launch.js` 第 2 分支 `JSON.parse(data)` | 无 try/catch | 同上 |
| `weibo_launch.js` 第 1 分支 `JSON.parse(temp)` | 有前置保护（`data.match(/\{.*\}/)` 无匹配时直接返回原 body，显式 fail-open），但匹配到 `{...}` 后解析仍无保护 | 匹配到非法 JSON 时同样抛错 |

- 显式 fail-open 的部分是好的：URL 未命中处理函数时 `method` 为 null、直接返回原 body；`weibo_launch.js` 无匹配时返回原数据。
- 建议：主流程包一层 try/catch，解析失败时 `$done({body: $response.body})`（返回原始响应），并记日志；各处理函数内已有的 try/catch（如 `checkJunkTopic`、`updateFollowOrder`、`tabSkinHandler`）保持。

### 4.5 问题 4：`weibo_launch.js` 把 `+ 'OK'` 拼进 JSON 体（第 1 分支）

```js
return JSON.stringify(data) + 'OK';
```

- 该分支（`sdkad.php`）清空 `ads`、把 `background_delay_display_time` 设为 24 小时、`show_push_splash_ad` 置 `false` 后，返回的响应体是合法 JSON 后缀一个 `OK`，即**非法 JSON**。微博客户端目前显然容忍尾部垃圾（否则开屏脚本早已炸掉），但这是上游遗留的潜在缺陷：客户端一旦严格解析，该响应即失效。
- 建议：下次重写时去掉 `+ 'OK'`。另记：`show_push_splash_ad = false` 说明"推送开屏"形态真实存在，与 §3.2 的 push 联动疑问呼应。

### 4.6 其余核查点（已查，无问题）

- **无 `new Function`**：全文零命中。
- **无 Cookie/Token 读取**：见 §4.1。
- **无外部脚本加载**：除 Env 死代码内的 `getScript` 外，主流程无任何动态加载。
- **非会员皮肤解锁**（`tabSkinHandler` / `skinPreviewHandler`：置 `canUse=1`、`status=1`、替换 `downloadlink`）：属功能项（非会员用自定义 tab 皮肤），非安全问题，记录备查。
- **小毛病**：`updateProfileSkin` 内 `dm = d.image.style.darkMode` 未声明（隐式全局）；`removeMsgAd` / `removeCards` 等函数部分路径返回 `undefined`，但调用方用原地修改、不依赖返回值，故无害。重写时顺手规范即可。

## 5. 抓包验证清单（W-1 / W-2 采纳前必做）

在 iPhone 上用 Shadowrocket 自带请求日志（或配合抓包）验证，按顺序执行：

### 5.1 基线（当前模块，不加任何新规则）

1. 杀掉微博 App 后冷启动，记录启动 30 秒内 `api.weibo.cn/2/` 下的全部请求路径，确认 `push/active`、`client/addlog_batch`、`ad/preload` 是否真实出现、出现时机与次数；
2. 记录 `bootpreload.uve.weibo.com` 与 `bootrealtime.uve.weibo.com` 的请求与响应（确认 Map Local 空 JSON 当前是否生效、开屏是否已消失）；
3. 推送基线：用另一账号给 Van 的微博账号发一条评论/私信，确认当前模块下推送通知能否正常到达（这是判断 W-1 影响的前提）；
4. 记录冷启动耗时（从点击图标到首页可交互），作为对照。

### 5.2 W-2 验证（若采纳后缀形式）

5. 临时加入 `DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT`（放于 `uve.weibo.com` DIRECT 行之前），冷启动 3 次：确认请求日志中该主机被 REJECT、开屏仍消失、首页与信息流功能正常；
6. 反向验证：把该行移到 DIRECT 行之后，确认请求走 DIRECT 且 Map Local 空 JSON 重新接管（证明顺序约束真实存在，非理论推演）；
7. 构建后复核：重建模块后检查两行行号顺序（断言，见 §2.4）。

### 5.3 W-1 验证（仅当 Van 要求单独立项时）

8. 只拦 `push/active`：重复基线第 3 步，确认推送是否停止到达；同时看客户端有无高频重试（同一端点短时间内反复出现）；
9. 只拦 `client/addlog_batch`：观察 10 分钟内该端点请求次数是否异常增多（重试风暴）、有无电量/发热体感变化；
10. 只拦 `ad/preload`（Rule REJECT-DROP 与现有 reject-dict 对照）：各冷启动 3 次，对比启动耗时，确认 REJECT-DROP 是否引入可感知的等待；
11. 上述任一步出现功能回归，立即回退到 (c) 方案。

## 6. 实施建议（给构建阶段的记录，不由本文执行）

1. W-2 若采纳：以 `DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT` 形式写入 v2 域名层输入的后缀块，构建后断言行号顺序（§2.4）；`DOMAIN` 形式不采纳，除非构建提供显式置顶例外机制并同样断言。
2. W-1：不采纳（推荐 c）；`push/active` 与 `addlog_batch` 如需处理，各自单独立项、抓包先行。
3. 微博脚本的 4 项整改（去 `eval`、JSON 解析加保护、去 `+ 'OK'`、精简 Env）在下次脚本重写时一并做，本阶段不改 `scripts/`。
4. 本提案涉及的规则文本（W-1/W-2）源自 fmz200/wool_scripts（GPL-3.0），本文仅作分析引用；若最终采纳，须按任务书口径以自有表述写入，并以抓包验证为准。
