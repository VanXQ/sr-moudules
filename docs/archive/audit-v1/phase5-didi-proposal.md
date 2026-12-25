# Phase 5 滴滴独立重写提案

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第五阶段（滴滴收尾成提案，不并入模块）
- 状态：**PROPOSAL — 未并入模块，待 Van 拍板**
- 前置文档：`Audit/phase4-didi-rewrite.md`（Phase 4 提案全文，含 JS 草案、Script 登记行、U-1～U-6）
- 候选文件：`Audit/phase5-proposals/didiAds.js`、`Audit/phase5-proposals/didiAds.test.js`
- 红线遵守：未修改 `Van-ADBlock.sgmodule`、`build.py`、`check.py`、`scripts/`、`sources/` 或任何生产文件；本提案只新增 `Audit/` 下的 3 个文件。

## 1. 逐字段核对：提案 JS vs 模块内 5 条 jq

核对基线：模块 `Van-ADBlock.sgmodule`（当前 4,052 行）`[Body Rewrite]` 段行 3861–3865 的 5 条 `http-response-jq`（`# ---- 滴滴 ----` 下），与 `sources/DiDiClean.sgmodule` 的 5 条 jq 逐字一致；另与 Phase 4 文档 §1.2 的行为表逐一比对。结论：**5 个端点的删/留清单除两处有意的待定分歧外全部对应**，另发现 Phase 4 JS 草案有 1 处功能 bug（已修正）与 1 处结束不可靠（已加固）。

### 1.1 端点 1 — 我的页 `common.diditaxi.com.cn/common/v*/usercenter/me`

| 字段 | jq（模块现状） | 提案 JS | 结论 |
|---|---|---|---|
| cards 删除清单 | 删「天天领福利 / 金融服务 / 更多服务 / 企业服务 / 安全中心」5 张卡 | 同 5 项 | ✅ 一致 |
| 钱包卡 items（tag=wallet） | 只留「优惠券」 | 只留「优惠券」 | ✅ 一致 |
| 钱包卡 bottom_items（card_type=4） | 留「省钱套餐 / 出行里程」2 项 | 留「省钱套餐 / 天天神券 / 出行里程」3 项 | ⚠️ 有意分歧，见待定② |
| 作用域 | 仅 tag=wallet 的卡；bottom_items 仅 card_type=4 时处理 | 同 | ✅ 一致 |

### 1.2 端点 2 — 首页核心 `conf.diditaxi.com.cn/homepage/v*/core`

| 字段 | jq（模块现状） | 提案 JS | 结论 |
|---|---|---|---|
| 顶部导航 nav_list_card.data | 留 `dache_anycar / driverservice / bike / carmate` 4 项 | 留 `dache_anycar / driverservice / bike` 3 项 | ⚠️ 有意分歧，见待定① |
| 底部导航 bottom_nav_list.data | 留 `v6x_home / home_page / user_center` 3 项 | 同 3 项 | ✅ 一致 |

### 1.3 端点 3 — 场景列表 `api.udache.com/gulfstream/pre-sale/v1/other/pGetSceneList`

| 字段 | jq（模块现状） | 提案 JS | 结论 |
|---|---|---|---|
| scene_list | 去掉「优惠商城」 | 同 | ✅ 一致 |
| show_data[].scene_ids | 去掉 `scene_coupon_mall`（有 scene_ids 时才处理） | 同（Array.isArray 守卫） | ✅ 一致 |

### 1.4 端点 4 — 元图信息流 `conf.diditaxi.com.cn/ota/na/yuantu/infoList`

| 字段 | jq（模块现状） | 提案 JS | 结论 |
|---|---|---|---|
| top_banner_card.data 首项 | 首项 `T == "yuentu_top_banner"` 时移除首项，否则不动 | 同（`top[0]?.T === 'yuentu_top_banner'` 时 splice） | ✅ 一致 |

### 1.5 端点 5 — 行程中布局 `api.udache.com/gulfstream/passenger-center/v2/other/pInTripLayout`

| 字段 | jq（模块现状） | 提案 JS | 结论 |
|---|---|---|---|
| order_components | 去掉 `passenger_common_casper` | 同 | ✅ 一致 |

### 1.6 附加：`/common/v5` 小程序过滤（仅 fmz200 有，DiDiClean 与 jq 均无）

| 字段 | jq（模块现状） | 提案 JS | 结论 |
|---|---|---|---|
| sections | 无此变换 | 只留 `center_v2 / head_v2 / core_function` | ➕ 新增变换，见待定③（Script 登记 pattern 暂不路由，本块休眠） |

### 1.7 核对发现：Phase 4 JS 草案的 2 处问题（均已在候选脚本中修正，附实测复核）

**问题 A（功能 bug，严重）：bottom_items 过滤恒为空。** Phase 4 草案 §3.1 的 `keep()` 定义为按元素整体比对字符串：

```js
const keep = (arr, list) => Array.isArray(arr) ? arr.filter(x => list.includes(x)) : arr;
c.bottom_items = keep(c.bottom_items, ['省钱套餐', '天天神券', '出行里程']);
```

但 `bottom_items` 的元素是带 `.title` 的对象，`list.includes(对象)` 恒为 `false`，结果是**清空全部 bottom_items**——与 jq（留 2 项）和草案自己的文字说明（留并集 3 项）都矛盾。复核实测（Node vm 沙箱跑草案原文）：`bottom_items` 结果为 `[]`。候选脚本已改为按 `.title` 比对：

```js
c.bottom_items = c.bottom_items.filter(
  i => i && ['省钱套餐', '天天神券', '出行里程'].includes(i.title)
);
```

测试 harness 的 1a 用例含此回归断言（错版必败）。

**问题 B（结束不可靠）：`$done({})` 后继续执行。** 草案的空体守卫与 JSON 解析失败分支调 `$done({})` 后不返回，继续执行到 `obj.data`；解析失败时 `obj` 为 `undefined`，抛 `TypeError: Cannot read properties of undefined (reading 'data')`。复核实测（草案原文＋畸形 JSON）：`$done` 已调 1 次后仍抛错。Shadowrocket 下 `$done` 后抛错的行为未验证，属于不可靠结束。候选脚本改为 IIFE 包裹＋处处 `return $done(...)`（仓库既有写法，见 `scripts/xiaohongshu.js` / `scripts/douyin-adblock.js:45`），并加 `typeof obj !== 'object' / Array.isArray(obj)` 守卫，非对象 JSON 同样 fail-open 透传。

其余加固（行为等价，仅更 defensive）：jq 的 `map()` 在字段缺失/为 null 时会报错，JS 一律以 `Array.isArray` 守卫；无任何字段变化时返回 `$done({})` 透传（不重写 body，字节级原样，与 `scripts/xiaohongshu.js:400` 的做法一致）。

### 1.8 其余段核对（与 Phase 4 文档的出入勘误）

- **kelee.one Map Local 已不在模块中**：Phase 4 称「模块内 1 条 Map Local 引用 kelee.one 外部动态 JS（`am.didistatic.com/.../XiaojukejiCharge_remove_ads.js`），另有人处理删除」。当前模块全文 grep `kelee` / `XiaojukejiCharge` 为 0 命中，该条已不存在，**本提案无需再处理**。
- **Map Local 滴滴相关条数现为 17 条，非 Phase 4 所称 18 条**：差额 1 条即上述已删除的 kelee.one 行（另：Phase 4 §1.1 称 `hd.xiaojukeji.com/d` 有「Map Local 同端点空 JSON」，当前文件 Map Local 段无此行，只有 URL Rewrite 行 3069 覆盖该端点）。
- **模块行数现为 4,052 行，非 Phase 4 所称 3,873 行**（Phase 4 写作时快照已旧；5 条 jq 在行 3861–3865，内容逐字未变）。
- **U-1～U-6 缺失状态复核无误**：`getMulti` / `xpget` 全文 0 命中；`freight.xiaojukeji.com/gateway` 的 URL Rewrite 行不存在（仅 Map Local 的 `freight.d.core.multiDisplayV` 一条）；`homepage/*/other/fast`、`homepage/v1/other/slow`、`dynamic/conf` 全文 0 命中。
- **MITM 已覆盖**：7 个滴滴域名（`common.diditaxi.com.cn`、`conf.diditaxi.com.cn`、`api.udache.com`、`res.xiaojukeji.com`、`ct.xiaojukeji.com`、`freight.xiaojukeji.com`、`daijia.kuaidadi.com`）均在模块 MITM 列表中，JS 上线无需新增 MITM。

## 2. 候选文件与测试结果

### 2.1 `Audit/phase5-proposals/didiAds.js`

自研、MIT 文件头、IIFE 包裹、fail-open、守卫式取值、可靠结束；文件头注明 PROPOSAL、未并入模块、待 Van 拍板；两处待定分歧在代码内以「待定① / 待定②」注释标出，`/common/v5` 块以「待定③」注释标出并说明休眠原因。相对 Phase 4 草案的改动只有 §1.7 的两处修正，其余行为与草案一致。

### 2.2 `Audit/phase5-proposals/didiAds.test.js`

Node 测试 harness（无依赖，`node didiAds.test.js`），以 mock 的 `$request` / `$response` / `$done` 在 `vm` 沙箱中执行候选脚本；每次运行都断言 `$done` 恰好调用一次。

**测试结果：通过 78 / 78，失败 0（exit 0）。**

| 组 | 内容 | 断言数 |
|---|---|---|
| §1 我的页 | 广告响应（5 卡删、钱包 items、bottom_items 并集 3 项、card_type 非 4 不动）、无广告响应原样、缺失字段 3 种 | 14 |
| §2 首页核心 | 广告响应（顶部 3 项、底部 3 项）、无广告响应原样、缺失字段 2 种 | 9 |
| §3 场景列表 | 广告响应（scene_list、scene_ids、无 scene_ids 块不报错）、无广告响应原样、缺失字段 2 种 | 11 |
| §4 元图信息流 | 广告响应（首横幅移除）、无广告响应原样、缺失字段 2 种 | 8 |
| §5 行程中布局 | 广告响应、无广告响应原样、缺失字段 | 6 |
| §6 小程序 v5 | 广告响应、无广告响应原样、缺失字段 | 6 |
| §7 通用 fail-open | 空响应体、畸形 JSON ×2、非对象 JSON（数字/字符串/null/数组） | 14 |
| §8 Script pattern | 覆盖 5 端点（含 :443 与查询串变体）、不路由 v5、不匹配无关端点/me2/其他主机 | 10 |

注：「无广告响应原样返回」按透传断言，即 `$done({})` 不带 body、原始响应一字不改；不是重写后语义相等。

### 2.3 Script 登记行（提案，Phase 4 §3.2 原文，实施时按实际落点调整分支）

```text
滴滴去广告 = type=http-response, pattern=(?i)^https:\/\/(common\.diditaxi\.com\.cn|conf\.diditaxi\.com\.cn|api\.udache\.com)(?::443)?\/(common\/v\d+\/usercenter\/me|homepage\/v\d+\/core|ota\/na\/yuantu\/infoList|gulfstream\/(pre-sale\/v1\/other\/pGetSceneList|passenger-center\/v2\/other\/pInTripLayout))(?:\/|\?|$), requires-body=1, script-path=https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/scripts/didi/didiAds.js, timeout=10
```

pattern 覆盖性已由 harness §8 验证：5 端点全覆盖（含 `:443` 与查询串变体），`/common/v5` 明确排除（待定③）。

## 3. 四项未定项：分析与推荐

### ① 首页顶部导航是否保留 `carmate`（车主服务入口）

| 立场 | 内容 |
|---|---|
| fmz200 JS（留 3 项） | 只留 `dache_anycar / driverservice / bike`，去掉 `carmate`。首页更干净，乘客视角无冗余入口。 |
| DiDiClean jq（留 4 项） | 另留 `carmate`。只删广告、不动功能入口，零误删风险。 |

- **风险分析**：`carmate` 是车主服务入口（加油/充电/维保/车险类），不是广告。去掉它只是隐藏首页快捷入口，不是删除功能——该入口在 App 内其他位置（我的页/搜索）一般仍可到达。Van 为乘客身份，日常开的是姐姐家的车，不跑滴滴车主端，车主服务无已知需求。反之，留着它的代价只有一个导航位，几乎为零。
- **推荐：采纳 3 项（提案默认，去掉 `carmate`）**。理由：与「精简首页」的目标一致，且 Van 无车主侧需求；若日后需要，改一行数组即可恢复，回退成本极低。Van 若一句话说留，直接加回 `'carmate'`，无需重新验证逻辑。

### ② 钱包卡 `bottom_items` 保留清单

| 立场 | 内容 |
|---|---|
| fmz200 JS | 留「省钱套餐 / 天天神券」 |
| DiDiClean jq | 留「省钱套餐 / 出行里程」 |
| 本提案 | 取并集 3 项：「省钱套餐 / 天天神券 / 出行里程」 |

- **风险分析**：这三项都是钱包卡的功能快捷入口，不是广告。删错一项的代价是 Van 常用的入口消失（用户可见）；多留一项的代价只是一个小入口，无广告、无隐私、无性能影响。两边分歧的本质是两家作者各自的取舍，没有对错；「天天神券」是领券入口，「出行里程」是里程/权益入口，两者功能不重叠，无法互相替代。
- **推荐：采纳并集 3 项（提案默认）**。理由：少删多留，对功能入口宁可多留；Van 日后明确不用其中某项时再收紧为 2 项，改一行数组即可。另注意：Phase 4 草案的 `keep()` bug 若未修正，并集/交集之争全无意义——因为错版会清空全部 `bottom_items`；候选脚本已修正，harness 1a 含回归断言。

### ③ `/common/v5` 小程序过滤是否纳入

| 立场 | 内容 |
|---|---|
| fmz200 JS（有） | `sections` 只留 `center_v2 / head_v2 / core_function`，去掉小程序内的广告/推广区。 |
| DiDiClean jq（无） | 无此变换；小程序页面保持原样。 |

- **风险分析**：① 宿主域名未确认——不知道 `/common/v5` 的请求实际走到哪个 host（可能是 `common.diditaxi.com.cn`，也可能是微信小程序域）。若 host 是微信域（如 `mp.weixin.qq.com`），MITM 范围将扩大到微信流量，须单独评估，不宜顺带决定。② 结构时效未验证——fmz200 的实现是 2024-08-20 的，小程序的 `sections` 结构可能已变，过滤条件可能误伤现有功能区。③ 需求未确认——Van 是否用滴滴微信小程序未知；不用则整项无意义。
- **推荐：代码先行、路由暂缓**。候选脚本保留该变换块（已写好、已测试），但 Script 登记 pattern **暂不扩展**到 `/common/v5`（该块目前休眠）。待抓包确认宿主域名与 `sections` 结构、且 Van 确认用滴滴小程序后，再追加路由；若 Van 不用小程序，直接放弃该项，代码留作备用或删除。

### ④ U-3～U-6（货运网关、首页快/慢配、动态配置）是否采纳

Phase 4 提案的 6 条 URL Rewrite（动作一律 `- reject-dict`）：

| # | 规则 | 性质 |
|---|---|---|
| U-1 | `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/getMulti\? - reject-dict` | 纯活动接口 |
| U-2 | `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/xpget - reject-dict` | 纯活动接口 |
| U-3 | `^https?:\/\/freight\.xiaojukeji\.com\/gateway - reject-dict` | 货运网关（共享网关） |
| U-4 | `^https?:\/\/conf\.diditaxi\.com\.cn\/homepage\/v\d\/other\/fast - reject-dict` | 首页快配 |
| U-5 | `^https?:\/\/conf\.diditaxi\.com\.cn\/dynamic\/conf - reject-dict` | 动态配置 |
| U-6 | `^https?:\/\/conf\.diditaxi\.com\.cn\/homepage\/v1\/other\/slow - reject-dict` | 首页慢配 |

**推荐：U-3～U-6 全部不采纳整接口拦截，须抓包后逐项决定（与 JS 实施解耦）。**

- **U-3 货运网关**：`freight.xiaojukeji.com/gateway` 是网关而非单一广告接口，同一网关下挂多个 `api=` 方法。整网关返回 `{}` 会杀掉全部货运网关调用，不只是广告。模块已有 Map Local 精确覆盖已知的广告方法 `freight.d.core.multiDisplayV`。推荐：不采纳整网关拦截；抓包枚举该网关的 `api=` 参数清单后，学代驾网关的做法（`daijia.kuaidadi.com/gateway?...api=prado.cms.delivery.batch` 按参数精确拦截），只拦广告类方法；若抓包证明该网关只服务展示/广告，再考虑整网关拦截。
- **U-4 / U-6 首页快/慢配**：`homepage/*/other/fast` 与 `homepage/v1/other/slow` 是首页配置接口，返回 `{}` 可能导致首页配置加载失败、首页空白或反复重试。推荐：不采纳 `reject-dict`；抓包看返回结构，改走 JS 字段级过滤（只删其中的广告/推广字段，保留配置主体），与 5 个主端点同一做法。
- **U-5 动态配置**：`dynamic/conf` 是动态配置接口，可能承载功能开关、AB 实验分组等；返回 `{}` 的影响面未知，可能误关功能或触发降级分支。推荐：不采纳；抓包后按字段级处理，或确认其只含推广配置后再议。
- **共同点**：U-3～U-6 的共同风险是「整接口返回 `{}` 的 blast radius 未知」，与 U-1/U-2 的纯活动接口有本质区别。抓包验证通过前不进模块；验证结论出来后再逐项拍板。

## 4. U-1 / U-2 是否可随 JS 一并实施

**推荐：可在 Van 批了 JS 后随 JS 一并实施，无须先抓包；但须列入上线后验证项。**

- **理由**：① 两者都是纯活动接口（`getMulti` 批量活动查询、`xpget` 活动相关查询），返回 `{}` 的语义就是「无活动」，不触碰打车核心链路（叫车、行程中、支付均不在这两个接口上）。② 有同族先例：模块内已对同族活动接口 `mget` 做整接口拦截（`- reject-200` 与 `- reject` 两条并存，行 2358–2359 / 2869–2870），Van 的滴滴长期正常使用，未见功能异常报告。③ 失败模式温和可逆：万一某活动入口因此弹错或空白，删两行即回退，不影响核心功能。
- **上线后验证（必须做）**：实施后打开 App 首页与活动/福利入口，确认无异常弹窗、无功能报错；如有异常，立即回退 U-1/U-2 两行。
- **保守选项**：Van 若要求零风险，也可先抓包确认后再补——成本只是一次抓包。默认推荐随 JS 走、抓包作为事后验证而非前置条件。
- 另：`ct.xiaojukeji.com/agent/v3/feeds` 的动作差异（模块 `- reject`，DiDiClean `- reject-dict`）已由 Phase 4 §4.3 记录；`{}` 通常比 404 更不易触发 App 异常分支，P5 实施时可考虑统一为 `- reject-dict`，须实测确认——此为独立小项，不与本次 JS 实施捆绑。

## 5. 实施步骤（批了之后，先立后破）

1. **Van 拍板**：对 §3 的 4 项逐项定（默认按推荐执行亦可）；U-1/U-2 是否随 JS 走（默认随 JS 走）。
2. **落脚本**：复制 `Audit/phase5-proposals/didiAds.js` → `scripts/didi/didiAds.js`；按拍板结果改待定①/②的两行数组（各一行）；待定③不动代码。
3. **登记 Script**：模块 `[Script]` 段追加 §2.3 的登记行（`script-path` 分支按实施时实际落点调整）。
4. **补 U-1/U-2**（如批）：`[URL Rewrite]` 段追加两行 `- reject-dict`。
5. **真机实测**：5 端点逐一验证生效（我的页卡片、首页顶部/底部导航、场景列表、元图横幅、行程中组件）＋ U-1/U-2 上线后验证（首页与活动入口无异常弹窗）。
6. **再删 5 条 jq**：确认 JS 生效后，删除 `[Body Rewrite]` 段行 3861–3865 的 5 条 jq（先立后破，避免覆盖空窗）。
7. **收尾**：跑 `check.py` 全过；U-3～U-6 与 `/common/v5` 路由按 §7 抓包结论另行决定，不与本次实施捆绑。

## 6. Van 待定的 4 项

| # | 待定项 | 本提案推荐 | 改动成本 |
|---|---|---|---|
| ① | 首页顶部导航是否保留 `carmate` | 去掉，留 3 项 | 改一行数组 |
| ② | 钱包卡 `bottom_items` 保留清单 | 并集 3 项（省钱套餐 / 天天神券 / 出行里程） | 改一行数组 |
| ③ | `/common/v5` 小程序过滤是否纳入 | 代码保留、路由暂缓，抓包确认宿主域名后再定 | 追加 pattern 分支 |
| ④ | U-3～U-6 是否采纳 | 全部不采纳整接口拦截，抓包后逐项决定（U-3 按 api 参数精确拦截；U-4/U-5/U-6 改 JS 字段级过滤） | 逐项另议 |

另：U-1/U-2 是否随 JS 一并实施（推荐随 JS 走，见 §4）。

## 7. 还缺什么：抓包验证清单

以下均须真机抓包或 Van 本人确认，**不是**本提案能闭合的：

- [ ] 5 个主端点的真实响应样本各 1 份：确认字段名/结构与两来源一致（`cards/tag/card_type/bottom_items`、`nav_id/id`、`scene_ids`、`T`、`order_components`），特别是 `card_type` 的取值与 `bottom_items` 的元素形态。
- [ ] `/common/v5` 的宿主域名：小程序请求实际走到哪个 host；`sections` 的当前结构；Van 是否用滴滴微信小程序。
- [ ] U-3：`freight.xiaojukeji.com/gateway` 的 `api=` 参数清单；整网关返回 `{}` 后货运相关功能是否正常；Van 是否用滴滴货运。
- [ ] U-4 / U-6：`homepage/*/other/fast` 与 `homepage/v1/other/slow` 的返回结构；返回 `{}` 后首页是否正常加载。
- [ ] U-5：`dynamic/conf` 的返回结构；返回 `{}` 后有无功能异常（功能开关 / AB 配置是否受影响）。
- [ ] Van 确认：是否用车主服务（待定①）、是否用「天天神券」/「出行里程」（待定②）。
- [ ] 上线后验证：U-1/U-2 实施后，首页与活动/福利入口无异常弹窗（§4）。
- [ ] 真机实测：JS 上线后 5 端点逐一验证生效，再删 5 条 jq（§5 步骤 5–6）。

## 附录：核对方法

- 模块基线：`Van-ADBlock.sgmodule`（4,052 行），`[Body Rewrite]` 行 3861–3865、`[URL Rewrite]` 行 2358–2359 / 2869–2870 / 3069 / 3139 / 3150、`[Map Local]` 滴滴相关 17 行、`[MITM]` 行 4052。
- 范本：`sources/DiDiClean.sgmodule`（30 行）；行为交叉证据：fmz200 `Scripts/didi/didiAds.js`（2024-08-20，GPL-3.0，仅作行为参考，未复制代码）。
- 兼容性依据：`research/compat.md` §5.6.3（Body Rewrite / JQ 在 Shadowrocket 下无官方确认，仓库一律用 JS 做 JSON 改写）。
- Phase 4 草案 bug 复核方法：Node `vm` 沙箱执行草案原文，`bottom_items` 得 `[]`、畸形 JSON 抛 `TypeError`；复核脚本为一次性 `/tmp` 文件，已删除，未入仓库。
