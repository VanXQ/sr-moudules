# 第六阶段：YouTube 广告净化与稳定性缺口分析

- 核查日期：2026-12-10
- 基线：`Van-ADBlock.sgmodule` 4,052 行，SHA256 `e8e70473d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56`（已复核，与任务给定一致）
- 分支：`dev/v2-rebuild`，HEAD `1c3b5ee8`（任务给定，未做 git 操作）
- 权威依据：项目执行任务书（§2.6、§5.4、§8、§10、§12）、`research/video.md` §2/§3、phase 1 审计报告、`Audit/phase4-module-fixes.md`
- 性质：只出提案，不改任何生产文件。本文件不改动 `Van-ADBlock.sgmodule`、`scripts/`、`sources/`、`build.py`、`check.py`。
- 方法：对模块文件做精确 grep（不用宽泛匹配下结论）；读 `scripts/youtube.request.js` 全文（非压缩部分可读）；对 `scripts/youtube.response.js`（132,973 B 压缩 bundle）只做字符串与调用点抽查，未逐行反编译。

## 1. 模块内 YouTube 现状逐项清点

### 1.1 [Script] 段（第 3905–3911 行，`# ---- 油管 ----` 小节）

| 行 | 条目 | 内容核实 |
|---|---|---|
| 3909 | `youtube.response` | http-response，pattern 覆盖 `youtubei.googleapis.com/youtubei/v1/(browse\|next\|player\|search\|reel/reel_watch_sequence\|guide\|account/get_setting\|get_watch\|log_event\|config)`，`requires-body=1,max-size=-1,binary-body-mode=1`，script-path 指自有仓库 `scripts/youtube.response.js`，argument 带 `captionLang / blockUpload / blockImmersive / blockShorts / debug` 五项 |
| 3910 | `youtube.request.init` | http-request，pattern `^https?:\/\/[\w-]+\.googlevideo\.com\/initplayback.+&ack.*`，script-path 指自有仓库 `scripts/youtube.request.js`，argument 只带 `captionLang` |
| 3911 | `youtube.request.log_event` | http-request，pattern `^https:\/\/youtubei\.googleapis\.com\/youtubei\/v1\/log_event`，同一 `scripts/youtube.request.js`，无 argument |

三条与 Maasea 原版触发 pattern 一致；`youtube.response` 的 pattern 比 akiralereal 的 `YouTubeAd.sgmodule` 多 `log_event|config` 两个接口，是超集，不是缺口。

### 1.2 [MITM] 段（第 4052 行，单行 hostname 列表）

- 含 `*.googlevideo.com`、`youtubei.googleapis.com`：已确认在列。
- 缺 `s.youtube.com`、`www.youtube.com`：列表中无此两项（全文 grep `s\.youtube\.com` 只命中第 1500 行 `ads.youtube.com` 的子串，不是独立主机名）。
- 缺 `-redirector*.googlevideo.com`（akiralereal 的 MITM 排除项）：本模块未排除 redirector，见 §5.3 观察项。
- `mitm-dropped.txt` 中无任何 youtube 相关条目：上述两域不是构建期被剔除的，是从未加过。

### 1.3 [Rule] 段（第 9–2301 行）

| 行 | 规则 | 核实 |
|---|---|---|
| 1500 | `DOMAIN,ads.youtube.com,REJECT` | 有 |
| 2123 | `DOMAIN-SUFFIX,fcmatch.youtube.com,REJECT` | 有（上一行 2122 为 `DOMAIN-SUFFIX,fcmatch.google.com,REJECT`） |
| — | `googlevideo.com` / `youtubei.googleapis.com` 的 QUIC（UDP）拦截 | 无。模块内全部 `PROTOCOL,UDP/QUIC` 规则只有 3 条：第 1292 行 STUN、第 1365 行拼多多、第 1400 行小红书，均与 YouTube 无关 |

### 1.4 [URL Rewrite] 段（第 2302–3904 行，共 1,603 行）

- 与 YouTube 直接相关的行：**0 行**。全文 `-i youtube`  grep 只命中第 1500、2123、3909–3911、4052 行及第 7 行 arguments-desc，无一落在 [URL Rewrite] 段。
- 与 Google 广告沾边的通用行有两条（不覆盖 YouTube 视频广告）：
  - 第 2903 行：`^https?:\/\/pagead2\.googlesyndication\.com\/pagead\/ - reject-img`
  - 第 3512 行：`^https?://pagead2.googleadservices.com/pagead/adview - reject`
- 第 3481 行 `u\d\.iqiyipic\.com/image/[\w/]+/oad_` 含 `oad_` 子串，是爱奇艺图片路径，与 YouTube 的 `&oad` 参数无关（精确匹配核查，未误判）。

### 1.5 模块头参数（第 6 行）

`#!arguments=屏蔽上传按钮:true,屏蔽选段按钮:true,屏蔽Shorts按钮:false,字幕翻译语言:off,启用调试模式:false,...`——字幕翻译语言默认 `off`，与脚本内置默认一致（见 §4.2）。

## 2. 对照 akiralereal 的 no-worker 兜底层（逐项精确匹配）

对照源：`sources/YouTubeAd.sgmodule` 第 17–21 行（akiralereal `dist/youtube.module` 的本地留存本；`research/video.md` §3.1 的文字描述与该文件逐行核对一致）。核查方法是对模块全文 grep 精确子串（`&oad`、`ctier`、`stats/ads`、`ptracking`、`qoe`、`s\.youtube\.com`、`dclk_video_ads`、`-redirector`），而非宽泛 grep。

| # | akiralereal 兜底项 | 模块现状 | 结论 |
|---|---|---|---|
| 1 | `&oad` 请求 reject-200（`videoplayback?` 与 `dclk_video_ads` 开头路径除外） | 无。全文无 `&oad` | 缺口 G1-1 |
| 2 | `ctier=L` 参数 302 剥离 | 无。全文无 `ctier` | 缺口 G1-2 |
| 3 | `s.youtube.com/api/stats/ads` reject-200（另含 `www.youtube.com` 变体） | 无 | 缺口 G1-3 |
| 4 | `(www\|s).youtube.com/(pagead\|ptracking)` reject-200 | 无。模块内 `/pagead` 只有通用 pagead2 两条（§1.4），不含 youtube.com 域 | 缺口 G1-4 |
| 5 | `s.youtube.com/api/stats/qoe?adcontext` reject-200 | 无。全文无 `qoe` | 缺口 G1-5 |

五项全部缺失。也就是说：当前模块的 YouTube 视频广告净化**只靠** `youtube.response.js` 的 Protobuf 控制面清洗（`adPlacements` 清零等）与 `initplayback` 空响应回退；akiralereal 那层不依赖脚本的 URL 兜底一概没有。`initplayback` 回退到 `v1/player` 后若仍有广告请求漏网，模块内没有任何第二道拦截。

## 3. QUIC 处理

- 配置侧已有：`~/workspace/user/files/-Mac.conf` 第 84–86 行：
  - 第 85 行：`AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP`
  - 第 86 行：`AND,((DOMAIN-SUFFIX,youtubei.googleapis.com),(PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP`
  - 第 84 行为注释：`YouTube QUIC 退回 TCP（保障视频稳定性及 YouTube 去广告模块生效）`
- phase 1 审计报告 §3 已定：这两条**保留在配置里**（Van 拍板：油管 QUIC 退 TCP 保留，那是给模块打配合的；不视为纯广告规则迁出）。任务书 §2.3/§12 同一口径：QUIC 拦截属场景网络行为，归配置管。
- 建议（明确）：**模块侧不补 QUIC 规则**。模块里补了会与配置重复，且违反“通用模块不碰场景网络行为”的分工。真正的风险在配置侧：当前 `-Mac.conf` 是在家/出门混用的底本（312 行），三场景分化时须把这两条原样带进三份配置，否则一切换场景即丢 MITM 覆盖；该提醒应进场景配置分化清单，不属本提案的模块改动。

## 4. 稳定性复核

### 4.1 no-worker 路线：已复核通过，无新提案

`scripts/youtube.request.js`（43,443 B，与 `sources/` 字节一致）现状：

- `xt(n)`（initplayback 分支）恒返回 `{action:"empty", ...}`，即空 200 响应，App 回退 `v1/player`；`He(n)` 按 URL 分流：含 `log_event` → `kt(n)`，含 `initplayback` → `xt(n)`，其他 → `{action:"exit"}`。
- Worker 相关字符串全文件 0 次：`maasea`、`workers.dev`、`init-stream`、`workerUrl` 的 grep 计数均为 0；`Qe` 常量与 `Ot` 拼接函数已删，只剩注释里的一句说明文字。
- phase 4 的 Node mock harness（5 场景：缓存命中/未命中、音乐 UA 等）已证分支行为；改动细节见 `Audit/phase4-module-fixes.md` §3。
- 未验证项：真机上经 `v1/player` 回退后播放与去广告是否与改前一致。Van 已于 2026-12-10 12:03 装好 dev 版并启用，正在体验，反馈稍后到；见 §7 验证清单。

### 4.2 翻译功能默认 off：已核实到字符串与调用点层面，有一处“未确认”

- 模块头默认 `字幕翻译语言:off`（§1.5）；`scripts/youtube.response.js` 内置默认也是 `captionLang:"off"`（另两项默认 `blockUpload:!0,blockImmersive:!0,blockShorts:!1`，与模块头一致）。
- `scripts/youtube.request.js` 内无任何 `translate` / `fetch` 逻辑（grep 0 命中），唯一的 URL 字面量是 protobuf-ts 手册链接；request 脚本在默认配置下不产生任何额外网络请求。
- `scripts/youtube.response.js` 内无翻译端点字面 URL（全文件唯一的 `https://` 字面量是 protobuf-ts 手册链接）；翻译相关标识符只有 Protobuf 字段名（`TranslationLanguage`、`translationLanguages`、`isTranslatable` 各出现数次）；字幕处理入口 `Br(l,e)` 只调本地函数 `Ni(l),Si(l),Pi(l,e)` 做 Protobuf 字段改写，`translationLanguages` 由本地语言名表生成，无远程调用点；3 处 `fetch` 字面量全部是平台适配器类里的方法定义（`async fetch(e)`），不是调用点。
- 未确认：`youtube.response.js` 是 132,973 B 压缩 bundle，未逐行反编译（phase 1 §6 遗留第 2 项，本阶段未补做）。“captionLang=off 时零额外请求”只核实到上述字符串与调用点层面；完整行为审计仍待后续 response.js 专项审计。本提案不因此加新规则。

### 4.3 log_event 的 content-encoding 处理：与 Maasea 原版一致，无新提案

`kt(n)`（log_event 分支）：始终删除请求头里的 `content-encoding`；仅在无缓存 clientKey 时才删除 `x-youtube-hot-hash-data`。作用是让服务器不对响应做压缩，使响应脚本能读明文 Protobuf；该逻辑 phase 4 未改，与 Maasea 原版一致。

观察项（未确认，不提案）：若 YouTube 改为强制压缩或改用其他编码，响应脚本收到 gzip 体会解析失败；response.js 解析失败时是否 fail-open（原样返回）未审计——与 §4.2 同属 response.js 行为审计遗留。

### 4.4 响应脚本本体：SHA 已验证，schema 冻结风险复述

`scripts/youtube.response.js` 与 `sources/youtube.response.js` 字节一致，SHA256 均为 `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`，与 `research/video.md` §3.1 记载的 akiralereal pin 值（Maasea 提交 `65075cd`，2026/7/19 构建）一致。Protobuf schema 冻结在 2026/7/19，YouTube 改版可能静默失效；上游 Maasea 自 2026-07-19 后无更新。建议只作维护触发器（真机出现“广告突然回来”时优先复核 schema），本阶段不提案。

## 5. 缺口提案

### G1（正式提案）：补 akiralereal URL Rewrite 兜底 5 条

落点：`[URL Rewrite]` 段，紧邻第 2903 行 `pagead2.googlesyndication.com/pagead/` 规则之后（与现有 Google 广告 rewrite 归组；若协调员改放第 3512 行 `pagead2.googleadservices.com` 之后亦可，两处均为同类规则聚集处）。拟新增文本照 `sources/YouTubeAd.sgmodule` 第 17–21 行原文，一字不改：

```
(^https?:\/\/[\w-]+\.googlevideo\.com\/(?!dclk_video_ads).+?)&ctier=L(&.+?),ctier,(.+) $1$2$3 302
^https?:\/\/[\w-]+\.googlevideo\.com\/(?!(dclk_video_ads|videoplayback\?)).+&oad _ reject-200
^https?:\/\/(www|s)\.youtube\.com\/api\/stats\/ads _ reject-200
^https?:\/\/(www|s)\.youtube\.com\/(pagead|ptracking) _ reject-200
^https?:\/\/s\.youtube\.com\/api\/stats\/qoe\?adcontext _ reject-200
```

逐条预期效果与风险：

| 条 | 预期效果 | 风险 |
|---|---|---|
| `&oad` reject-200 | 拦掉 videoplayback 之外带 `&oad`（广告）参数的 googlevideo 请求；`videoplayback?` 与 `dclk_video_ads` 开头路径被负前瞻排除，不拦正常播放 | 若 YouTube 把 `&oad` 用到正常播放 URL 上，或改广告参数名，此条会误伤或失效；须真机对照验证（见 §7） |
| `ctier=L` 302 剥离 | 把 googlevideo 请求 URL 里的 `&ctier=L` 参数去掉后 302 重定向，剥离广告分层标记 | 每次命中多一次往返；正则中 `,ctier,` 一段外观异常——**须先在 Shadowrocket 下实测是否命中**，不命中则此条作废，不硬上 |
| `api/stats/ads` reject-200 | 拦广告统计上报 | 只拦统计，不影响播放；低风险 |
| `(pagead\|ptracking)` reject-200 | 拦 www/s.youtube.com 下的广告与追踪路径 | 只拦广告/追踪路径；低风险 |
| `qoe?adcontext` reject-200 | 只拦带 `adcontext` 参数的 QoE 上报（广告上下文的质量上报） | 正常 QoE 上报不带该参数，设计上不影响播放质量统计；须真机确认播放质量反馈无异常 |

### G2（正式提案，前置依赖 G1）：[MITM] 补 `s.youtube.com, www.youtube.com`

落点：第 4052 行 hostname 列表，追加到 YouTube 相关主机名处（`*.googlevideo.com, youtubei.googleapis.com` 附近）。拟新增文本：

```
s.youtube.com, www.youtube.com
```

- 必要性：G1 里第 3、4、5 条命中 `s.youtube.com` / `www.youtube.com` 的 HTTPS 请求；Shadowrocket 的 URL Rewrite 对 HTTPS 流量生效的前提是该主机名在 MITM 范围内。没有 G2，G1 的后三条等于没写。
- 风险：MITM 范围扩大两个域；`www.youtube.com` 是网页端主域，App 内嵌 WebView 也可能走它，解密面扩大。但只用于广告统计路径的 rewrite，不新增脚本；另注意 MITM 扩大后证书信任链不变（同一 CA）。
- 许可证/来源：规则文本源自 akiralereal（GPL-3.0）`dist/youtube.module` 的本地留存本 `sources/YouTubeAd.sgmodule`；按 `research/video.md` §8 第 7 项，GPL-3.0 资源只参考做法、不直接并入代码——此处 5 条 URL Rewrite 是短规则事实文本，非脚本代码，仍建议在 `Audit/Sources.json` 里注明来源与许可证。

### G3（决定：模块侧不补 QUIC，配置侧提醒）

见 §3。模块不加；请协调员把“QUIC 两条随三场景配置分化原样带走”记入场景配置分化清单。

### 观察项（不提案，只记录）

- **O1**：akiralereal 的 MITM 带 `-redirector*.googlevideo.com`（把 redirector 排除出 MITM）；本模块 `*.googlevideo.com` 把 redirector 也包进来。redirector 用于就近视频服务器重定向，是否应排除未确认；模块内没有任何脚本 pattern 匹配 redirector，排除它理论上无影响。列为可选观察，不作正式提案。
- **O2**：iPhone 模块列表同时存在 `iFansClub - Youtube` 与两条重复的 `Youtube (Music) Enhance`（据 MEMORY 2026-12-10 12:03 更新，来源为 Van 的 iPhone 截图；我未亲见截图，列为待核实）。**Van 已定先留着**（同日更新补记），故不建议删除。若与 Van-ADBlock 同时启用，同一 player 响应会被两个 response 脚本各改一次，多耗 CPU 且有交互风险；仅列为真机验证时的怀疑对象——若出现播放异常或耗电/发热明显上升，先查是否多模块重复执行，但不经 Van 同意不动它们。

## 6. 缺口清单摘要

| 编号 | 一句话 |
|---|---|
| G1 | [URL Rewrite] 缺 akiralereal 兜底 5 条（`&oad`、`ctier=L`、`stats/ads`、`pagead/ptracking`、`qoe?adcontext`），拟按 `sources/YouTubeAd.sgmodule` 第 17–21 行原文补在第 2903 行附近 |
| G2 | [MITM] 缺 `s.youtube.com, www.youtube.com`，否则 G1 后三条对 HTTPS 不生效，拟追加到第 4052 行 hostname 列表 |
| G3 | 模块侧不补 QUIC 规则（配置 `-Mac.conf` 第 85–86 行已有，phase 1 已定保留在配置）；三场景分化时须原样带走 |
| G4 | no-worker 路线复核通过（Worker 字符串 0 次，空 200 回退），无新提案，真机回退效果待 Van 反馈 |
| G5 | 翻译默认 off 复核通过（模块头与脚本默认均为 off，request 脚本无翻译逻辑），但 response.js 未逐行反编译，完整行为审计仍为未确认 |
| G6 | log_event 的 content-encoding 删除逻辑与 Maasea 原版一致，无新提案；强制压缩下的 fail-open 行为未确认 |
| G7 | 响应脚本 SHA 与 Maasea 65075cd 构建一致，schema 冻结在 2026/7/19，改版静默失效风险列为维护触发器，不提案 |
| O1/O2 | 观察项：redirector 是否排除出 MITM 未确认；iPhone 模块列表有重复旧 YouTube 模块，Van 已定先留着，仅作真机异常时的怀疑对象，不擅自删除 |

## 7. 真机验证清单（Van 正在试用 dev 分支模块）

验证方法总则：同一视频/同一页面做开关对照——模块启用时看现象，停用 Van-ADBlock 再看同一内容广告是否回来；用 Shadowrocket 的请求日志/规则命中确认是哪条规则生效，不要只凭“没看到广告”下结论。

### 7.1 算生效的现象

- 播任意长视频（非 Shorts）：播前无贴片广告，进度条中段无插播，播完无片尾广告卡；进度条黄色广告标记消失或点之无广告。
- 首页信息流无广告卡片；搜索结果顶部无推广；Shorts 流里无广告条目（`blockShorts=false` 时 Shorts 入口保留，只去广告）。
- 视频正常起播、无黑屏、无长时间转圈；画质可切换；切后台再回前台续播正常。
- 非音乐视频锁屏后台播放正常（音乐视频锁屏即停是已知不可解，不计入验收，见任务书 §2.6 与 `research/video.md` §2.3）。
- 请求日志里可见：`&oad` 请求被 reject；`s.youtube.com/api/stats/ads`、`/pagead`、`/ptracking`、`qoe?adcontext` 被 reject；`ctier=L` 请求出现 302（若该条实测命中）。

### 7.2 算误伤的现象（出现任一即停用排查，先关 Van-ADBlock 再定位）

- 视频点开黑屏、一直转圈、报错“播放出错”或自动跳下一个视频：可能 `initplayback` 空回退失败，或 `&oad` 规则误拦正常 videoplayback。
- 视频播到一半卡住、画质锁死最低档、频繁缓冲：可能 QUIC 规则或 `ctier` 302 导致。
- 首页/搜索空白、推荐流不加载、Shorts 打不开、评论区空白：可能 response 脚本改坏 Protobuf（schema 失效征兆）。
- 账号退出、登录态丢失、Premium 相关提示异常：不应发生；若发生立即停用模块并反馈（与 YouTube 脚本无关的可能性更大，先排除模块再查其他原因）。
- 耗电/发热明显高于不用模块时：可能脚本重复执行（iPhone 上旧 iFansClub/Youtube (Music) Enhance 模块与 Van-ADBlock 并存，Van 已定先留着；若异常出现可将其列为怀疑对象，但不经他同意不动它们）或响应脚本死循环。
- 开关对照：停用 Van-ADBlock 后上述异常消失，即可定位到模块；再逐条停用 G1 的 5 条 rewrite 可定位到具体规则。

### 7.3 逐缺口验证方法

| 缺口 | 验证方法 |
|---|---|
| G1 `&oad` | 播带前贴片广告的视频（停用模块时确认有广告），启用后广告消失；日志确认 `&oad` 请求 reject；再确认正常视频起播不受影响 |
| G1 `ctier=L` | 先在 Shadowrocket 日志里看该规则是否命中过；零命中即作废，不硬留 |
| G1 后三条 | 日志确认 `s.youtube.com/api/stats/ads`、`/pagead`、`/ptracking`、`qoe?adcontext` 有 reject 记录；播放与画质无异常 |
| G2 | G1 后三条能命中即证明 MITM 已覆盖；若日志里这三条始终零命中且广告统计仍在走，先查 MITM 是否含 `s.youtube.com` |
| G4 | 播视频正常即回退路线工作；若大量视频起播失败，优先怀疑回退路线而非 rewrite |
| G5 | 默认 off 下不应有发往翻译服务的请求；本项无简易真机验证法，随 response.js 专项审计走 |

## 附：精确 grep 证据（本文件结论的核查命令，均在工作区执行）

- `grep -n -i youtube Van-ADBlock.sgmodule`：命中第 7、1500、2123、3909、3910、3911、4052 行
- `grep -n "UDP\|QUIC\|PROTOCOL" Van-ADBlock.sgmodule`：仅 1292（STUN）、1365（拼多多）、1400（小红书）
- `grep -n "&oad\|ctier\|stats/ads\|ptracking\|qoe\|s\.youtube\.com\|dclk_video_ads\|-redirector" Van-ADBlock.sgmodule`：仅第 1500 行 `ads.youtube.com`（`s.youtube.com` 子串误命中，已排除）
- `grep -n -i "googlevideo\|youtubei\|QUIC\|UDP" ~/workspace/user/files/-Mac.conf`：第 85、86 行 QUIC 规则
- `grep -c "maasea\|workers\.dev\|init-stream\|workerUrl" scripts/youtube.request.js`：0
- `sha256sum scripts/youtube.response.js sources/youtube.response.js`：均为 `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`
- `grep -o "https://[A-Za-z0-9./_-]*" scripts/youtube.response.js | sort -u`：仅 protobuf-ts 手册链接
- `grep -o "https://[A-Za-z0-9./_-]*" scripts/youtube.request.js | sort -u`：仅 protobuf-ts 手册链接
