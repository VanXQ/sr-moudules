# Phase 4 滴滴独立重写（iab0x00 范本）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第四阶段第 3 项（只出方案与输入文件，不改生成物）
- 范本：`sources/DiDiClean.sgmodule`（30 行；`#!author=iab0x00，转自@怎么肥事、@可莉`；`#!desc=移除滴滴开屏广告，精简首页、底栏和我的页面`）
- 红线：该文件作者明文禁止转载、无许可证，标记「仅参考、不得原样并入」。**本文不复制其代码与规则文本**：URL Rewrite 模式按模块既有写法（`^https?:\/\/` 前缀）重写，JSON 改写以 JS 全新编写；行为依据是 App 可观测响应结构（另有 fmz200 同源 JS 公开实现佐证行为，见 §3）。
- kelee.one 说明：模块内 1 条 Map Local 引用 kelee.one 外部动态 JS（`am.didistatic.com/.../XiaojukejiCharge_remove_ads.js`），另有人处理删除；**本重写方案不含该条**，也不依赖它。

## 1. DiDiClean 对已生成模块的实际贡献清单

逐段核查（模块：`Van-ADBlock.sgmodule`，3,873 行；构建管线 `build.py` 证实：Body Rewrite 由 FleaMarket＋DiDiClean＋CtripAdBlock＋Xiangwan-Xiaohongshu 合并，Map Local 仅取 adultramax 中 Van 的 App 部分）：

### 1.1 [Rule] — 4 条中仅 1 条并入

| 范本行 | 模块现状 | 结论 |
|---|---|---|
| `DOMAIN,hd.xiaojukeji.com,REJECT` | Rule 段无此行 | 未并入（但该主机在 URL 层已覆盖：URL Rewrite `^https?:\/\/hd\.xiaojukeji\.com\/d - reject-dict`＋ Map Local 同端点空 JSON，均源自 fmz200/adultramax） |
| `DOMAIN,gwp.xiaojukeji.com,REJECT` | Rule 段有此行 | **已并入（唯一 1 条）** |
| `AND,((IP-ASN,45090,no-resolve),(DST-PORT,25641),(PROTOCOL,TCP)),REJECT` | 无 | 未并入 |
| `AND,((IP-ASN,63646,no-resolve),(DST-PORT,25641),(PROTOCOL,TCP)),REJECT` | 无 | 未并入 |

两条 AND 未并入的原因（不建议补回）：`DST-PORT` 是非标准写法（research/compat.md §5.6 转换检查清单：`DEST-PORT` 才是 Shadowrocket 的端口谓词，`DST-PORT` 误写是 18 个典型转换坑之一）；模块现有 12 条 AND 规则中无 IP-ASN＋端口的组合形式；ASN 45090/63646 对应腾讯云段，端口 25641 的归属未验证。见 §4.4。

### 1.2 [Body Rewrite] — 5 条 jq 全部并入，但可能不生效

5 条 `http-response-jq` 全部逐字存在于模块 Body Rewrite 段（61 条中的 5 条）：

| # | 端点 | 行为 |
|---|---|---|
| 1 | `common.diditaxi.com.cn/common/v\d/usercenter/me` | 删除「天天领福利/金融服务/更多服务/企业服务/安全中心」5 张卡；钱包卡只留「优惠券」，card_type 4 的 bottom_items 只留「省钱套餐/出行里程」 |
| 2 | `conf.diditaxi.com.cn/homepage/v\d/core` | 顶部导航只留 `dache_anycar/driverservice/bike/carmate`；底部导航只留 `v6x_home/home_page/user_center` |
| 3 | `api.udache.com/gulfstream/pre-sale/v1/other/pGetSceneList` | scene_list 去掉「优惠商城」；show_data 各块的 scene_ids 去掉 `scene_coupon_mall` |
| 4 | `conf.diditaxi.com.cn/ota/na/yuantu/infoList` | 首个 top_banner 若为 `yuentu_top_banner` 则移除 |
| 5 | `api.udache.com/gulfstream/passenger-center/v2/other/pInTripLayout` | order_components 去掉 `passenger_common_casper` |

**关键问题**：research/compat.md 明确 Body Rewrite / JQ 在 Shadowrocket 下**无官方确认**，仓库一律用 JS 做 JSON 改写。这 5 条 jq 存在于模块中，但可能实际不生效——这正是本次重写为 JS 的理由（§5）。

### 1.3 [URL Rewrite] — 9 条中 0 条逐字并入，3 条有等效实现，6 条缺失

逐字比对为 0 条（转义风格不同：范本用 `^https:\/\/`，模块用 `^https?:\/\/`）。按端点归一化：

| 范本端点 | 模块等效实现 | 结论 |
|---|---|---|
| `res.xiaojukeji.com/resapi/activity/getMulti?` | 无（URL Rewrite 与 Map Local 均无） | 缺失 → 提案 U-1 |
| `res.xiaojukeji.com/resapi/activity/xpget` | 无 | 缺失 → 提案 U-2 |
| `ct.xiaojukeji.com/agent/v3/feeds` | `^https?:\/\/ct\.xiaojukeji\.com\/agent\/v3\/feeds - reject` | 已有等效（动作不同：模块 `- reject`，范本 `- reject-dict`；见 §4.3 备注） |
| `freight.xiaojukeji.com/gateway` | 无（Map Local 仅有 `freight.d.core.multiDisplayV`，是另一端点） | 缺失 → 提案 U-3 |
| `daijia.kuaidadi.com:443/gateway` | `^https?:\/\/daijia\.kuaidadi\.com\/gateway\?(?:[^#?&]+&)*api=prado\.cms\.delivery\.batch&apiVe - reject-dict`（＋ Map Local 同端点） | 已有等效（模块形式更精确：限定了 `prado.cms.delivery.batch` 查询参数） |
| `res.xiaojukeji.com/resapi/activity/mget` | 两条并存：`- reject-200` 与 `- reject` | 已有等效（动作不一致，P5 统一，见 splash 文档 §3） |
| `conf.diditaxi.com.cn/homepage/v\d/other/fast` | 无 | 缺失 → 提案 U-4 |
| `conf.diditaxi.com.cn/dynamic/conf` | 无 | 缺失 → 提案 U-5 |
| `conf.diditaxi.com.cn/homepage/v1/other/slow` | 无 | 缺失 → 提案 U-6 |

另：模块内滴滴 URL Rewrite 还有 4 条非 DiDiClean 来源（`res…/get(Ruled|Preload|PasMultiNotices)` ×2、`pt-starimg.didistatic.com/static/starimg/node/…`、`omgup[0-9]{1}.xiaojukeji.com/api`，均源自 fmz200/adultramax），与本范本无关。

### 1.4 [Map Local] — 范本无此段，贡献 0

DiDiClean 没有 [Map Local] 段。模块内 18 条滴滴相关 Map Local 全部来自 adultramax（其吸收了 fmz200 的 Map Local 条目：`hd.xiaojukeji.com/d`、`as.xiaojukeji.com/ep/as/conf`、`daijia.kuaidadi.com/gateway`、`pt-starimg.didistatic.com/…`、`omgup*.xiaojukeji.com/api` 等），与本范本无关。

### 1.5 [Script] — 范本无此段，贡献 0

DiDiClean 没有 [Script] 段；模块内滴滴相关 Script 为 0 条。

### 1.6 [MITM] — 14 项中域名 7/7 已在模块，IP 段 7/7 未并入

| 范本 MITM 项 | 模块 MITM |
|---|---|
| `common.diditaxi.com.cn`、`conf.diditaxi.com.cn`、`api.udache.com`、`res.xiaojukeji.com`、`ct.xiaojukeji.com`、`freight.xiaojukeji.com`、`daijia.kuaidadi.com`（7 个域名） | 全部已在模块 MITM（1,155 host 之中） |
| `162.14.157.*`、`123.207.209.*`、`112.53.55.225`、`120.241.142.*`、`120.241.143.*`、`116.85.*`、`139.199.240.84`（7 个 IP/段） | 全部未并入。**不建议补回**：MITM 按主机名（TLS SNI）匹配，IP 段无法对应 SNI；且 123.207/139.199/162.14 为腾讯云共享段 |

### 1.7 贡献汇总

| 段 | 范本条数 | 已并入模块 | 备注 |
|---|---|---|---|
| [Rule] | 4 | 1（`gwp.xiaojukeji.com`） | hd 未以 Rule 并入（URL 层已覆盖）；2 条 AND 未并入（非标准写法） |
| [Body Rewrite] | 5 | 5（逐字） | 可能不生效（JQ 无官方确认）→ 重写为 JS |
| [URL Rewrite] | 9 | 3（等效） | 6 条缺失 → §4 提案 |
| [Map Local] | 0 | 0 | 模块 18 条均来自 adultramax/fmz200 |
| [Script] | 0 | 0 | 模块滴滴 Script 为 0 条 |
| [MITM] | 14 | 7（域名） | IP 段 7 项不并入 |

## 2. 行为溯源：同一行为的第二个公开实现

fmz200/wool_scripts 的 `Scripts/didi/didiAds.js`（2024-08-20，GPL-3.0，仅参考）用 JS 实现了与 DiDiClean 5 条 jq **相同的 5 组变换**（同一端点、同一删留清单），证明这些变换描述的是 App 响应的可观测行为，而非某一家独有的表达。两处分歧（须 Van 定，见 §5.3）：

| 分歧点 | fmz200 JS | DiDiClean jq |
|---|---|---|
| 首页顶部导航保留清单 | 3 项：`dache_anycar`、`driverservice`、`bike` | 4 项：另加 `carmate`（车主服务入口） |
| 我的页钱包卡 bottom_items 保留清单 | `省钱套餐`、`天天神券` | `省钱套餐`、`出行里程` |
| 微信小程序 `/common/v5` sections 过滤（只留 `center_v2/head_v2/core_function`） | 有 | 无 |

本重写以「可观测行为」为准绳独立编写，不复制任一来源的代码文本（fmz200 为 GPL-3.0，DiDiClean 无许可证且作者禁转）。

## 3. 独立重写后的滴滴规则（提案，P5 实施）

### 3.1 新 Script：`scripts/didi/didiAds.js`（自研，MIT）

以下 JS 为**全新编写**（结构与任一来源均不同：按端点正则分派＋守卫式取值），实现 §1.2 的 5 组变换＋fmz200 独有的 `/common/v5` 小程序过滤。文件位置提案为 `scripts/didi/didiAds.js`（仓库自有脚本，MIT）；模块 Script 段登记行见 §3.2。

```js
// 滴滴去广告（Phase 4 独立重写，MIT）
// 行为依据：App 可观测响应结构（common.diditaxi.com.cn / conf.diditaxi.com.cn / api.udache.com）。
// 替代 DiDiClean 的 5 条 http-response-jq（Body Rewrite/JQ 在 Shadowrocket 下无官方确认，
// 仓库一律用 JS 做 JSON 改写，见 research/compat.md）。本文件为提案，P5 实施前须抓包验证端点。
const url = $request.url;
if (!$response.body) $done({});
let obj;
try { obj = JSON.parse($response.body); } catch (_) { $done({}); }
const d = obj.data || {};
const keep = (arr, list) => Array.isArray(arr) ? arr.filter(x => list.includes(x)) : arr;

// 我的页：去掉营销卡片，钱包卡只留券类入口
if (/\/common\/v\d+\/usercenter\/me/.test(url)) {
  const dropCards = ['天天领福利', '金融服务', '更多服务', '企业服务', '安全中心'];
  if (Array.isArray(d.cards)) {
    d.cards = d.cards.filter(c => !dropCards.includes(c.title));
    d.cards.forEach(c => {
      if (c.tag !== 'wallet') return;
      if (Array.isArray(c.items)) c.items = c.items.filter(i => i.title === '优惠券');
      if (c.card_type === 4 && Array.isArray(c.bottom_items))
        c.bottom_items = keep(c.bottom_items, ['省钱套餐', '天天神券', '出行里程']);
    });
  }
}

// 首页核心：顶部导航与底部导航只留行程相关入口
if (/\/homepage\/v\d+\/core/.test(url)) {
  const nav = d.order_cards?.nav_list_card?.data;
  if (Array.isArray(nav))
    d.order_cards.nav_list_card.data = nav.filter(i => ['dache_anycar', 'driverservice', 'bike'].includes(i.nav_id));
  const bottom = d.disorder_cards?.bottom_nav_list?.data;
  if (Array.isArray(bottom))
    d.disorder_cards.bottom_nav_list.data = bottom.filter(i => ['v6x_home', 'home_page', 'user_center'].includes(i.id));
}

// 场景列表：去掉优惠商城
if (url.includes('/gulfstream/pre-sale/v1/other/pGetSceneList')) {
  if (Array.isArray(d.scene_list)) d.scene_list = d.scene_list.filter(i => i.text !== '优惠商城');
  if (Array.isArray(d.show_data)) d.show_data.forEach(b => {
    if (Array.isArray(b.scene_ids)) b.scene_ids = b.scene_ids.filter(id => id !== 'scene_coupon_mall');
  });
}

// 元图信息流：去掉顶部横幅
if (/\/ota\/na\/yuantu\/infoList/.test(url)) {
  const top = d.disorder_cards?.top_banner_card?.data;
  if (Array.isArray(top) && top[0]?.T === 'yuentu_top_banner') top.splice(0, 1);
}

// 行程中布局：去掉常驻推广组件
if (url.includes('/gulfstream/passenger-center/v2/other/pInTripLayout')) {
  if (Array.isArray(d.order_components))
    d.order_components = d.order_components.filter(c => c.name !== 'passenger_common_casper');
}

// 微信小程序：只留核心功能区（仅 fmz200 有此变换，DiDiClean 无；宿主域名须抓包确认）
if (url.includes('/common/v5')) {
  if (Array.isArray(d.sections))
    d.sections = d.sections.filter(s => ['center_v2', 'head_v2', 'core_function'].includes(s.sectionId));
}

$done({ body: JSON.stringify(obj) });
```

### 3.2 模块 Script 段登记行（提案）

```text
滴滴去广告 = type=http-response, pattern=(?i)^https:\/\/(common\.diditaxi\.com\.cn|conf\.diditaxi\.com\.cn|api\.udache\.com)(?::443)?\/(common\/v\d+\/usercenter\/me|homepage\/v\d+\/core|ota\/na\/yuantu\/infoList|gulfstream\/(pre-sale\/v1\/other\/pGetSceneList|passenger-center\/v2\/other\/pInTripLayout))(?:\/|\?|$), requires-body=1, script-path=https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/scripts/didi/didiAds.js, timeout=10
```

说明：pattern 覆盖 §3.1 的 5 个主端点（`/common/v5` 未纳入——宿主域名未确认，待抓包后决定是否追加）；`script-path` 指向自有仓库（分支与路径按 P5 实施时实际落点调整）；`requires-body=1` 与模块既有 Script 写法一致。

## 4. 其余段的改写决定

### 4.1 [Rule]：不新增

- `gwp.xiaojukeji.com` 已有，不动。
- `hd.xiaojukeji.com`：**不补 DOMAIN 行**。URL 层（URL Rewrite `hd/d - reject-dict`＋Map Local）已覆盖观测到的广告路径；域名级 REJECT 会连带封堵该主机全部路径，过度封堵风险大于收益。
- 2 条 AND（IP-ASN＋DST-PORT）：**不补**。`DST-PORT` 为非标准写法（应为 `DEST-PORT`，见 compat.md §5.6）；ASN＋端口的组合形式不在模块 AND 词汇内；端口 25641 的归属未验证。

### 4.2 [URL Rewrite]：6 条缺失端点提案（P1，待抓包验证）

按模块既有写法（`^https?:\/\/` 前缀）重写，动作一律 `- reject-dict`（与范本一致；返回 `{}` 比 404 更不易触发 App 异常分支）：

| # | 提案规则 | 改写依据 |
|---|---|---|
| U-1 | `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/getMulti\? - reject-dict` | 范本端点，模块缺失。活动批量查询接口，返回空字典即无活动 |
| U-2 | `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/xpget - reject-dict` | 范本端点，模块缺失。同上 |
| U-3 | `^https?:\/\/freight\.xiaojukeji\.com\/gateway - reject-dict` | 范本端点，模块缺失。货运网关；注意模块 Map Local 已有 `freight.d.core.multiDisplayV`（另一端点），两者不冲突。**须验证**：货运功能是否依赖该网关的正常返回 |
| U-4 | `^https?:\/\/conf\.diditaxi\.com\.cn\/homepage\/v\d\/other\/fast - reject-dict` | 范本端点，模块缺失。首页快配（fast config）；返回 `{}` 可能影响首页配置加载，**须抓包验证** |
| U-5 | `^https?:\/\/conf\.diditaxi\.com\.cn\/dynamic\/conf - reject-dict` | 范本端点，模块缺失。动态配置接口，同上须验证 |
| U-6 | `^https?:\/\/conf\.diditaxi\.com\.cn\/homepage\/v1\/other\/slow - reject-dict` | 范本端点，模块缺失。首页慢配（slow config），同上须验证 |

6 条均为「提案＋待验证」：U-1/U-2 为纯活动接口，风险低；U-3～U-6 涉及货运网关与首页配置，**必须抓包确认返回 `{}` 后功能正常**，否则不采纳或改为仅拦截其广告字段。

### 4.3 已有等效行的动作备注（不改文件，仅记录）

- `ct.xiaojukeji.com/agent/v3/feeds`：模块为 `- reject`，范本为 `- reject-dict`。对 feeds 接口，`{}`（reject-dict）通常比 404（reject）更不易触发 App 异常分支；P5 实施时可考虑统一为 `- reject-dict`，须实测确认。
- `daijia.kuaidadi.com/gateway`：模块形式已比范本更精确（限定 `prado.cms.delivery.batch` 查询参数），保留模块形式。

### 4.4 [Map Local] / [MITM]：不改动

- Map Local：范本无此段；模块 18 条滴滴相关 Map Local 保持原样（kelee.one 那条另有人处理删除，不在本方案内）。
- MITM：7 个域名主机已在模块 MITM；7 个 IP 段不并入（§1.6）。

## 5. 实施顺序与待 Van 定的事

实施顺序（P5）：① 抓包验证 5 个主端点＋`/common/v5` 宿主域名＋U-1～U-6（尤其 U-3～U-6 的配置类端点）；② 写入 `scripts/didi/didiAds.js` 并登记 Script 行；③ 实测 JS 生效后，**再删除**模块内 5 条 jq Body Rewrite 行（先立后破，避免覆盖空窗）；④ 补入验证通过的 U-1～U-6。

需 Van 定的事：

1. **首页顶部导航是否保留 `carmate`**（车主服务入口）：fmz200 的 JS 只留 3 项，DiDiClean 的 jq 留 4 项（含 `carmate`）。本提案暂按 fmz200 的 3 项（Van 是乘客身份，车主入口无用）；若 Van 有车主侧需求，改留 4 项。
2. **钱包卡 bottom_items 保留清单**：fmz200 留「省钱套餐＋天天神券」，DiDiClean 留「省钱套餐＋出行里程」。本提案取并集 3 项（少删多留）；若 Van 明确不要其中某项，收紧为 2 项。
3. **`/common/v5` 小程序过滤是否纳入**：仅 fmz200 有，DiDiClean 无，宿主域名待抓包确认；若 Van 不用滴滴微信小程序，可直接纳入；若用，须验证。
4. **U-3～U-6（货运网关与首页快/慢配、动态配置）是否采纳**：须抓包验证返回 `{}` 后功能正常，否则放弃。
