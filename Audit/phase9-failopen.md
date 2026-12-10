# 第九阶段 · 容错（fail-open）审计报告

- 日期：2026-12-10
- 范围：`scripts/` 下 9 个生产脚本（dev/v2-rebuild 顶端 dce17799，第八阶段完成态）
- 依据：任务书 §9（防报错/防卡死/故障降级）、§15.2（单元测试）
- 方法：mock 测试实测（node v24.22.1，`vm` 沙箱桩 Shadowrocket 全局量），
  结论只来自实测，不含真机推断；**只报告问题，不修脚本**
- 交付：本报告 + `Audit/phase9-proposals/failopen-harness/`（runner + 95 用例，
  `node run.js` 可重复运行，退出 0，明细见 `results.json`）
- 脚本 SHA256（审计时点）见附录 A

## 0. 总结论

95 个用例：**76 PASS / 19 FAIL**。FAIL 的含义是“脚本未满足 fail-open 要求”，
不是 harness 故障。

| 脚本 | PASS | FAIL | 结论 |
|---|---|---|---|
| douyin-adblock.js | 11/11 | — | 全部通过，fail-open 完整 |
| jd.js | 10/10 | — | 全部通过，含 base64 三态与嵌套 |
| pinduoduo.js | 7/8 | pdd-07 | 大体量下超时（高） |
| taobao.js | 9/9 | — | 全部通过 |
| weibo_launch.js | 5/8 | wbl-03/04/08 | **无任何 try/catch**（高） |
| weibo_main.js | 6/16 | 10 项 | **入口与多分支无兜底**（高） |
| xiaohongshu.js | 11/12 | xhs-07 | 字符串 data 被改坏（中） |
| youtube.request.js | 7/11 | ytr-06/07/08/09 | 入口 `Et()` 无 try/catch（高） |
| youtube.response.js | 10/10 | — | 全部通过（顶层 try/catch 兜底） |

核心判断：

- **$done 恰好一次**：76 个 PASS 用例全部恰好一次；19 个 FAIL 中 18 个是
  **0 次**（未捕获异常或超时导致请求挂起），1 个是 xhs-07（调用 1 次但返回了
  被改坏的响应体）。
- **“请求挂起”是最严重的 fail-open 失效**：按任务书 §9.2，脚本异常不得造成
  App 加载挂起、无响应。weibo 两脚本与 youtube.request.js 在命中异常输入时
  直接不调 `$done`，Shadowrocket 会一直等到脚本超时——用户看到的是微博打不
  开、视频起播卡住，而不是“广告没去掉”。
- **无无限循环 / 无界递归**：jd.js 递归深度上限 2（`cleanContainer`，第 170 行）；
  其余脚本只有有界 `for` / `while`（正则 `exec` 推进）。唯一性能失控是
  pinduoduo.js 的超线性耗时（§4.5）。
- **无意外出站调用**：9 个脚本热路径均未调用 `$httpClient` / `$task.fetch` /
  `$notification`（除 youtube.response.js 的未匹配路由通知，§5.3）；
  无 `eval`（除 weibo_main.js 一处内部 `eval`，§5.4）、无 `new Function`、
  无动态代码加载、无 `setTimeout` / `setInterval` 驱动的循环。

## 1. 方法与保真度

- 每个用例在全新 `vm` 上下文中执行脚本原文（只读，不改脚本）；
  桩：`$request` / `$response` / `$done`（计数 + 参数摘要）/
  `$persistentStore`（内存 Map，可预置损坏值）/ `$notification`（记录）/
  `$httpClient`（记录调用并立即回调错误，不产生真实网络）。
- 沙箱**不定义** `$task` / `$loon` / `$prefs` / `$notify` / `module` /
  `require`，与 Shadowrocket 一致——这决定两支 Maasea 脚本走 Surge 分支。
  （初期曾误把 `$task` 定义进沙箱，导致 YouTube 脚本全走 QuanX 分支而误报
  `$prefs is not defined`；已修正，过程记录在 harness README。）
- YouTube 两脚本的二进制体按 Surge 适配器语义放在 `$response.body` /
  `$request.body`（`bodyBytes` → `body` 的映射）。
- `vm` 超时 5000 ms，与模块行 `timeout=5` 对齐；超时即判 FAIL。
- 每个用例跑后等待 30 ms，捕获迟到的 `$done`（实测无迟到调用）。
- **未覆盖**：真实 protobuf 响应体（无合法 player/browse 样本，只用空体、
  未知字段体、随机损坏体验证解析与路由层）；真机行为（JSC 与 V8 的异常文案、
  耗时存在差异，结论以“是否调 `$done` / 是否放行”为准，不以毫秒数断言真机）；
  `$done` 之后 Shadowrocket 的真实放行语义。

## 2. 每脚本结论表

### 2.1 douyin-adblock.js — 11/11 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| douyin-01 | 推荐流含广告 | 改后剩 1 条 | PASS |
| douyin-02 | 推荐流无广告 | 原样 | PASS |
| douyin-03 | 空响应体 | `$done({})` | PASS |
| douyin-04 | 畸形 JSON / 二进制体 | `$done({})` | PASS |
| douyin-05 | 缺 `aweme_list` | 原样 | PASS |
| douyin-06 | `aweme_list` 为字符串 | 原样 | PASS |
| douyin-07 | 列表混杂 null/数字/广告 | 剩 4 条 | PASS |
| douyin-08 | 约 4.32MB | 剩 2700 条，约 60 ms | PASS |
| douyin-09 | 未知 URL | 原样 | PASS |
| douyin-10 | `$response.body` 缺失 | `$done({})` | PASS |
| douyin-11 | 综合搜索内嵌广告 | 剩 2 条 | PASS |

结构评价：整个 `main()` 包在 `try/catch` 内，任何解析失败都 `$done({})`；
`$request.url` 缺失时 `indexOf` 抛错同样被 catch。无问题。

### 2.2 jd.js — 10/10 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| jd-01 | 明文 JSON 开屏 | images 清空、showTimesDaily=0 | PASS |
| jd-02 | 整包 base64 | floors 剩 1 条 | PASS |
| jd-03 | JSON 字符串内嵌 base64 | floors 清空 | PASS |
| jd-04 | 既非 JSON 也非合法 base64 | `$done({})` | PASS |
| jd-05 | 非 200 状态 | `$done({})` | PASS |
| jd-06 | 未知 URL | `$done({})` | PASS |
| jd-07 | floors/floorList 类型错误 | floorList 剩 2 条 | PASS |
| jd-08 | functionId 非法百分号编码 | banner 清除（解码失败不阻断） | PASS |
| jd-09 | 约 4.51MB | banner 全清，约 90 ms | PASS |
| jd-10 | data/result 嵌套 base64 | 嵌套 floors 清空 | PASS |

结构评价：入口守卫（URL/类型/状态）+ 外层 `try/catch` 双层；
`unpack` 的三态解包（明文 / JSON 包 base64 / 整包 base64）失败路径均回到
`$done({})`；`cleanContainer` 递归深度上限 2（第 170 行），无失控风险。
`decodeURIComponent` 抛错只影响 `functionId` 取值，不阻断放行。

### 2.3 pinduoduo.js — 7/8 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| pdd-01 | `__NEXT_DATA__` 含广告 key | 广告 key 被滤 | PASS |
| pdd-02 | 推广 div | 移除 + 注入隐藏样式，正常 div 保留 | PASS |
| pdd-03 | 普通页面 | `$done({})` | PASS |
| pdd-04 | `__NEXT_DATA__` 内 JSON 畸形 | 内层 catch 返回原样，样式仍注入 | PASS |
| pdd-05 | 非 200 状态 | `$done({})` | PASS |
| pdd-06 | 未知 URL（缺 from_app_scan） | `$done({})` | PASS |
| pdd-07 | **1.52MB HTML、2 万个 div** | 改后返回 | **FAIL：vm 5000 ms 超时，`$done` 0 次** |
| pdd-08 | 空响应体 | `$done({})` | PASS |

详见 §4.5。

### 2.4 taobao.js — 9/9 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| tb-01 | 视频接口 | duration=0、resources/caches 清空 | PASS |
| tb-02 | 开屏接口 | 时间窗推到 2090、imgUrl 清空 | PASS |
| tb-03 | 弹窗模板 JSON | images/videos 清空、enable=false | PASS |
| tb-04 | 畸形 JSON | `$done({})` | PASS |
| tb-05 | 顶层为数组 | `$done({})` | PASS |
| tb-06 | `data` 为字符串 | `$done({})` | PASS |
| tb-07 | 未知 host | `$done({})` | PASS |
| tb-08 | 未知 path | `$done({})` | PASS |
| tb-09 | 约 4MB splash | 全部失效，约 100 ms | PASS |

结构评价：全程 `try/catch`；`set()` 按原字段类型写值（string/number/boolean
分流），类型不符时不写不抛；`clear()` 只对数组生效。

### 2.5 weibo_launch.js — 5/8 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| wbl-01 | sdkad.php 正常 | ads 清空、push 开屏关闭 | PASS |
| wbl-02 | wbpullad.lua 正常 | cached_ad.ads 清空 | PASS |
| wbl-03 | **sdkad.php 花括号内 JSON 畸形** | `$done({})` | **FAIL：`JSON.parse` 抛错，`$done` 0 次** |
| wbl-04 | **wbpullad.lua 整体非 JSON** | `$done({})` | **FAIL：`JSON.parse` 抛错，`$done` 0 次** |
| wbl-05 | sdkad.php 无花括号 | 原样 | PASS |
| wbl-06 | 未知 URL | 原样 | PASS |
| wbl-07 | 匹配 URL、body 为空串 | 原样 | PASS |
| wbl-08 | **匹配 URL、`$response.body` 缺失** | `$done({})` | **FAIL：`data.match` 抛错，`$done` 0 次** |

详见 §4.3。另注意：wbl-01 实测确认 sdkad.php 返回体后被追加字面 `'OK'`
（第 21 行 `JSON.stringify(data) + 'OK'`），属上游原样行为，非本次审计的
fail-open 问题，仅记录。

### 2.6 weibo_main.js — 6/16 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| wbm-01 | 好友时间线含广告 | 剩 1 条 | PASS |
| wbm-02 | cardlist card_type=118 | 剔除 | PASS |
| wbm-03 | /profile/me | vip 清空、任务卡片剔除 | PASS |
| wbm-04 | /statuses/extend | 相关推荐/关注模块移除 | PASS |
| wbm-05 | 未知 URL | 原样 | PASS |
| wbm-06 | **匹配 URL、body 畸形 JSON** | `$done({})` | **FAIL：`JSON.parse(body)` 抛错，`$done` 0 次** |
| wbm-07 | **持久化 mainConfig 损坏** | `$done({})` | **FAIL：顶层 `JSON.parse` 抛错，`$done` 0 次** |
| wbm-08 | **持久化 itemMenusConfig 损坏** | `$done({})` | **FAIL：同上，`$done` 0 次** |
| wbm-09 | **`statuses` 为数字** | `$done({})` | **FAIL：`data.statuses is not iterable`，`$done` 0 次** |
| wbm-10 | **个人页 `itemId` 为数字** | `$done({})` | **FAIL：`itemId.match is not a function`，`$done` 0 次** |
| wbm-11 | **皮肤预览 `data.skin_info` 缺失** | `$done({})` | **FAIL：`Cannot set properties of undefined`，`$done` 0 次** |
| wbm-12 | **`/2/page` card_group 条目缺 itemid** | `$done({})` | **FAIL：`Cannot read properties of undefined (reading 'includes')`，`$done` 0 次** |
| wbm-13 | **`/search/finder` channelInfo 缺失** | `$done({})` | **FAIL：`Cannot read properties of undefined (reading 'channels')`，`$done` 0 次** |
| wbm-14 | 约 4.64MB 时间线 | 广告全清，约 90 ms | PASS |
| wbm-15 | **匹配 URL、`$response.body` 缺失** | `$done({})` | **FAIL：`JSON.parse(undefined)` 抛错，`$done` 0 次** |
| wbm-16 | **超话 topicHandler、`itemid` 为数字** | `$done({})` | **FAIL：`itemid.indexOf is not a function`，`$done` 0 次** |

详见 §4.1、§4.2。补充：wbm-16 需用户在配置中打开
`removeUnfollowTopic` / `removeUnusedPart` 才走到抛错分支（默认配置下
`topicHandler` 提前返回），触发条件比其余 9 项窄。

### 2.7 xiaohongshu.js — 11/12 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| xhs-01 | v6/homefeed 含广告/带货/商品 | 剩 1 条 | PASS |
| xhs-02 | splash_config | 时间窗推到 2090 | PASS |
| xhs-03 | v10/search/notes | 只留 note | PASS |
| xhs-04 | 畸形 JSON | `$done({})` | PASS |
| xhs-05 | success=false | `$done({})` | PASS |
| xhs-06 | 未知 URL | `$done({})` | PASS |
| xhs-07 | **`data` 为字符串** | `$done({})` | **FAIL：返回了被改坏的 body（见 §4.6）** |
| xhs-08 | images_list 含 null 条目 | `$done({})`（整响应放行） | PASS |
| xhs-09 | 持久化缓存损坏 | 容错读缓存、原样返回 | PASS |
| xhs-10 | 约 4MB homefeed | ads_info 全清，约 60 ms | PASS |
| xhs-11 | 非 200 状态 | `$done({})` | PASS |
| xhs-12 | live_photo/save 缓存补全 | datas 被缓存补全 | PASS |

### 2.8 youtube.request.js — 7/11 PASS

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| ytr-01 | log_event（视频端） | 剥离 content-encoding | PASS |
| ytr-02 | log_event（音乐端、无缓存 key） | 剥离 hot-hash | PASS |
| ytr-03 | log_event（已有缓存 key） | 保留 hot-hash | PASS |
| ytr-04 | initplayback | 空 200 + 清 YouTubeConfig | PASS |
| ytr-05 | 未知 URL | `$done({})` | PASS |
| ytr-06 | **请求头缺 user-agent** | `$done({})` | **FAIL：`.includes` 抛错，`$done` 0 次** |
| ytr-07 | **`$request.headers` 缺失** | `$done({})` | **FAIL：读 `user-agent` 抛错，`$done` 0 次** |
| ytr-08 | **持久化 YouTubeConfig 损坏** | `$done({})` | **FAIL：`JSON.parse` 抛错，`$done` 0 次** |
| ytr-09 | **initplayback、`$argument` 畸形 JSON** | `$done({})` | **FAIL：`JSON.parse($argument)` 抛错，`$done` 0 次** |
| ytr-10 | `$argument` 含未替换 `{{{...}}}` 占位符 | 空 200（占位符守卫生效） | PASS |
| ytr-11 | `$argument` 合法 JSON | 空 200 | PASS |

详见 §4.4 与 §5（Worker 重定向专项确认）。

### 2.9 youtube.response.js — 10/10 PASS（只读审计）

| 用例 | 场景 | 期望 | 结果 |
|---|---|---|---|
| ytp-01 | player + 空 protobuf 体 | `$done` 恰好一次 | PASS（`$done({})`） |
| ytp-02 | player + 随机损坏 protobuf 体 | `$done({})` | PASS |
| ytp-03 | player + 仅含未知字段的合法 protobuf | `$done` 恰好一次 | PASS（`$done({})`） |
| ytp-04 | player + bodyBytes 为 null | `$done({})` | PASS |
| ytp-05 | 未知 youtubei 路径 | `$done({})` + 通知 | PASS（通知 1 条） |
| ytp-06 | 请求头缺 user-agent | `$done({})` | PASS（外层 catch 兜底） |
| ytp-07 | 持久化 YouTubeConfig 损坏 | `$done({})` | PASS（外层 catch 兜底） |
| ytp-08 | 持久化 YouTubeAdvertiseInfo 损坏 | `$done({})` | PASS（外层 catch 兜底） |
| ytp-09 | `$argument` 畸形 JSON | `$done({})` | PASS（外层 catch 兜底） |
| ytp-10 | browse + 空 protobuf 体（音乐端 UA） | `$done` 恰好一次 | PASS（`$done({})`） |

结构评价：入口 `try { Ki() } catch (l) { console.log(String(l)), F.exit() }`
（第 3 行末尾）兜底全部异常路径；`getJSON` 的 `JSON.parse`、
`vi()` 的 user-agent 判定、`decodeParams` 的 `JSON.parse($argument)`、
protobuf `fromBinary` 的解析失败，实测全部落到 `F.exit()` → `$done({})`。
本脚本未修改（冻结逻辑），以下只报告观察，不提改动。

## 3. youtube.request.js 单独说明

### 3.1 它实际做了什么

入口 `Et()`（第 3 行末尾）按 URL 分流（`He()`）：

- `log_event` → `kt()`：剥离 `content-encoding` 头；当持久化配置里没有该平台
  的 `clientKey` 时，同时剥离 `x-youtube-hot-hash-data` 头；返回
  `$done({headers})`（ytr-01/02/03 实测）。
- `initplayback` → `xt()`：清除持久化 `YouTubeConfig` 里该平台的 key，
  返回 `$done({response:{status:200, headers:{"Content-Type":"text/plain"},
  body: 空 Uint8Array}})`，迫使 App 回退到 `v1/player`（ytr-04 实测，
  且实测到一次 `YouTubeConfig` 写操作）。
- 其他 URL → `R.exit()` 即 `$done({})`（ytr-05 实测）。
- 平台判定 `Tt()`：请求头 `user-agent` 含 `music` 即音乐端，否则视频端，
  决定读/写配置时用 `youtubeMusic` 还是 `youtube` 键。

### 3.2 Worker 重定向：确认已无残留

- 全文唯一出现 `worker` 的位置是 Phase 4 注释（“the author's Cloudflare
  Worker redirect was removed per task-book §10.1”），无任何指向第三方
  Worker 的 URL、域名或 `$done` 重定向（无 302、无 `response.url` 改写）。
- 全文唯一 URL 字符串是 protobuf-ts 文档链接（`BigInt unavailable` 报错文案
  内），非请求目标。
- `initplayback` 的回退是**本地空 200**，不是重定向到任何外部地址。

### 3.3 出站调用

热路径 `Et → He → kt/xt/exit` 不调用任何网络接口。`$httpClient` /
`$task.fetch` 只出现在 Env 基类的方法定义里（Surge/QuanX 两套 `fetch`），
本次 11 个用例中**一次也未被调用**（harness 全程记录为 0）。
`$notification` 同样 0 次。唯一写操作是 `initplayback` 时清理
`YouTubeConfig`（预期行为）。

### 3.4 风险点（即 §2.8 的 4 个 FAIL）

`Et()` 调用处**没有任何 try/catch**（文件末尾 `Et();`，第 3 行）。三处可抛点：

1. `Tt()`：`(headers["user-agent"] ?? headers["User-Agent"]).includes("music")`——
   任一请求缺 user-agent 即抛 `TypeError`（ytr-06/07）。
2. `tt()` → `getJSON()`：`JSON.parse($persistentStore.read("YouTubeConfig"))`
   无 try/catch，缓存损坏即抛（ytr-08）。
3. `et()` → Surge 版 `decodeParams`：`JSON.parse($argument)` 无 try/catch；
   模块 `youtube.request.init` 行确实传了 `argument`（`{"captionLang":...}`），
   一旦占位符替换后仍不是合法 JSON 即抛（ytr-09；`{{{...}}}` 未替换时有守卫，
   ytr-10 证明守卫有效）。

后果分流：`log_event` 挂起只影响埋点上报；`initplayback` 挂起则起播请求无
响应，视频无法开始播放。触发概率上 user-agent 缺失在 YouTube App 请求中罕见，
但“缓存损坏 / 参数损坏”属于单点写坏即持续复现的类型。

## 4. 高风险问题（按严重程度排）

### 4.1 [高] weibo_main.js：顶层解析损坏的持久化配置，全部微博接口同时失效

- 位置：第 8 行 `JSON.parse(storeMainConfig)`、第 42 行
  `JSON.parse(storeItemMenusConfig)`，脚本顶层、无 try/catch。
- 实测：wbm-07（mainConfig=`{corrupted json`）、wbm-08
  （itemMenusConfig=`###not json###`）均抛错，`$done` 0 次。
- 影响：该脚本挂载了 20+ 条微博接口（时间线、详情页、个人页、搜索、评论区、
  超话、tab 皮肤等，见模块 `微博去广告` / `微博去广告2` / `微博去广告3`），
  配置一坏即**全部同时挂起**，且每次请求都重复抛错、无自愈。
  触发条件是持久化值损坏（旧版本写入、BoxJS 同步损坏、手动改动等），
  平时不自发损坏，但属于“一次写坏、持续全灭”的单点。
- 提案方向（只作提案）：解析失败时回退默认配置；或把两处解析包进 try/catch。

### 4.2 [高] weibo_main.js：匹配 URL 下的任何解析/类型异常都使请求挂起

- 位置：入口 `let data = JSON.parse(body)`（第 715 行）与各 handler 内多处
  无守卫的属性访问，全程无 try/catch，只有 `$.done({body})` 一个出口
  （第 720 行，异常时到不了）。
- 实测（均为 `$done` 0 次）：
  - wbm-06：body 畸形 JSON → `JSON.parse` 抛错（第 715 行）。
  - wbm-15：`$response.body` 缺失 → `JSON.parse(undefined)` 抛错。
  - wbm-09：`statuses` 为数字 → `for (const s of data.statuses)` 抛
    `not iterable`（第 385 行，`removeTimeLine`）。
  - wbm-10：个人页 `itemId` 为数字 → `itemId.match(...)` 抛错（第 562 行，
    `removeHome`）。
  - wbm-11：皮肤预览 `data.skin_info` 缺失 → 赋值抛错（第 689 行，
    `skinPreviewHandler`）。
  - wbm-12：`/2/page` 的 `card_group` 条目缺 `itemid` →
    `c.itemid.includes(...)` 抛错（第 307 行，`removePage`）。
  - wbm-13：`/search/finder` 的 `channelInfo` 缺失 →
    `data.channelInfo.channels` 抛错（第 244 行，`removeSearchMain`）。
  - wbm-16：超话 `itemid` 为数字 → `cData?.itemid.indexOf(...)` 抛错
    （第 228 行，`topicHandler`；需配置打开相关开关才可达，见 §2.6 补充）。
- 影响：微博任何一个接口改版（字段改名、类型变化、缺字段）都会让对应请求
  无响应，用户看到的是时间线/详情页打不开，而不是“广告没去掉”。
  这是 9 个脚本里 fail-open 缺口最大的一个。
- 提案方向（只作提案）：入口包 try/catch、失败时 `$.done({body})` 原样返回；
  或对各 handler 的关键属性访问加类型守卫。

### 4.3 [高] weibo_launch.js：全文件无任何 try/catch

- 位置：`modifyMain`（第 13–30 行）与顶层 `$done({body})`（第 39 行）。
- 实测（均为 `$done` 0 次）：
  - wbl-03：sdkad.php 花括号内 JSON 畸形 → 第 17 行 `JSON.parse(temp)` 抛错。
  - wbl-04：wbpullad.lua 整体非 JSON → 第 24 行 `JSON.parse(data)` 抛错。
  - wbl-08：`$response.body` 缺失 → 第 15 行 `data.match(...)` 抛错。
- 影响：开屏广告接口（sdkad.php / wbpullad.lua）返回体是 JSONP 式包裹，
  格式一变即挂起；且该脚本挂载的是微博开屏链路，挂起即 App 启动受阻。
- 提案方向（只作提案）：`modifyMain` 包 try/catch、失败返回原 `data`。

### 4.4 [高] youtube.request.js：入口无兜底（见 §3.4）

- 4 个 FAIL（ytr-06/07/08/09），均为 `$done` 0 次。`initplayback` 分支挂起
  直接影响视频起播；`log_event` 分支挂起影响埋点。
- 提案方向（只作提案）：给 `Et()` 加 try/catch 兜底、失败时 `$done({})`；
  或对 `Tt()` / `getJSON` / `decodeParams` 三处单点加守卫。

### 4.5 [高] pinduoduo.js：大体量 HTML 下超线性耗时，超模块 timeout=5

- 位置：第 27 行 `while ((match = tags.exec(body)))` 的 div 扫描循环，
  以及第 10 行 `__NEXT_DATA__` 的 `replace`（`[\s\S]*?` 惰性匹配）。
- 实测（本机 node v24.22.1，mock 环境）：
  - 0.15MB / 2000 div → 131 ms；
  - 0.37MB / 5000 div → 1495 ms；
  - 0.75MB / 10000 div → 6269 ms；
  - 1.52MB / 20000 div → 25867 ms（pdd-07 在 5000 ms vm 超时处被杀，
    `$done` 0 次）。
  - 耗时随体量超线性增长（约平方级），不是线性解析开销。
- 影响：模块行给该脚本设了 `max-size=2097152`（2MB）与 `timeout=5`；
  1.52MB 已远超 5 秒——扫码取件页稍大一点即被 Shadowrocket 杀掉，
  `$done` 不调用，页面打不开。注意 1.52MB 在 `max-size` 之内，
  即“允许进入脚本的体量”本身就足以超时。
- 提案方向（只作提案）：重写 div 扫描为线性算法（单次遍历 + 栈），
  或对超大体直接放行（`body.length` 超阈值即 `$done({})`）。
- 说明：毫秒数是本机 V8 实测，iPhone JSC 绝对值会有差异；但超线性形态
  来自算法本身（反复回溯的惰性匹配 + 逐 token 扫描），与引擎无关。

### 4.6 [中] xiaohongshu.js：`data` 为字符串时响应被改坏而非放行

- 位置：第 334–360 行 `/v6/homefeed` 分支：`for (let item of obj.data)`，
  未校验 `obj.data` 为数组。
- 实测（xhs-07）：`data: "nope"`（字符串）时，`for...of` 逐字符迭代，
  `newItems` 变成 `['n','o','p','e']`，脚本返回了 `data` 被改写成字符数组的
  响应体，而不是原样放行。
- 影响：低频（正常 `data` 为数组）；但属于“改坏而非放行”，违反 §9.1
  “不符合预期的数据结构时保留原始响应”。同类隐患：其余分支多处
  `obj?.data?.length > 0` 同样不对字符串设防，但实测中只有 homefeed 分支
  会实际改写（其余分支对字符串多为只读判断或 `filter` 前有 `Array.isArray`
  守卫——`v4/followfeed`、`v10/search/notes` 等均先判数组）。
- 提案方向（只作提案）：homefeed 分支入口加 `Array.isArray(obj.data)` 守卫。

### 4.7 [中] youtube.response.js：未匹配路由时发系统通知

- 位置：第 3 行附近 `Ki()` 内 `if (e == null) { F.msg("YouTube Enhance",
  "脚本需要更新", "外部资源 -> 全部更新"), F.exit(); }`（ytp-05 实测到 1 条
  `$notification.post`，随后正常 `$done({})`）。
- 现状评估：**当前不可达**。模块 pattern 已把该脚本收窄到 10 条已知
  youtubei/v1 路径（browse/next/player/search/reel_watch_sequence/guide/
  account/get_setting/get_watch/log_event/config），与脚本内路由表 `Mi`
  完全对应；`get_setting` 在脚本内是子串匹配，能覆盖模块的
  `account/get_setting`。因此正常使用下不会触发。
- 风险：后续若放宽模块 pattern（或 YouTube 新增接口），每条未匹配响应都会
  弹一条“脚本需要更新”通知，构成通知刷屏；且通知文案会误导用户以为脚本坏了。
- 提案方向（只作提案）：未匹配路由时静默 `F.exit()`，不发通知；
  或只在 `debug` 模式下通知。

### 4.8 [低] weibo_main.js：`eval(method)` 动态执行

- 位置：第 714 行 `var func = eval(method)`。
- 评估：`method` 只来自 `getModifyMethod()` 的三张内部固定路由表
  （`modifyCardsUrls` / `modifyStatusesUrls` / `otherUrls`），不含任何外部
  输入（URL 只做 `indexOf` 匹配、不拼进 eval 字符串），实测 16 个用例中
  eval 均正常解析为内部函数引用。供应链层面记一笔，不构成当前风险。
- 提案方向（只作提案）：如未来重构，可用函数表查表替代 `eval`。

## 5. 逐项审计（任务书 §9.2 / §15.2 验证项）

### 5.1 `$done` 是否每条路径恰好调用一次

| 脚本 | 结论 |
|---|---|
| douyin-adblock.js | 是（11/11 用例恰好一次；异常路径由 catch 兜底） |
| jd.js | 是（10/10；入口守卫 + 外层 catch） |
| pinduoduo.js | 除 pdd-07 超时 0 次外，其余 7/8 恰好一次 |
| taobao.js | 是（9/9） |
| weibo_launch.js | **否**：wbl-03/04/08 共 3 条异常路径 0 次 |
| weibo_main.js | **否**：wbm-06/07/08/09/10/11/12/13/15/16 共 10 条路径 0 次 |
| xiaohongshu.js | 是（12/12 恰好一次；但 xhs-07 返回了改坏的体） |
| youtube.request.js | **否**：ytr-06/07/08/09 共 4 条路径 0 次 |
| youtube.response.js | 是（10/10；顶层 catch 兜底） |

全量统计：95 用例中 `$done` 恰好一次的 77 个（含 xhs-07 这次“调了但改坏”），
0 次的 18 个，**无任何用例出现 `$done` 调用 2 次及以上**。

### 5.2 未捕获异常的可能

- weibo_main.js：10 处（§4.1、§4.2）。
- weibo_launch.js：3 处（§4.3）。
- youtube.request.js：3 处可抛点、4 个用例（§3.4）。
- 其余 6 个脚本：try/catch 或守卫完整，本次 60 个用例中未观察到未捕获异常。
  （youtube.response.js 的可抛点全部被顶层 catch 接住，实测 10/10 安全放行。）

### 5.3 出错时是否 fail-open 返回原始响应

- douyin / jd / taobao / xiaohongshu（除 xhs-07）/ youtube.response：
  是，异常路径返回 `$done({})`。
- xiaohongshu xhs-07：否，返回改坏的体（§4.6）。
- weibo 两脚本 / youtube.request：否，异常路径不调 `$done`，
  原始响应也到不了 App（§4.1–§4.4）。
- pinduoduo pdd-07：否，超时杀掉，无返回（§4.5）。

### 5.4 无限循环 / 无界递归

- 无无限循环。全部循环均有明确终止条件（数组遍历、正則 `exec` 推进、
  深度上限）。
- 唯一无界风险是 jd.js 的 `cleanContainer` 递归——实测有深度上限 2
  （第 170 行 `if (depth >= 2) return changed`），且嵌套解包同样受该上限约束。
- pinduoduo.js 的 `while (tags.exec(body))` 本身会终止，但耗时超线性
  （§4.5），属于性能失控而非死循环。

### 5.5 意外出站网络调用

全量 grep + mock 运行时记录（95 用例，`$httpClient` / `$task.fetch` 调用计数
全部为 0）：

| 出现位置 | 实际使用 | 结论 |
|---|---|---|
| weibo_main.js Env 类 `get` / `post`（`$httpClient` / `$task.fetch`） | 仅定义，从未被调用 | 无出站 |
| weibo_main.js Env 类 `runScript` / `getScript` | 仅定义，从未被调用；`runScript` 内含 BoxJS httpapi 地址模板（`http://${n}/v1/scripting/evaluate`），**热路径不执行** | 无出站，但该方法存在即构成潜在远程执行面，建议后续专项评估是否删除 |
| youtube.request.js / youtube.response.js Env 类 `fetch` | 仅定义，从未被调用 | 无出站 |
| 其余 6 脚本 | 无任何 `$httpClient` / `$task` / `$notification` 引用 | 无出站 |

### 5.6 `eval` / `new Function` / 动态代码加载

- `eval(`：仅 weibo_main.js 第 714 行一处（§4.8），参数为内部固定方法名。
- `new Function` / `Function(`：9 个脚本均为 0 次。
- 动态代码加载（`getScript` / `runScript` 远程拉脚本）：仅 weibo_main.js
  Env 类内定义，从未被调用（§5.5）。
- 其余脚本无动态代码执行。

### 5.7 `$notification` 使用

- 仅 youtube.response.js 一处实际调用（未匹配路由时，§4.7），其余脚本
  0 次。weibo_main.js 的 Env `msg()` 在本次用例中未被触发（`isMute` 默认
  false，但没有任何 handler 调用 `$.msg`）。

## 6. 其余观察（非 FAIL，供后续参考）

- weibo_launch.js 第 21 行：sdkad.php 正常路径返回 `JSON.stringify(data) + 'OK'`，
  即在 JSON 体后追加字面 `OK`。mock 实测 wbl-01 确认该行为存在，属上游原样
  逻辑，非本次审计的 fail-open 问题，仅记录（若服务端校验严格可能被拒，
  建议后续与上游行为核对）。
- douyin-adblock.js 对无广告响应仍会重新 `JSON.stringify` 后返回（而非
  `$done({})`），内容等价，属正常。
- jd.js 成功路径有 `console.log`（第 191 行），Shadowrocket 下仅写日志，无影响。
- xiaohongshu.js `/v1/note/live_photo/save` 分支：`datas` 为空且缓存有数据时，
  会用缓存**伪造**一条成功响应（xhs-12 实测）。这是功能设计（断网续存），
  非 fail-open 缺陷，但伪造响应与“返回原始响应”原则相逆，记录在案。
- youtube.response.js 的 `Si()` / `Ci()` 缓存读取与 `vi()` UA 判定在损坏输入下
  均被顶层 catch 接住（ytp-06/07/08/09），但代价是整条响应直接放行、
  广告过滤与后台播放增强同时失效——符合 fail-open，不展开。

## 7. 修复优先级建议（提案，不修脚本）

1. **P0**：给 weibo_main.js 入口加 try/catch（失败时 `$.done({body})`），
   并把顶层两处 `JSON.parse` 改为“损坏回退默认配置”（§4.1、§4.2）。
2. **P0**：给 weibo_launch.js 的 `modifyMain` 加 try/catch（§4.3）。
3. **P0**：给 youtube.request.js 的 `Et()` 加 try/catch 兜底（§4.4）。
4. **P1**：重写 pinduoduo.js 的 div 扫描为线性算法，或超大体直接放行（§4.5）。
5. **P2**：xiaohongshu.js homefeed 分支加 `Array.isArray(obj.data)` 守卫（§4.6）。
6. **P2**：youtube.response.js 未匹配路由时静默退出、不发通知（§4.7）。
7. **P3**：评估删除 weibo_main.js Env 类中从未调用的 `runScript` /
   `getScript` / `fetch`（远程执行面清理，§5.5）；`eval` 改查表（§4.8）。

以上均为提案，是否实施、由谁实施，等协调员 / Van 定。

## 附录 A · 审计时点脚本 SHA256

```
e2582a4854439b7a4371c71583cd5f41eb3bb45d3a514a2f549611aab6914aeb  douyin-adblock.js
a8c2ac0c50f1e8697beed9242ad78512b5434e8d27f316dc77c4af160dcd8a27  jd.js
a12d8c81199ddd5167e454fedff9ebaf2de778966a52824526b65bf707f97635  pinduoduo.js
a8f972ae2cdd690bcce1d256565a49630fae2594995aad7fb378985ca9b76466  taobao.js
1ebea73aa974503abf72371cd32bdda86975dbad9beaf4c6f648db6debb75fa6  weibo_launch.js
8c9fd6cf844ce25fedcd71591c090c614a5e8aed7429f8f38e31b24e46b5a887  weibo_main.js
8ebc2e29b48d68200765405b239bc016d73059a391f9d9fcef30b2243d179b15  xiaohongshu.js
1bb97f635eedeb87dc1414e3cfb421860b70f647209cf7e7b806c04759829181  youtube.request.js
f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12  youtube.response.js
```

## 附录 B · 复现

```sh
cd ~/workspace/shadowrocket-module/Audit/phase9-proposals/failopen-harness
node run.js                 # 全部 95 用例，退出 0，汇总见 stdout，明细见 results.json
node run.js --only wbm-07   # 单独复现某一用例
node --version              # v24.22.1（本次实测环境）
```

harness 只读 `../../scripts/`，不写生产文件、不联网、不推送。
