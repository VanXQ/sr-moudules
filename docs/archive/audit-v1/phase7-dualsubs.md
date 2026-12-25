# 第七阶段 · 双语字幕方向：DualSubs 调研与自研可行性报告

- 任务：第七阶段（功能增强）worker 1，双语字幕方向
- 依据：项目执行任务书 §5.5、§6.4、§8.6、§10、§11
- 日期：2026-12-10
- 覆盖矩阵条目：增强-双语字幕（现状：暂不支持；上游 DualSubs Universal，Apache-2.0；备注“可选候选；第三方修复版明确标注其 SR 产物‘未测试’，须从零验证；单维护者”）
- 结论先行：**自研可行，但只作独立可选模块；本次只出提案＋候选脚本，不并入生产模块。** 真机验证前不得宣称可用。

---

## 1. 上游调研：DualSubs

### 1.1 仓库状态（2026-12-10 实抓）

| 仓库 | 状态 |
|---|---|
| DualSubs/Universal | 公开；1,410 stars；62 forks；1,561 commits；28 releases；52 tags；创建 2022-02-28；未归档；头提交 `c30268c8c1b52ba2aa41907a7b6cb6dffbc36aca`；许可证 Apache-2.0 |
| DualSubs/YouTube | 公开；541 stars；25 forks；333 commits；7 releases；17 tags；创建 2023-02-13；未归档；头提交 `037dce00e0082012df49f89840f9d64feaae38d9`；许可证 Apache-2.0 |
| DualSubs/YouTube 最新发布 | **v1.6.0，published 2026-10-11**（created 2026-10-16）；发布资产含 `DualSubs.YouTube.sgmodule`（SHA256 `bf4f037d…`）、`request.bundle.js`、`response.bundle.js` 等 |

补充与限制：

- Universal 的最新版本号本次未能重新核实：GitHub API 的 releases/latest 查询返回 403（疑似限流），未重复请求。沿用第二阶段已核实值 v1.8.3（2026-11-03 更新）；Universal releases 页的近期修复流仍在继续（含“YouTube XML 字幕成功返回后，双语合成或翻译结果未写入最终字幕”修复），“很活跃”的判断维持。
- Universal 与 YouTube 两个仓库的许可证均为仓库级 Apache-2.0（页面 License 字段）；未逐文件核查文件级许可证头——候选脚本未复制上游代码，故不依赖文件级结论；若日后引用上游片段，须先补文件级核查。
- 维护结构：单一维护者 VirgilClyne（第二阶段 DiscoverGit 记录：100% 提交集中于一人，3 名贡献者）。活跃但存在单点维护风险，评估不变。
- 注意两个易混仓库：DualOrb/DualSubs 是同名 Chrome 浏览器扩展，与代理模块路线无关；DualSubs/YouTube 仓库 `modules/` 下的 `DualSubs.YouTube.srmodule` 标注版本 **v1.3.4**（引用 `archive/js/v1.3` 的旧 bundle），与 v1.6.0 发布资产不一致——仓库内 srmodule 是过期产物，不能直接取用。

### 1.2 实现原理（读源码文本核实，未下载运行）

DualSubs YouTube 的机制（以 v1.6.0 发布说明与 v1.3 归档 request bundle 文本为准）：

1. **拦截点**：`/youtubei/v1/player`（JSON 与 protobuf 两路）＋ `/api/timedtext`（`www.youtube.com` / `m.youtube.com`）＋ YouTube Music 的 `/youtubei/v1/browse`（歌词翻译）。
2. **请求脚本打标记**：player/browse 请求被改写时按配置给 timedtext 请求打 `subtype=` 标记（`Official` / `Translate` / `External` 三种模式）；timedtext 请求本身由请求脚本改写 `tlang` 参数。
3. **翻译走 YouTube 自身接口**：默认翻译路径**不是第三方翻译 API**，而是 YouTube timedtext 自带的 `tlang` 参数（服务端自动翻译）。v1.6.0 发布说明原文：“修复 YouTube App 的 `tlang` 翻译字幕请求可能返回 529、无法显示双语字幕的问题；保留已有 Cookie 的 Web 请求头。”——即翻译轨是脚本自行向 `youtube.com/api/timedtext?...&tlang=xx` 再发一次请求取回的；529 是 YouTube 侧限流；该请求复用原请求的 Cookie/请求头以降低限流概率。Universal 另有“翻译器 API / 外部源 API”面板（用户自配外部翻译服务），那是可选的第二翻译源，不是默认路径。
4. **响应脚本合并**：`Composite.Subtitles.response.bundle.js` 合并官方轨＋外挂轨；`Translate.response.bundle.js` 处理 `subtype=Translate` 的响应，把原文轨与翻译轨合并成一条双语轨返回。另有 `Playlists.Subtitle` 缓存（按 videoId＋lang，默认保留最近 100 条）与 `$persistentStore` 配置存储（`@DualSubs.*` 键）。
5. **配置体系重**：设置入口为 `https://dualsubs.github.io/preferences/`（在线前端），`Storage` 默认 `PersistentStore`，优先读面板/BoxJS 配置；字段由 `arguments-builder.*.config.ts` 生成，构建产物经 Rollup 打包、由 CI 发布到 Releases。另有 BoxJS 面板依赖。
6. **脚本内取数方式**：其自带 ENV 抽象在 Surge/Loon/Stash/Egern/Shadowrocket 路径上统一用 `$httpClient` 发额外请求（即上游同款写法已在 SR 路径上使用 `$httpClient`，但这不等于在 SR 真机上验证通过——见 §1.3）。

### 1.3 Shadowrocket 兼容性与“未测试”标注出处

- 上游官方产物：DualSubs/YouTube v1.6.0 发布资产含 `.sgmodule`（Surge）、`.plugin`（Loon）、`.yaml`、`.snippet`、`.stoverride`，**没有 `.srmodule` 发布资产**；仓库 `modules/` 下的 `DualSubs.YouTube.srmodule`（v1.3.4）是过期产物。Universal 仓库 `modules/` 下只有 `DualSubs.Universal.MitM.sgmodule`，无 SR 产物。
- 第三方修复版 **Eugene-Prime/YouTube-subtitle**（创建 2026-07-24；8 commits；5 stars；头提交 `c4c0316831c9fc870588c5b90d11a2d83b772fd3`；声明上游 Apache-2.0、保留署名）README 的“平台状态 / Platform status”表原文：
  - Surge `.sgmodule` — **Tested on iOS / 已在 iOS 实机测试**
  - Loon `.plugin` — **Untested / 未测试**
  - Quantumult X `.conf` — **Untested / 未测试**
  - **Shadowrocket `.srmodule` — Untested / 未测试**
  - Stash `.yaml` — **Untested / 未测试**
  - 并注明：“除 Surge 外，其余文件仅根据上游平台模板适配并复用了同一套修复 bundle；请先在测试配置中验证。”
  - 这就是覆盖矩阵中“第三方修复版明确标注其 SR 产物‘未测试’”的出处，已逐字核实。
- 该修复版记录的两个真实失效模式（与本项目直接相关）：
  1. Official 模式的内部字幕请求会再次触发字幕处理链（须防自触发循环）；
  2. **翻译耗时过长时 iOS YouTube 显示“字幕加载失败”**——修复做法是超时后安全返回原字幕。说明字幕接口有客户端超时上限，翻译合并必须带超时 fail-open。

### 1.4 授权与供应链

- DualSubs Universal / YouTube 均为 Apache-2.0：允许修改与再分发，须保留版权与许可证声明、注明改动。本次候选脚本为独立重写、未复制上游代码原文，仍在文件头记来源与上游头提交 SHA，符合任务书 §11 的溯源要求；若日后并入仓库，须在 `THIRD_PARTY_NOTICES.md` 中补登记。
- 不并入项：上游构建产物（`*.bundle.js`，Rollup 打包的压缩 bundle）不可直接采用——无法逐行审计，且其配置链依赖在线设置站 `dualsubs.github.io` 与 BoxJS，与任务书 §10.1“自有 GitHub 为唯一正式资源来源”冲突。
- 上游网页/源码内容按任务书 §10.2 视为不可信输入，只作调研材料；本次未执行任何上游代码，未下载运行。

---

## 2. 现状：模块里已有的字幕翻译参数（不是双语）

核查 `scripts/youtube.response.js`（132,973 字节，第六阶段已审计、后台播放逻辑已冻结）发现：**模块头已有字幕翻译参数，且已有单语翻译实现**，但它不是双语字幕：

- 模块头参数：`字幕翻译语言:off`（`#!arguments`），`youtube.response` 与 `youtube.request.init` 两处脚本均以 `$argument` 传入 `captionLang`。
- 实现（`Pi()` 函数，直读压缩源码核实）：当 `captionLang != "off"` 时，在 player 响应的 `captionTracks` 里找最优源轨（目标语言优先，其次英文），向该轨的 `baseUrl` 追加 `&tlang=<目标语言>` 生成一条名为 `@Enhance (<语言>)` 的新轨并设为默认轨（同时写 `translationLanguages` 列表与 `captionsInitialState=3`）。
- 实质：**单语替换**——让 App 默认拉 YouTube 服务端翻译好的单语轨，不发额外请求、不改 timedtext。双语（原文＋译文同时显示）做不到，因为 iOS YouTube App 一次只渲染一条字幕轨。
- 结论：双语字幕是该参数覆盖不到的新功能，不是它的延伸；但两者共享同一条 YouTube 翻译机制（`tlang`），且互斥（见 §3.4）。

---

## 3. 自研可行性评估

### 3.1 结论：可行，但只能作独立可选模块，且有三项须真机验证

| 评估项 | 结论 |
|---|---|
| 技术可行性 | 可行。核心动作只有两步：拦截 timedtext 响应；用 `$httpClient` 向同源再取一条 `tlang` 翻译轨并合并。无需第三方翻译 API、无需 API Key、无需 BoxJS/在线设置站。 |
| 翻译依赖 | 默认路径只依赖 YouTube 自身 `tlang` 端点（与上游默认路径一致）。不引入任何第三方翻译服务、不上传字幕内容给出站第三方。 |
| §8.6（额外网络请求） | **不进常驻核心。** 每次字幕加载都多一次 timedtext 请求，且有超时风险——任务书 §8.6 点名“在线字幕翻译”应作独立可选模块。本候选按此定位：独立可选、默认关闭。 |
| MITM 新增 | 须新增 `www.youtube.com`、`m.youtube.com`（timedtext 所在域）。现模块 MITM 已有 `youtubei.googleapis.com`、`*.googlevideo.com`，未含这两个域。新增面只覆盖字幕接口，不碰播放流与认证接口。 |
| 与 youtube.response.js 的关系 | **无同一响应上的改写冲突**：本脚本只挂 timedtext 响应，不碰 `/youtubei/v1/player`；`youtube.response.js`（player 响应、后台播放逻辑冻结）绝不动。但两者在“选哪条轨”上互斥（§3.4）。 |
| 与模块头字幕翻译参数的关系 | **二选一**：`字幕翻译语言 != off` 时 App 默认拉已带 `tlang` 的翻译轨，本脚本见 `tlang` 即透传——双语不生效，但也不破坏（fail-open）。要双语，须把该参数保持 `off` 并在 App 内选原文轨。 |
| 性能 | 只在 timedtext 响应上触发；1 MiB 体积上限、非 json3 透传、解析失败透传；翻译请求带超时（默认 4s，可调 0.5–15s）。常驻成本为零（默认 off 时脚本首行即透传）。 |

### 3.2 诚实的风险清单（未验证＝未验证）

1. **字幕格式不确定**：iOS YouTube App 的 timedtext 请求是否确为 `fmt=json3`，本次无法验证。候选脚本只处理 json3，其余格式（XML/srv3）恒透传——若 App 实际用 XML，脚本上线即静默无-op，需扩展 XML 合并分支。这是第一真机验证项。
2. **SR 响应脚本内异步取数不确定**：`$httpClient` 在 SR 响应脚本内是否可用、回调是否如期触发、`timeout` 选项是否生效、`setTimeout` 是否存在，均未在真机验证。上游同款写法在 SR 路径上用 `$httpClient`，但上游自己的 SR 产物也是“未测试”。候选脚本对此做了双重防护（`timeout` 选项＋`setTimeout` 兜底＋`finished` 守卫保证 `$done` 恰一次），但防护本身也须真机验证。
3. **tlang 限流（529）**：上游 v1.6.0 与修复版均记录 tlang 请求会 529。任务书红线要求脚本不读 Cookie/Token，本候选严格遵守（翻译请求不带任何自定义头、不读 `$request` 的头）——代价是无 Cookie 的 tlang 请求可能比上游更容易 529。发生时脚本 fail-open 回原文轨，只是不显示双语，不破坏播放。这是合规性与成功率之间的明确 trade-off，已如实记录，不绕过。
4. **对齐假设**：翻译轨与原文轨的事件结构通常一一对应；候选脚本先按下标、再按 `tStartMs` 就近（容差 1s）对齐，未匹配事件保留原文。自动生成字幕的事件切分在翻译后可能漂移，对齐失败时只影响该条显示，不影响整体。
5. **单维护者上游**：DualSubs 全系单维护者；但本候选是独立重写、不依赖上游更新，上游停更不影响本脚本工作，只影响“对照实现”的参考价值。

### 3.3 不采纳的方案

- **直接采用上游 bundle / srmodule**：拒绝。理由：① bundle 为压缩产物、不可逐行审计；② 配置链依赖在线设置站与 BoxJS，违反 §10.1；③ 仓库内 srmodule 是 v1.3.4 过期产物；④ 其 SR 产物明确未测试。
- **把双语合并做进 youtube.response.js**：拒绝。理由：该脚本已冻结（第六阶段审计结论），且 player 响应里没有字幕文本、无法在该处合并；合并只能发生在 timedtext 响应上。
- **接第三方翻译 API（DeepL/Google Translate 等）**：拒绝作为默认路径。理由：需 API Key/配额、把字幕内容发往第三方、违反“默认不发额外网络请求”的精神；YouTube 自身 `tlang` 已覆盖 EN↔ZH 这一 Van 的实际需求（雅思学习场景）。

### 3.4 与现有参数的互斥规则（须写入使用说明）

- `字幕翻译语言`（模块头）与双语字幕候选脚本二选一：前者开 → 后者恒透传；后者要生效 → 前者保持 `off`，并在 YouTube App 内选择原文语言字幕轨。
- 双语脚本与 `youtube.request.init`（googlevideo initplayback）无交集；与去广告逻辑无交集。

---

## 4. Apple 服务增强（iRingo）口径确认

核实结论不变，**不做任何合并工作**：

- Van 已在用独立 iRingo 模块（天气/定位/TV），覆盖矩阵“Apple 服务增强（天气/iRingo）”条目备注原文即此口径；第二阶段调研（`research/compat.md` §5.5.1）同样定性为“已在用、须审计后自维护的存量，不是新引进”。
- iRingo 与双语字幕无任何功能交集；本次未改动、未引用、未合并任何 iRingo 相关内容。
- 本报告仅确认该口径不变。

---

## 5. 交付物

### 5.1 文件清单（均在 `~/workspace/shadowrocket-module/Audit/` 下，未动任何生产文件）

| 文件 | 说明 | SHA256 |
|---|---|---|
| `phase7-dualsubs.md` | 本报告 | — |
| `phase7-proposals/dualsubs.js`（202 行） | 候选脚本，自写 MIT，IIFE＋`$done` 恰一次，无 eval、无外发（除同源 tlang 取数）、无 Cookie/Token 访问、无持久化 | `c8c61f016695873b18a7e2281cb962693150b74f6c4fdf915e82d616e4f62ba6` |
| `phase7-proposals/dualsubs.test.js`（213 行） | Node harness（无依赖，vm 沙箱 mock `$request`/`$response`/`$argument`/`$httpClient`/`$done`） | `9e1e9682ae8cacf909e0749d9f348fcc200db93fd1fe6c3fdb2442eae080934c` |

未动：`Van-ADBlock.sgmodule`、`build.py`、`check.py`、`scripts/`、`sources/`；未跑 `build.py`；未推仓库；未给 Van 发消息。

### 5.2 候选脚本设计摘要（详见脚本头注释）

- 触发：`http-response`，`^https://(www|m)\.youtube\.com/api/timedtext\?`，`requires-body=1`。
- 参数（`$argument`）：`targetLang`（默认 `off`，如 `zh-Hans`）、`showOriginal`（默认 `true`；`false` 则只出译文）、`timeoutMs`（默认 4000，夹取 500–15000）。
- 流程：off/已有 `tlang`/缺 `v` 或 `lang`/非 json3/同语种/空体/超 1 MiB → 透传；解析原文 json3 → `$httpClient.get` 同源取 `tlang` 轨（带 `timeout` 选项＋`setTimeout` 兜底竞态）→ 按下标优先、`tStartMs` 就近（容差 1s）对齐合并（原文＋换行＋译文）→ `$done({body})`。任一步失败 → `$done({})` 透传。
- 安全：无 `eval`/`new Function`/`$persistentStore`/`$notification`；不读 Cookie/Authorization；不访问 youtube.com 之外域名；无状态。

### 5.3 测试结果（真实跑出，Node v24.22.1）

`node dualsubs.test.js`：**通过 55，失败 0**（exit 0）。覆盖：

- 正常合并（原文＋换行＋译文、事件数不变、无文本事件原样保留、时间字段保留）；
- `showOriginal=false` 只出译文；
- 长度不一致时按 `tStartMs` 就近对齐、多余翻译事件不引入；
- 透传类（共 11 项）：已有 `tlang`、targetLang=off（且断言未发起翻译请求）、无字幕、空响应、畸形 JSON、大响应（>1MiB）、非 json3、同语种、翻译请求失败、翻译请求 529、翻译轨畸形；
- 超时兜底：翻译请求永不返回时约 50ms 后透传（实测 <2s，非等满 3s），`$done` 恰一次；
- 翻译请求检查：URL 含 `tlang=zh-Hans`、同源 youtube.com、带 `timeout` 选项、不带 headers（无 Cookie/Token）；
- 静态检查（去注释后扫描）：无 `eval(`/`new Function`/`$persistentStore`/`$notification`/`Cookie`/`Authorization`；IIFE 包裹。
- 每次运行均断言 `$done` 恰一次。

测试性质：**静态/模拟验证**，不是真机验证。harness 中 `$httpClient` 与 `setTimeout` 均为 mock/注入的 Node 实现；SR 真机行为见 §3.2 风险清单。

### 5.4 建议的模块登记草案（提案，不实施）

如 Van 批准进入真机验证，独立可选模块的登记草案（待真机验证后才可落盘）：

```ini
#!name = Van-DualSubs（可选）
[Script]
dualsubs.timedtext = type=http-response,pattern=^https://(www|m)\.youtube\.com/api/timedtext\?,requires-body=1,script-path=<自有仓库 raw 链接>/Audit/phase7-proposals/dualsubs.js,argument="{"targetLang":"zh-Hans","showOriginal":true,"timeoutMs":4000}"
[MITM]
hostname = %APPEND% www.youtube.com, m.youtube.com
```

前置条件：① Van 确认要双语字幕（与雅思学习场景相关，但属低频增强）；② 真机验证 §6 清单全部通过；③ `THIRD_PARTY_NOTICES.md` 补 DualSubs 溯源登记；④ 覆盖矩阵条目状态由“暂不支持”改为“候选脚本已出，待真机验证”。

---

## 6. 真机验收清单（云端无设备，本次未做，须 Van 或本地 agent 执行）

1. iPhone YouTube App 播放一条有英文字幕的视频，确认 timedtext 请求格式确为 `fmt=json3`（若为 XML，脚本恒透传，需回炉扩展 XML 分支）。
2. 启用候选模块（`targetLang=zh-Hans`，模块头“字幕翻译语言”保持 `off`，App 内选英文字幕），确认双语同屏出现，且原文/译文逐条对齐。
3. 取无字幕视频、翻译轨 529/超时场景，确认字幕正常回退原文、无“字幕加载失败”卡死。
4. 确认 `$httpClient` 超时竞态在 SR 内如期工作、无请求悬挂；确认关闭模块后字幕恢复正常（故障隔离）。
5. 确认 MITM 新增 `www.youtube.com`、`m.youtube.com` 后 YouTube 登录/播放/Shorts 无异常。

---

## 7. 溯源

| 来源 | 标识 | 获取日期 | 用途 |
|---|---|---|---|
| DualSubs/Universal | 头提交 `c30268c8c1b52ba2aa41907a7b6cb6dffbc36aca`；Apache-2.0；1,410 stars | 2026-12-10 | 机制与授权参考 |
| DualSubs/YouTube | 头提交 `037dce00e0082012df49f89840f9d64feaae38d9`；v1.6.0（published 2026-10-11）；Apache-2.0；541 stars | 2026-12-10 | 机制、tlang 路径、529 记录 |
| DualSubs/YouTube srmodule | `modules/DualSubs.YouTube.srmodule`，v1.3.4（过期产物） | 2026-12-10 | SR 兼容性判定 |
| Eugene-Prime/YouTube-subtitle | 头提交 `c4c0316831c9fc870588c5b90d11a2d83b772fd3`；README 平台状态表 | 2026-12-10 | “SR 未测试”标注出处、超时失效模式 |
| 现有模块 | `scripts/youtube.response.js`（132,973 字节）、模块头 `字幕翻译语言:off` | 2026-12-10 | 现状核实（Pi 单语翻译） |
| 任务书 | `~/workspace/user/files/Shadowrocket-Agent-_E5_AE_8C_E6_95_B4_E4_BB_BB_E5_8A_A1_E4_B9_A6.md` §5.5/§6.4/§8.6/§10/§11 | 2026-12-10 | 授权依据 |

未核实项：Universal 最新发布版本号（GitHub API 当次返回 403，未重复请求；沿用第二阶段 v1.8.3 / 2026-11-03）；各仓库文件级许可证头（本次未复制代码，故未展开）。

---

## 8. 卡点

1. **真机验证缺口**：云端无设备，§6 清单全部未做；候选脚本的实际可用性在真机验证前是“未知”，报告与脚本均已如实标注，未作任何可用性承诺。
2. **上游 API 限流**：Universal 最新发布版本号本次因 GitHub API 403 未能复核（已记录，不影响结论）。
3. **无 Cookie 的 tlang 请求更容易 529**：合规红线（不读 Cookie/Token）与翻译成功率之间的 trade-off，已在 §3.2 第 3 条明示；是否放宽须 Van 定，不由 worker 自行决定。
4. **待 Van 定**：是否要双语字幕、是否批准真机验证、覆盖矩阵条目状态更新。
