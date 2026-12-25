# 第六阶段 YouTube 响应脚本只读审计

- 审计对象：`scripts/youtube.response.js`（Maasea 2026/7/19 构建，原样收录）
- 审计日期：2026-12-10
- 审计方式：只读。未修改任何工作区文件，未运行 `build.py`，未做 git 操作，未推送。
- 原始文件：132,973 字节，4 行（第 1 行为 `// Build: 2026/7/19 16:16:39`，其余为单行压缩代码）。
- 格式化方法：prettier 3（`babel` 解析器），输出到 `/tmp/yt-audit/formatted.js`，共 7,534 行；`node --check` 语法校验通过。格式化中间文件在 `/tmp/yt-audit/`（`orig.js`、`body.js`、`formatted.js`、`header.txt`），不在工作区。
- 行号口径：本报告所有行号均指格式化后文件 `/tmp/yt-audit/formatted.js` 的行号。原始文件是单行压缩包，无可用行号。
- 审计范围：仅本文件。不含 `youtube.request.js`（另行审计）、不含真机验证。

## 0. 结论摘要

- 文件是 esbuild 打包产物：约 3.0% 打包头、24.7% protobuf-ts 运行时、64.3% 生成的 Protobuf 消息定义、3.8% Maasea 业务逻辑、4.2% 跨客户端 Env 适配器与主入口。业务逻辑本身只有 286 行格式化代码。
- 10 个端点全部走 Protobuf 二进制解码、改字段、再编码回传；不碰媒体流。去广告手段有三类：清 `adPlacements`/`adSlots`、按黑白名单删信息流条目、按 `isAd` 删 Shorts 条目。
- 后台播放机制只有两处：player 响应里把 `pictureInPictureRender` / `backgroundPlayerRender` 的能力 flag 置 true；get_setting 响应里注入两条伪造设置项（item 151 开关、后台播放设置渲染器）。本报告只描述，不评价疗效；该逻辑已冻结，未改动。
- 安全性扫描：无 `eval`、`new Function`、全局 `fetch`、Cookie/Token/鉴权头访问、无主动网络请求调用。`$httpClient` / `$task.fetch` 只以方法定义形式存在于 Env 适配器内，全文件无调用点。`$persistentStore` 只读写两个本地键（广告缓存、onesie 密钥），数据不出设备。
- fail-open 基本成立：外层 try/catch 兜底，任何异常都走 `$done({})` 返回原始响应；未知端点、空响应体也都原样放行。未知字段默认保留并回写。
- 最大的结构性风险是 schema 冻结：Protobuf 定义冻结在 2026/7/19，上游自 2026-07-19 后无更新；YouTube 改版后脚本会静默失效，且无版本校验、无失效告警，唯一信号是用户主观发现广告回来。
- 与上游一致性：`scripts/` 与 `sources/` 两份文件字节相同，SHA256 均为 `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`，与 `Audit/Sources.json` 记录的上游 commit `65075cdb388fc5e3094afd7e7314c67b243f3525` 及 akiralereal 的 pin 一致。
- 与 `research/video.md` §2 有三处出入（见 §7），其中一处是字段名出入：构建产物里不存在 `miniPlayer` 字段，实际字段是 `pictureInPictureRender`。

---

## 1. 结构划分

### 1.1 五段划分

| 段 | 格式化行范围 | 行数 | 占比（按行） | 内容 |
|---|---|---|---|---|
| A. esbuild 打包头 | 1–224 | 224 | 3.0% | `__require` / `__toESM` 等模块加载辅助函数（`gi`、`g`、`pe`、`h`） |
| B. protobuf-ts 运行时（vendored） | 225–2084 | 1,860 | 24.7% | base64 编解码、未知字段处理、WireType 枚举、BinaryReader/BinaryWriter、MessageType 基类、默认读写选项 |
| C. 生成的 Protobuf 消息定义 | 2085–6931 | 4,847 | 64.3% | 83 个消息类型，每个含 `internalBinaryRead` / `internalBinaryWrite` |
| D. Maasea 业务逻辑 | 6932–7217 | 286 | 3.8% | 端点 handler、广告判断、字幕注入、路由表 `Mi`、分发函数 `ii` |
| E. Env 适配器与主入口 | 7218–7534 | 317 | 4.2% | Surge / QuanX / Loon 三分支 Env 类、参数解析、持久化读写、主入口 `Ki` 与外层 try/catch |

区分方法：

- A 段以 `(() => {` 开头，`var fi = Object.create` 等辅助函数，无业务标识。
- B 段无 `youtube.` 命名空间字符串，含 `readUnknownField` / `writeUnknownFields` 默认值（见 §5.4）、`Symbol.for("protobuf-ts/unknown")`。
- C 段每类以 `super("youtube.…", […])` 定义字段表，可逐类清点（见 1.2）。
- D 段以 `function Ni(l)`（6932 行）开始、`function ii(l)`（7200 行）结束，函数名均为短标识符，无 `super(` 调用。
- E 段以 `var uc = g(h(), 1)`（7218 行）开始，含 `$request` / `$response` / `$done` / `$persistentStore` 等客户端全局量，D 段不含这些。

### 1.2 C 段：83 个消息类型

按命名空间分组（括号内为个数，共 83）：

| 命名空间 | 个数 | 说明 |
|---|---|---|
| `youtube.component` | 5 | Label、Run、ResponseContext、ServiceTrackingParam、Param（通用组件） |
| `youtube.response.browse` | 22 | Browse、Content、SingleColumnResultsRenderer、TabRenderer、SectionListRenderer、ItemSectionRenderer、RichItemContent、VideoRendererContent、VideoInfo、VideoContext、VideoContent、RenderInfo、LayoutRender 等 |
| `youtube.response.next` | 3 | Next、Content、NextResult |
| `youtube.response.search` | 2 | Search、OnResponseReceivedCommand |
| `youtube.response.player` | 17 | Player、AdPlacement、AdPlacementRenderer、PlayabilityStatus、PictureInPictureSupportedRenderer、BackgroundSupportedRenderer、PictureInPictureAbility、BackgroundAbility、PlaybackTracking、Tracking、Captions、PlayerCaptionsTrackListRenderer、CaptionTrack、AudioTrack、TranslationLanguage、AdSlot、AdSlot.Render |
| `youtube.response.shorts` | 7 | Shorts、Entry、Command、ReelWatchEndpoint、AdClientParams、Overlay、ReelPlayerOverlayRenderer |
| `youtube.response.guide` | 5 | Guide、Item、GuideSectionRenderer、RendererItem、guideEntryRenderer |
| `youtube.response.setting` | 11 | Setting、SettingItem、BackgroundPlayBackSettingRenderer、SettingCategoryCollectionRenderer、Icon、SubSetting、SettingBooleanRenderer、ServiceEndpoint、SetClientSettingEndpoint、SettingData、ClientSettingEnum |
| `youtube.response.watch` | 2 | Watch、Content |
| `youtube.response.config` | 7 | Config、ResponseContext、GlobalConfigGroup、ColdConfigGroup、HotConfigGroup、MediaHotConfig、OnesieHotConfig |
| `youtube.ump.encrypted` | 2 | EncryptedInnertubeResponsePart、OnesieInnertubeResponse |

补充：

- `youtube.ump.encrypted.*` 两个类型在 D、E 段中无任何引用（grep 仅命中定义处，`Wi` 只在 6931 行定义处出现一次）。属已 vendored 但未接线的 schema，本响应脚本不走 UMP/Onesie 解密路径。
- 字段号使用 YouTube 服务端原值，含大号扩展字段，如 `PictureInPictureSupportedRenderer.pictureInPictureAbility` 字段号 151635310、`BackgroundSupportedRenderer.backgroundAbility` 字段号 64657230、`HotConfigGroup.mediaHotConfig` 字段号 138536474。

### 1.3 路由表与消息类型映射

路由表 `Mi`（7188–7198 行），按表中顺序匹配，分发函数 `ii`（7200–7217 行）用 `url.includes(path)` 做子串匹配，取第一个命中项：

| path | 消息类型变量 | 消息类型 | handler | 格式化行 |
|---|---|---|---|---|
| `browse` | `qr` | Browse | `Tr` | 7189 |
| `next` | `re` | Next | `Tr` | 7190 |
| `player` | `oe` | Player | `Ai` | 7191 |
| `search` | `Yr` | Search | `Tr` | 7192 |
| `reel_watch_sequence` | `zr` | Shorts | `Di` | 7193 |
| `guide` | `Zr` | Guide | `$i` | 7194 |
| `get_setting` | `Qr` | Setting | `ji` | 7195 |
| `get_watch` | `ei` | Watch | `Vi` | 7196 |
| `config` | `kr` | Config | `ri` | 7197 |
| `log_event` | `kr` | Config | `ri` | 7198 |

注意：`config` 与 `log_event` 共用同一消息类型与同一 handler；`search` 与 `browse`/`next` 共用 `Tr`。

---

## 2. 业务逻辑逐端点说明

### 2.1 公共辅助函数

- `ce(l, key, callback)`（6946 行）：对解码后的消息对象做栈式深度遍历，找到键名为 `key` 的节点即调回调；回调返回真值时立即停止遍历、只处理第一个匹配节点；回调无返回值时继续遍历全部节点。这个“找到即停 vs 遍历全部”的区别直接影响各 handler 的覆盖范围（见各节）。
- `ni(bytes)`（7015 行）：Boyer-Moore-Horspool 子串查找，在字节数组里找 `pagead`（字节 `[112, 97, 103, 101, 97, 100]`）。输入长度小于 1000 字节时直接返回 false，不查找。
- `Ui(msg)`（7037 行）：取消息的全部未知字段（`d.list`），任一未知字段的 `data` 含 `pagead` 即返回 true。
- `Ei(unknownField, adCache)`（7040 行）：按未知字段的字段号 `no` 查黑白名单；无记录时用 `ni(data)` 判断并把字段号写入黑名单或白名单，标记 `dirty`。
- `Fi(richItem, adCache)`（7047 行）：取 `renderInfo.layoutRender.eml` 的 `|` 前半段：白名单命中则不是广告；黑名单命中或匹配正则 `/shorts(?!_pivot_item)/` 则判定为广告；否则用 `Ui` 扫描 `videoInfo.videoContext.videoContent` 的未知字段，扫描结果写入黑白名单。
- `Li(richItem, adCache)`（7067 行）：若该条目有未知字段，取第一条未知字段走 `Ei`；否则走 `Fi`。
- `Ir(msg, adCache)`（7071 行）：遍历全部 `richItemContents` 节点，逐条调 `Li`，判定为广告的用 `splice` 删掉。
- `Br(playerMsg, captionLang)`（7012 行）：player 通用处理，依次调 `Ni`、`Si`、`Pi`。
- `Oi`（6956 行）：11 种翻译语言映射表：de、ru、fr、fil、ko、ja、en、vi、zh-Hant、zh-Hans、und。其中 `und` 的值是 `@VirgilClyne`（作者署名，非语言名）。

### 2.2 browse / next / search — handler `Tr`（7083 行）

- 共用同一 handler，逻辑就是 `Ir`：遍历响应中全部 `richItemContents` 节点，逐条判断，删广告条目。
- 判断依据（`Li` → `Ei` / `Fi`）：未知字段首字段号是否在黑名单、布局字符串 `eml` 是否在黑名单或含 `shorts`（`shorts_pivot_item` 除外）、未知字段二进制内容是否含 `pagead`。
- 黑白名单初始状态（`Gi`，7472 行）：`whiteNo`、`blackNo`、`whiteEml` 均为空，`blackEml` 预置一项 `inline_injection_entrypoint_layout.eml`，`dirty` 为 false。运行中学习到的字段号与 eml 会追加进名单。
- 名单持久化（`si` / `li`，7481 / 7493 行）：存在 `$persistentStore` 键 `YouTubeAdvertiseInfo`，带版本号 `1.0`（`oi`，7471 行）；读取时版本不符则丢弃重建；仅当 `dirty` 为 true 时写回。
- 不改动任何非广告条目；不改动 `adPlacements` 之类字段（browse/next/search 响应里没有 player 的广告字段）。

### 2.3 player — handler `Ai`（7086 行）

调 `Br`，三步（注意：`bodyChanged` 恒为 true，即 player 响应每次都会被重新序列化回传，见 §5.5）：

1. `Ni`（6932 行）：清广告。
   - `adPlacements.length = 0`（若存在）。
   - `adSlots.length = 0`（若存在）。
   - 删除 `playbackTracking.pageadViewthroughconversion`（广告追踪字段）。
2. `Si`（6937 行）：能力 flag 翻转（详见 §3）。
3. `Pi`（6969 行）：字幕翻译注入，仅当参数 `captionLang` 不为 `off` 时执行；模块默认值与 `ai()` 默认值均为 `off`，即默认不执行。
   - 找到第一个 `captionTracks` 节点即停（`ce` 回调返回 true），其余 `captionTracks` 节点不处理。
   - 把全部已有字幕轨的 `isTranslatable` 置 true。
   - 若请求语言不是已有原生轨（优先级表 `{[captionLang]: 2, en: 1}` 未命中 2），追加一条伪造字幕轨：`baseUrl` 为原最佳轨 URL 加 `&tlang=<lang>`，名称 `@Enhance (<lang>)`，`vssId` 为 `.<lang>`，`languageCode` 为请求语言。
   - 若存在 `audioTracks`，把默认字幕轨索引指向新轨（或原最佳轨），`captionsInitialState` 置 3。
   - 用 `Oi` 全表重写 `translationLanguages`（11 种语言）。

### 2.4 reel_watch_sequence — handler `Di`（7089 行）

- 倒序遍历 `entries`，删掉 `command.reelWatchEndpoint.adClientParams.isAd` 为真值的条目。
- 判定标准就是 `isAd` 这一个布尔字段；不检查 overlay 是否存在（与 `research/video.md` §2.2 的描述不同，见 §7 D2）。
- `entries` 不存在时 `bodyChanged` 为 false，原样放行。

### 2.5 guide — handler `$i`（7097 行）

- 待删 browseId 清单：`SPunlimited` 恒删；`FEuploads`（上传按钮）当参数 `blockUpload` 为 true 时删；`FEmusic_immersive`（选段/沉浸式按钮）当 `blockImmersive` 为 true 时删；`FEshorts`（Shorts 按钮）当 `blockShorts` 为 true 时删。
- 遍历全部 `rendererItems` 节点（回调无返回值，不提前停），取每项 `iconRender.browseId` 或 `labelRender.browseId`，命中清单即 `splice` 删掉。
- 参数默认值（`ai()`，7462 行）：`blockUpload` true、`blockImmersive` true、`blockShorts` false。模块 `#!arguments`（`Van-ADBlock.sgmodule` 第 6 行）默认值与之一致。

### 2.6 account/get_setting — handler `ji`（7115 行）

- 注入两条伪造设置项（详见 §3.2）。`bodyChanged` 恒为 true。
- 注意：注入只作用于第一个匹配节点（`ce` 回调在 `categoryId === 10135` 时返回 push 的返回值即真值，遍历即停）；若响应里有多个 `categoryId` 为 10135 的分类，只处理第一个。

### 2.7 get_watch — handler `Vi`（7157 行）

- 遍历 `contents` 数组每一项：有 `player` 子消息的调 `Br`（即 `Ni` + `Si` + `Pi`，含能力 flag 翻转与字幕注入）；有 `next` 子消息的调 `Ir`（删广告条目）。
- `bodyChanged` 为 `contents.length > 0`，即只要有内容就重序列化。

### 2.8 config / log_event — handler `ri`（7166 行）

- 不修改响应体，`bodyChanged` 恒为 false；响应原样放行。
- 只做一件事：从 `responseContext.globalConfigGroup.hotConfigGroup.mediaHotConfig.onesieHotConfig` 取 `clientKey` 与 `encryptKey`，用 `Q`（289 行，Uint8Array → base64 字符串）编码后，按平台键（`youtube` 或 `youtubeMusic`，由请求 User-Agent 是否含 `music` 决定，`vi` / `Wr`，7453 / 7458 行）存入持久化状态；与已存值相同则不写。
- `onesieHotConfig` 缺失时直接返回不改动；`clientKey` 或 `encryptKey` 为空时打一条 `console.log`（中文“异常：hotConfig 未包含完整的 onesie key”，约 7175 行）后返回不改动。
- 持久化键为 `YouTubeConfig`；本文件内对该键只有“读来比对、写新值”两种操作，不在其他地方消费。密钥的实际用途在请求脚本侧，不在本文件审计范围内。

### 2.9 参数来源

- `ai()`（7462 行）：默认参数 `{captionLang: "off", blockUpload: true, blockImmersive: true, blockShorts: false}`。注意：默认参数里没有 `debug`。
- Surge 分支 `decodeParams`（7347 行）：仅当 `$argument` 为字符串且不含 `{{{` 占位符时才 `JSON.parse` 合并；否则用默认值。模块 `Van-ADBlock.sgmodule` 第 6 行定义了 `#!arguments` 默认值，第 3909 行的 `argument` 用 `{{{…}}}` 占位符引用它们，正常安装时由客户端替换。
- Loon 分支 `decodeParams` 按 key 逐个取 `$argument` 对象属性；QuanX 分支继承基类实现（不解析，直接返回默认参数对象）。

---

## 3. 后台播放机制的精确描述（只描述，不评价疗效）

### 3.1 player 侧：`Si`（6937–6945 行）

对 `playabilityStatus` 对象做两处覆盖写入（无条件覆盖，不做存在性检查；`playabilityStatus` 缺失时会抛错，见 §5.3）：

```js
e.pictureInPictureRender = me.create({
  pictureInPictureAbility: { active: true, f4: 0, f6: 0, f8: 1 },
});
e.backgroundPlayerRender = ge.create({
  backgroundAbility: { active: true },
});
```

- `me` 是 `youtube.response.player.PictureInPictureSupportedRenderer`（类 `Nn`，4753 行）；`ge` 是 `youtube.response.player.BackgroundSupportedRenderer`（类 `Sn`，4808 行）。
- 在 `PlayabilityStatus` 消息定义（4676 行）中，这两个字段的字段号分别是：`pictureInPictureRender` 为 21 号，`backgroundPlayerRender` 为 11 号。
- `pictureInPictureAbility` 的字段除 `active: true` 外另有三个未命名字段 `f4: 0`、`f6: 0`、`f8: 1`；这三个字段在生成代码里的名字就是 `f4` / `f6` / `f8`，其业务含义未确认。
- `backgroundAbility` 只写了一个字段 `active: true`。
- 文件全文不含字符串 `miniPlayer`（不区分大小写 grep 无命中），也不含 `pipAbility`。`research/video.md` §2.3 所写的 `playabilityStatus.miniPlayer.miniPlayerRender.active` 与本构建产物的实际字段名不符（见 §7 D1）。
- `get_watch` 的每条 `player` 子消息同样经过 `Br` → `Si`，即同样被写入这两个字段。

### 3.2 get_setting 侧：`ji`（7115–7156 行）

向设置响应注入两条伪造设置项：

第一条：画中画开关（布尔型设置项）。

- 定位：遍历 `settingItems`，找第一个 `categoryId === 10135` 的分类，向其 `subSettings` 数组追加一个 `SubSetting`（变量 `Re`，类 `Zn`）。
- 内容：`settingBooleanRenderer`，`itemId` 为 0；启用端点与禁用端点均为 `setClientSettingEndpoint`，`settingData.clientSettingEnum.item` 为 151，`boolValue` 在启用端点为 true、禁用端点为 false。

第二条：后台播放设置渲染器。

- 定位：直接追加到顶层 `settingItems` 数组末尾（`_.create(…)`，`_` 为 `SettingItem` 类型，类 `Xn`）。
- 内容：`backgroundPlayBackSettingRenderer`，字段为 `backgroundPlayback: true`、`download: true`、`downloadQualitySelection: true`、`smartDownload: true`、`icon: {iconType: 1093}`。

其余说明：

- 两条注入均不读取、不修改任何已有设置项，只做追加。
- `l.settingItems` 本身不存在（undefined）时，`ce` 遍历无操作，但随后 `l.settingItems.push(…)` 会抛 TypeError，由外层 try/catch 接住并原样放行（见 §5.3）。
- 本报告只描述注入内容，不评价其是否能让客户端出现开关、开关是否生效、音乐视频是否能后台播放。疗效不在本次审计范围内，且该逻辑已冻结。

---

## 4. 安全性扫描

逐项结论（行号为格式化文件行号；“无调用”指全文件 grep 无命中）：

| 检查项 | 结论 | 位置 |
|---|---|---|
| `eval(` | 无 | — |
| `new Function` | 无 | — |
| 全局 `fetch(` | 无 | — |
| `XMLHttpRequest` / `WebSocket` | 无 | — |
| `setTimeout` / `setInterval` | 无 | — |
| `$httpClient` | 仅出现在方法定义内，无调用 | 7328 行（Surge 分支 `Ve.fetch` 方法体内） |
| `$task.fetch` | 仅出现在方法定义内，无调用 | 7411 行（QuanX 分支 `G.fetch` 方法体内） |
| Env 类的 `fetch` 方法 | 两个分支各定义了一个（Surge 版 7323 行、QuanX 版 7401 行），但全文件无任何 `.fetch(` 调用点（除 7411 行方法体自身外） | 定义 7323、7401 行；调用 0 处 |
| `$persistentStore.read` / `.write` | 有。Surge 分支 `getVal` / `setVal`（7312 / 7315 行）；调用点只有两处 | 读广告缓存 7482 行、写广告缓存 7497 行；读 onesie 配置 7501 行、写 onesie 配置 7504 行 |
| `$prefs.valueForKey` / `setValueForKey` | 有，QuanX 分支的 `getVal` / `setVal`（7392 / 7395 行）；同上，只有上述两个键 | 同上 |
| `$notification.post` / `$notify` | 有。Surge 分支 `Ve.msg` 内调 `$notification.post`（7321 行）；QuanX 分支 `G.msg` 内调 `$notify`（7399 行）；唯一调用点是未知端点分支 | 定义 7321 行；调用约 7518 行（`Ki` 内 `F.msg("YouTube Enhance", "脚本需要更新", "外部资源 -> 全部更新")`） |
| Cookie / Token / 鉴权头 | 无任何读取。全文无 `Cookie`、`Authorization`、`token`（不区分大小写）字符串 | — |
| 请求头读取 | 仅读 User-Agent 一处 | 7455 行（`vi()`：`F.request.headers["user-agent"] ?? F.request.headers["User-Agent"]`，仅判是否含 `music`） |
| 请求体读取 | 无。只读 `$request.url` 与上述 User-Agent；不读 `$request.body` | 入口 `Ki`（7506 行）只取 `F.request.url` 与 `F.response.bodyBytes` |
| 响应体写入 | 只写响应体本身。`$done` 时只带 `bodyBytes`（Surge 分支 `done` 内转为 `body`） | 7344 行（Surge `done`）、7525 行（`Ki`） |
| 主动网络请求 | 运行期无。两个 `fetch` 方法定义存在但无调用；无其他发请求的代码路径 | 见上 |
| `String.fromCharCode` | 一处，在 protobuf-ts 运行时的 base64 解码辅助函数内（42 行），不构成动态代码执行 | 42 行 |
| 不透明大段 Base64 / 混淆常量 | 无。文件内无大段不透明字符串常量；唯一的字节字面量是 `ni` 里的 `pagead` 字节数组 `[112, 97, 103, 101, 97, 100]`（7015 行），含义明确 | 7015 行 |
| 持久化存储内容 | 两个键，均只存本脚本自己的运行数据：`YouTubeAdvertiseInfo`（广告黑白名单，版本号 `1.0`）、`YouTubeConfig`（onesie 的 clientKey/encryptKey 经 base64 编码后的字符串）。无设备标识、无账号信息、无浏览记录 | 7449 行（键名定义 `fe`） |

补充说明：

- Env 适配器是三客户端通用模板：检测顺序为 `$loon` 存在 → Loon 分支，`$task` 存在 → QuanX 分支，否则 Surge 分支（约 7229–7238 行）。按该检测逻辑，Shadowrocket（无 `$loon`、无 `$task` 时）走 Surge 分支，使用 `$persistentStore` / `$notification` / `$httpClient`。`$task` 是否存在于 Shadowrocket 运行时未单独验证，此处只陈述代码的检测逻辑。
- `$httpClient` 与 `$task.fetch` 的存在属于“定义了但未调用”的死代码：按任务书 §10.3 应记录在案，但不构成运行期外发。
- 脚本不读取、不发送、不存储任何用户账号、Cookie、Token、设备标识、观看记录。

---

## 5. fail-open 行为

### 5.1 兜底链

主入口 `Ki`（7506–7529 行）与文件末尾的外层 try/catch（7530–7533 行）构成三层兜底：

```js
try {
  Ki();
} catch (l) {
  (console.log(String(l)), F.exit());
}
```

`F.exit()` 即 `$done({})`（`ue.exit`，7278 行）：不带 body，客户端返回原始响应。

### 5.2 逐分支 fail-open 核对

| 场景 | 行为 | 是否原样放行 |
|---|---|---|
| URL 不匹配 10 个端点中任何一个（`ii` 返回 null） | 弹一条系统通知（“脚本需要更新”），然后 `$done({})` | 是（但有一次通知副作用，见 §8 一般问题 G2） |
| 响应体为空（`bodyBytes == null`） | `ii` 返回 `{action: "exit"}`，`Ki` 走 `$done({})` | 是 |
| Protobuf 解码失败（`fromBinary` 抛错，如字段 wire type 与 schema 不符、截断数据） | 抛到外层 try/catch，`console.log` 后 `$done({})` | 是 |
| handler 内抛错（如 `playabilityStatus` 缺失时 `Si` 赋值、`settingItems` 缺失时 `ji` 的 push、User-Agent 头缺失时 `vi()` 的 `.includes`） | 抛到外层 try/catch，`console.log` 后 `$done({})` | 是（整个端点不生效，而非部分生效） |
| 重新编码失败（`toBinary` 抛错） | 同上，外层接住后 `$done({})` | 是 |
| 字段缺失（可选字段不存在） | 多数 handler 有防御：`?.` 与 `??`（如 `Di` 的 `l.entries?.length ?? 0`、`ri` 的多层 `?.`）；缺失即跳过或返回不改动 | 是 |
| 响应体为空对象 / 空数组 | `Tr` / `Di` / `Vi` 均返回 `bodyChanged: false` 或等效不改动；`Ai` 与 `ji` 例外，见 §5.5 | 是（除 §5.5 两项外） |
| 未知字段（YouTube 新增字段） | 默认保留：读选项 `readUnknownField: true`（599 行 `Fr`）、写选项 `writeUnknownFields: true`（731 行 `Ar`）；未知字段存入 `Symbol.for("protobuf-ts/unknown")` 数组（312 行 `d.onRead`），序列化时原样写回（319 行 `d.onWrite`） | 是（且回写时保留） |
| `$done` 可靠性 | 所有出口都经过 `F.exit()`（`$done({})`）或 `F.done({bodyBytes})`（`$done({body})` / `$done({bodyBytes})`）；无分支遗漏 `$done`；无重复调用 `$done` 的路径（`Ki` 内 `F.msg` 后 `F.exit()` 即 `return`） | 是 |

### 5.3 值得注意的 fail-open 细节

- `ii` 的路由用 `url.includes(path)` 做子串匹配（7201 行）。模块的 `[Script]` pattern 已把 URL 限定在 10 个端点内，实测中匹配是精确的；但单看脚本，匹配依赖模块 pattern 的精确性，URL 查询串里若出现另一端点名字会误路由（见 §8 一般问题 G3）。
- `vi()`（7453 行）：两个 User-Agent 头都不存在时，`undefined.includes` 抛 TypeError，由外层接住后原样放行。YouTube App 正常都会带 UA，实际触发概率低。
- `Si` 假设 `playabilityStatus` 存在；`ji` 假设 `settingItems` 存在。缺失时整个端点不生效，而非跳过缺失部分。这是 fail-open 的一种，但属于“全有或全无”。
- `Ei` 只检查每条 richItem 的第一条未知字段（`d.list(l)[0]`，7068 行）。若第一条未知字段是良性的、而后面的未知字段含 `pagead`，该条目会被漏判（进白名单）。见 §8 提示 P4。

### 5.4 未知字段的默认处理（与 §6 相关）

- 读默认 `Fr = {readUnknownField: true, …}`（599 行）；写默认 `Ar = {writeUnknownFields: true, …}`（731 行）。
- 因此：YouTube 新增字段不会导致解析失败，只会被当作未知字段保留并回写；只有当 YouTube 复用已有字段号改 wire type、或改已有字段的语义时，才会出问题（见 §6）。

### 5.5 总是重序列化的两个 handler

- `Ai`（player）：`bodyChanged` 恒为 true。即使 `captionLang` 为 `off` 且响应里无任何广告字段，player 响应也会经历一次完整解码再编码。
- `ji`（get_setting）：`bodyChanged` 恒为 true（每次都至少追加一条后台播放设置项）。
- 其余 handler（`Tr`、`Di`、`$i`、`Vi`、`ri`）只在确实改动时才回写 body；无改动时走 `$done({})`，不碰原始字节。
- 重序列化本身不丢数据（未知字段保留），但属于不必要的编解码开销，且理论上存在“解码—编码往返引入差异”的风险面。见 §8 一般问题 G5。

---

## 6. schema 冻结风险

### 6.1 冻结事实

- 构建时间戳：`// Build: 2026/7/19 16:16:39`（文件第 1 行）。
- 上游仓库 Maasea/sgmodule 最后推送为 2026-07-19，此后无更新（`research/video.md` §2 核查，2026-12-10）。本文件即该构建的原样收录。
- 83 个消息类型的字段号、字段名、字段类型全部冻结在 2026/7/19 的 YouTube 服务端形态。

### 6.2 静默失效机制

Protobuf 对未知字段宽容，失效分四种，表现不同：

| YouTube 侧变化 | 本脚本表现 | 是否报错 | 是否可察觉 |
|---|---|---|---|
| 新增字段（新字段号） | 被当作未知字段保留并回写；handler 看不到它 | 否 | 否（新广告字段会被漏掉，静默漏删） |
| 已有字段改名但字段号不变 | 解码仍按旧字段名解析；handler 继续改旧字段 | 否 | 否（改错位置等于没改） |
| 已有字段改语义（如 `isAd` 改含义、`eml` 格式改了） | 判断逻辑继续跑，但结论错误；黑白名单按旧语义积累 | 否 | 否（误判或漏判，无日志） |
| 已有字段号被复用并改 wire type | `fromBinary` 按旧类型解析失败，抛错 → 外层接住 → 整个端点原样放行 | 是（仅 `console.log`） | 否（用户只会看到广告回来，无提示） |
| 端点 URL 或响应结构大改 | `ii` 路由不到或解码失败 → 原样放行；未知端点时弹一次“脚本需要更新”通知 | 仅路由不到时有通知 | 部分可察觉 |

### 6.3 叠加风险：持久化的广告黑白名单按字段号缓存

- `Ei` 把“字段号 → 是否广告”的结论写入 `$persistentStore`（键 `YouTubeAdvertiseInfo`，版本 `1.0`）。
- 字段号是 schema 版本相关的；YouTube 一旦复用或重排字段号，旧缓存的结论会继续生效，造成持续误判或漏判，且缓存版本号 `1.0` 不会随 YouTube 改版而变（只有脚本作者改 `oi` 才会失效缓存）。
- 缓存无过期时间、无大小上限（数组只增不减）。

### 6.4 征兆清单（供后续排障对照）

- 首页/搜索/推荐流广告突然回来，但 player 贴片广告仍被清掉 → 可能是 browse/next/search 的字段或 `eml` 格式变了。
- 全部广告突然回来，但模块与 MITM 均正常 → 可能是 wire type 变化导致解码失败、整端点 fail-open，或端点 URL 变了。
- Shorts 广告回来 → `isAd` 字段语义或位置变了。
- 后台播放/画中画开关从设置里消失 → `get_setting` 的 `categoryId` 10135 或 `item` 151 语义变了，或 `backgroundPlayBackSettingRenderer` 结构变了。
- 上述任何一种出现时，本文件内无任何日志或指标可用于定位（`debug` 开关实际不生效，见 §8 G1）。

### 6.5 未确认

- YouTube 服务端字段自 2026/7/19 后是否实际变更过：未确认（本次只读代码，未抓包对照）。
- 当前构建在 2026-12-10 的 YouTube App 版本上是否仍全部生效：未确认（属真机验证范围）。

---

## 7. 与上游及研究文档的对照

### 7.1 `scripts/` vs `sources/`（SHA256 比对）

| 文件 | SHA256 | 字节 | 首行 |
|---|---|---|---|
| `scripts/youtube.response.js` | `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12` | 132,973 | `// Build: 2026/7/19 16:16:39` |
| `sources/youtube.response.js` | `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12` | 132,973 | `// Build: 2026/7/19 16:16:39` |

- `diff` 比对：两文件字节相同。
- 与 `Audit/Sources.json` 的记录一致：上游 commit `65075cdb388fc5e3094afd7e7314c67b243f3525`，`sources/youtube.response.js` 条目 SHA256 与上表相同；该条目同时记录与 akiralereal/shadowrocket-toolkit `third_party/scripts.json` 的 pin（`f98483d5…`）一致。
- 结论：`scripts/` 文件即上游 2026/7/19 构建的原样副本，未做任何修改（本次审计也未修改）。

### 7.2 与 `sources/YouTube.Enhance.sgmodule` 的对照

- 端点 pattern 相同：10 个端点 `browse|next|player|search|reel/reel_watch_sequence|guide|account/get_setting|get_watch|log_event|config`，`requires-body=1, max-size=-1, binary-body-mode=1`，`hostname` 均为 `*.googlevideo.com, youtubei.googleapis.com`。
- 差异只有 `script-path`：上游指向 `https://raw.githubusercontent.com/Maasea/sgmodule/master/Script/Youtube/youtube.response.js`，本模块（`Van-ADBlock.sgmodule` 第 3909 行）指向自有仓库 `https://raw.githubusercontent.com/VanXQ/sr-moudules/main/scripts/youtube.response.js`。符合任务书 §10.1 自有仓库托管的要求。
- `argument` 相同：`captionLang` / `blockUpload` / `blockImmersive` / `blockShorts` / `debug` 五项占位符；模块 `#!arguments` 默认值与 `ai()` 默认值一致（见 §2.9）。

### 7.3 与 `research/video.md` §2 的对照差异

| 编号 | research/video.md 的说法 | 本构建产物的实际情况 | 定性 |
|---|---|---|---|
| D1 | §2.3：`PlayerMessage.addPlayAbility()` 把 `playabilityStatus.miniPlayer.miniPlayerRender.active` 置 true，写入 `playabilityStatus.backgroundPlayer = {backgroundPlayerRender: {active: true}}` | `Si`（6937 行）写的是 `playabilityStatus.pictureInPictureRender`（字段号 21）与 `playabilityStatus.backgroundPlayerRender`（字段号 11）；全文无 `miniPlayer` 字符串 | 出入。§2.3 描述的字段名与本构建不符。§2.3 末尾称“当前构建用的是新字段名 miniPlayer / backgroundPlayer”，但实测构建用的是 `pictureInPictureRender` / `backgroundPlayerRender`。可能 §2.3 依据的是 TypeScript 源码另一版本或另一分叉，未核实 |
| D2 | §2.1/§2.2：Shorts“删没有 `reelWatchEndpoint.overlay` 的条目” | `Di`（7089 行）删的是 `adClientParams.isAd` 为真值的条目，不检查 overlay | 出入。构建的判定标准是 `isAd` 布尔字段 |
| D3 | §2.2：`BrowseMessage`“遍历 `richGridContents`，删广告卡片、删 Shorts 板块” | `Tr`/`Ir` 遍历的是 `richItemContents` 节点（7071 行），不是 `richGridContents`；Shorts 板块的删除来自 `Fi` 对 `eml` 含 `shorts` 的正则判定（7047 行），而非单独的“删 Shorts 板块”步骤 | 出入。字段名与实现路径与描述不同，但效果方向相近（eml 含 shorts 的条目会被删） |
| 一致 | §2.3：`SettingMessage.pure()` 注入两条伪造设置项——画中画开关（`clientSettingEnum item 151`）与后台播放开关 | `ji`（7115 行）与之一致：item 151 的 `settingBooleanRenderer`（categoryId 10135）＋顶层 `backgroundPlayBackSettingRenderer` | 一致 |
| 一致 | §2.2：player 清 `adPlacements`、删 `playbackTracking.pageadViewthroughconversion`；guide 按黑名单删 `SPunlimited` / `FEuploads` / `FEmusic_immersive` | `Ni`（6932 行）与 `$i`（7097 行）与之一致 | 一致 |
| 一致 | §2：上游停滞、最后推送 2026-07-19；脚本为 2026/7/19 版 | 构建时间戳与 SHA 均核实一致 | 一致 |

建议：D1–D3 应在 `research/video.md` §2.3 做勘误，或注明其描述依据的是源码另一版本；本次审计以构建产物实测为准。

---

## 8. 发现的问题清单

### 严重

- **S1 — Schema 冻结且无失效告警（结构性风险，非代码漏洞）**。Protobuf 定义冻结在 2026/7/19，上游自 2026-07-19 后无更新；脚本内无版本校验、无失效检测。YouTube 改版后去广告与后台播放会静默失效（机制见 §6.2），唯一信号是用户主观发现广告回来；`debug` 开关又不生效（G1），排障时无日志可用。叠加 `adCache` 按字段号持久化（§6.3），字段号复用后误判会持续存在。建议：后续重写时加入可观测性（如端点命中计数、解码失败计数）与缓存版本随 schema 走的失效策略；本次只记录，不改代码。

### 一般

- **G1 — `debug` 开关实际不生效**。`ai()` 会解析 `$argument` 里的 `debug`，但没有任何代码消费 `params.debug`；`F.isDebug` 在 Env 构造函数里取自从未传入的第三个参数，恒为 false（7229 行，`K.getInstance("YouTube")` 7452 行未传第三参）。因此模块参数“启用调试模式”打开后，`F.debug(…)` 调用仍不打印；仅有的无条件 `console.log` 是 `ri` 的缺 key 提示与外层 catch 的异常打印。影响：排障时拿不到脚本日志。
- **G2 — 未知端点时弹系统通知**。`Ki` 在 `ii` 返回 null 时调 `F.msg` 发一条“脚本需要更新”通知（约 7516–7524 行）。YouTube 新增任何一个 youtubei 端点都会触发一次通知；通知内容固定，不含 URL，无法定位是哪个端点。建议后续改为仅 debug 模式下通知或写日志。
- **G3 — 路由用子串匹配，依赖模块 pattern 精确**。`ii`（7201 行）用 `url.includes(path)` 匹配，表中顺序决定优先级。单看脚本，若 URL 查询串中出现另一端点名会误路由；当前正确性依赖 `Van-ADBlock.sgmodule` 第 3909 行 pattern 的精确限定。后续重写建议改为对路径段精确匹配。
- **G4 — `ji` 与 `Si` 是“全有或全无”**。`settingItems` 缺失时 `ji` 在注入第二条时抛错，整个 get_setting 端点不生效（第一条注入已做但随异常丢弃）；`playabilityStatus` 缺失时 `Si` 抛错，整个 player 端点不生效（`Ni` 的清广告也随之丢弃）。虽有 fail-open 兜底，但部分生效本可以做到。建议后续重写时对两个注入点分别 try/catch。
- **G5 — player 与 get_setting 总是重序列化**。`Ai` 与 `ji` 的 `bodyChanged` 恒为 true（7086、7115 行），即使无任何改动也走一次完整 Protobuf 解码再编码。未知字段虽保留，但属于不必要的编解码开销。建议后续重写时只在确实改动时回写。
- **G6 — `Fi` 的 shorts 正则删的不只是广告**。`/shorts(?!_pivot_item)/`（7053 行）会把 `eml` 含 `shorts` 的所有信息流条目判定为广告并删除，包括正常的 Shorts 板块入口。这是“去 Shorts 板块”的行为，不只是“去广告”，应在功能说明里写明，避免误以为只是广告过滤。
- **G7 — Env 的 `fetch` 方法是死代码但保留了外发能力**。Surge 分支 `Ve.fetch`（7323 行）与 QuanX 分支 `G.fetch`（7401 行）定义完整、调用为零。按任务书 §10.3，任何可改变执行行为的依赖与网络能力都应记录；此处无运行期风险，但后续重写建议直接删除这两个方法，缩小攻击面。
- **G8 — UMP/Onesie schema 已 vendored 但未接线**。`youtube.ump.encrypted.*` 两个消息类型（2085–6931 行 C 段内）无业务引用，白占约 2 个类型的定义体积。无害，建议后续重写时剔除。

### 提示

- **P1 — `Ei` 只检查第一条未知字段**（7068 行 `d.list(l)[0]`）。首条未知字段良性、后续字段含 `pagead` 时会漏判并写入白名单。
- **P2 — `Pi` 与 `ji` 的注入只作用于第一个匹配节点**（`ce` 回调返回真值即停，6946 行机制）。响应里若有多个 `captionTracks` 节点或多个 `categoryId` 10135 分类，只处理第一个。
- **P3 — 翻译语言表里 `und` 的值是作者署名**。`Oi`（6956 行）中 `und: "@VirgilClyne"`，属作者署名混入数据字段；默认 `captionLang` 为 `off`，不触发，无实际影响。
- **P4 — 广告缓存无上限、无过期**。`YouTubeAdvertiseInfo` 的黑白名单数组只增不减（`Ei` / `Fi` 内 push，无清理），版本号 `1.0` 硬编码。
- **P5 — `Q` 函数名与行为**。`Q`（289 行）是 Uint8Array → base64 编码，用于 `ri` 存储 onesie 密钥；非解码、非加密，无混淆意图。
- **P6 — 无条件 `console.log` 两处**：`ri` 的缺 key 提示（约 7175 行）与外层 catch 的异常打印（7532 行）。量极小，无性能影响。

---

## 9. 未做事项与未确认事项

- 未在真机验证：本审计为静态只读审计。脚本在 Van 的 iPhone / iPad 上是否仍全部生效、音乐视频后台播放是否仍失效，均未在本任务内验证。
- 未核实 `$task` 是否存在于 Shadowrocket 运行时（只陈述了代码的检测逻辑，见 §4 补充说明）。
- 未核实 YouTube 服务端字段自 2026/7/19 后是否实际变更（见 §6.5）。
- 未读改 `youtube.request.js`；`ri` 存入的 onesie 密钥在请求脚本侧的用途不在本报告范围内。
- 未修改 `scripts/`、`sources/`、`Van-ADBlock.sgmodule`、`build.py`、`check.py`；未运行 `build.py`；未做 git 操作；未推送；未给 Van 发消息。

## 附录：关键位置速查（格式化文件行号）

| 内容 | 行号 |
|---|---|
| 构建时间戳注释 | 原始文件第 1 行 |
| esbuild 打包头 | 1–224 |
| protobuf-ts 运行时 | 225–2084 |
| 默认读选项 `readUnknownField: true` | 599 |
| 默认写选项 `writeUnknownFields: true` | 731 |
| 未知字段处理 `d.onRead` / `d.onWrite` / `d.list` | 312–331 |
| 生成的消息定义（83 个类型） | 2085–6931 |
| `PlayabilityStatus`（字段 21 / 11） | 4676 |
| 业务逻辑起点 `Ni` | 6932 |
| `Si`（能力 flag 翻转） | 6937 |
| `ce`（遍历辅助） | 6946 |
| `Oi`（翻译语言表） | 6956 |
| `Pi`（字幕注入） | 6969 |
| `ni`（`pagead` 字节查找） | 7015 |
| `Ir` / `Tr`（信息流删广告） | 7071 / 7083 |
| `Di`（Shorts 删 `isAd`） | 7089 |
| `$i`（guide 删按钮） | 7097 |
| `ji`（get_setting 注入两条设置） | 7115 |
| `Vi`（get_watch） | 7157 |
| `ri`（config/log_event 取 onesie key） | 7166 |
| 路由表 `Mi` | 7188 |
| 分发 `ii` | 7200 |
| Env 适配器（Surge / QuanX / Loon） | 7218–7448 |
| `$persistentStore` 读写定义 | 7312 / 7315 |
| `fetch` 方法定义（无调用） | 7323 / 7401 |
| 主入口 `Ki` | 7506 |
| 外层 try/catch | 7530–7533 |
