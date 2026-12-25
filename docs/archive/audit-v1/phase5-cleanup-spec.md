# Phase 5 构建期清理 4 组 · 精确可执行规格

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第五阶段（只出规格，不改生产文件、不跑构建）
- 核实对象：`Van-ADBlock.sgmodule`（4,052 行，分支 `dev/v2-rebuild`，HEAD `06ce1ff3`）
- 依据：`Audit/phase4-splash-proposals.md` §3（构建期顺带清理 4 组）；`[URL Rewrite]` 段起于第 2302 行，`[Map Local]` 段起于第 3938 行——以下 4 组全部位于 `[URL Rewrite]` 段内。
- 许可证口径：本次清理只是对模块内已有行的去重/归一化，不引入任何第三方规则文本，不触及 GPL 内容。

## 通用语义：reject vs reject-200（适用于全部 4 组）

- `- reject`：Shadowrocket 返回 **404 空响应**。
- `- reject-200`：Shadowrocket 返回 **200 空响应**。
- 对开屏配置类端点的影响：App 拉取开屏配置时期望 200 + JSON。404 会被网络层/业务层判为请求失败，部分 App 会走重试、延迟启动或错误兜底分支；200 空体则通常被解析层视作「无开屏内容」，流程正常继续、不触发异常分支。因此开屏端点宜用 reject-200。
- 本模块既有口径：淘宝、闲鱼开屏规则已统一使用 reject-200（phase4-splash-proposals.md §1.5 同款建议）。本次 4 组统一为 reject-200，与之对齐。
- 行为不变论证（须验证的前提）：拼多多、滴滴两组的 `- reject` 行均排在 `- reject-200` 行之后（2544 < 3603；2358/2359 < 2869/2870）。按 Shadowrocket URL Rewrite「首条匹配胜出」的常规语义，当前实际生效的已经是 reject-200 一方；京东、闲鱼两组动作本来一致。因此统一为 reject-200 后，预期行为不变。**但「首条匹配胜出」这一前提本身须真机验证**（见各组风险提示）。

---

## 1. 京东 — routerAppSplash（去重）

### 现状行（原样＋行号）

第 2443 行：

```
^https:\/\/router-app-api\.jdcloud\.com\/v\d\/board\/routerAppSplash - reject-200
```

第 2863 行：

```
^https?:\/\/router-app-api\.jdcloud\.com\/v\d\/board\/routerAppSplash - reject-200
```

### 判定：近重复（非完全重复）

- 两行动作相同（均为 `- reject-200`），端点相同。
- **文本并不完全相同**：第 2443 行 scheme 为 `https:`（仅匹配 https），第 2863 行 scheme 为 `https?:`（匹配 http/https）。phase4-splash-proposals.md §3 所称「完全重复」不准确，应修正为近重复。
- 功能上等价：该端点实际只走 https，`https?` 的扩展在实践中无额外命中；但归一化时应保留覆盖面更广的一方。
- 另注：提案文档标注的行号（2263 / 2683）已过期，当前模块实测为 2443 / 2863。

### 统一后的一行（原样）

```
^https?:\/\/router-app-api\.jdcloud\.com\/v\d\/board\/routerAppSplash - reject-200
```

即保留第 2863 行文本，删除第 2443 行。

### 理由与风险

- 理由：动作一致、端点一致，纯去重；保留 `https?` 形式可覆盖万一出现的 http 请求，不损失任何现有覆盖。
- 风险：极低。统一前后行为一致（两行动作相同）。真机验证可选：确认京东冷启动无开屏、无回归即可。

---

## 2. 拼多多 — cappuccino/splash（动作不一致 → 统一为 reject-200）

### 现状行（原样＋行号）

第 2544 行：

```
^https?:\/\/api\.(pinduoduo|yangkeduo)\.com\/api\/cappuccino\/splash - reject-200
```

第 3603 行：

```
^https?://api\.(pinduoduo|yangkeduo)\.com/api/cappuccino/splash - reject
```

### 判定：同一端点，动作不一致

- 两行指向同一端点 `api.(pinduoduo|yangkeduo).com/api/cappuccino/splash`。
- 正则等价：`\/` 与 `/` 在 Shadowrocket 正则中均为字面斜杠，写法差异不影响匹配。
- 动作不一致：第 2544 行为 `- reject-200`（200 空响应），第 3603 行为 `- reject`（404 空响应）。属不同来源合并遗留。

### 统一后的一行（原样）

```
^https?:\/\/api\.(pinduoduo|yangkeduo)\.com\/api\/cappuccino\/splash - reject-200
```

即保留第 2544 行文本，删除第 3603 行。

### 理由与风险

- 理由：开屏配置接口用 200 空响应更不易触发 App 异常分支（404 可能触发重试/延迟/错误兜底）；与淘宝/闲鱼开屏口径一致；fmz200 源库该端点为 `- reject` 形式，但本模块既有 reject-200 行在前且与全模块开屏口径一致，采纳 reject-200。
- 风险：低。按「首条匹配胜出」，第 2544 行（reject-200）在第 3603 行之前，当前实际生效的已是 reject-200，统一后行为不变。**须真机/抓包验证**：① 确认 URL Rewrite 确为首条匹配胜出（若实现为末条胜出，则当前生效的是 reject，统一会改变行为）；② 确认拼多多冷启动无开屏、无异常重试或启动延迟。

---

## 3. 滴滴 — resapi/activity/get 与 /mget（两端点各一组动作不一致）

### 现状行（原样＋行号）

`get(Ruled|Preload|PasMultiNotices)` 端点：

第 2359 行：

```
https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/get(Ruled|Preload|PasMultiNotices) - reject-200
```

第 2870 行：

```
^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/get(Ruled|Preload|PasMultiNotices) - reject
```

`mget` 端点：

第 2358 行：

```
https?://res\.xiaojukeji\.com\/resapi\/activity\/mget - reject-200
```

第 2869 行：

```
^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/mget - reject
```

### 判定：两端点各一组动作不一致（另附写法差异）

- `get` 端点：两行同一端点，动作不一致（reject-200 vs reject）；另有写法差异——第 2359 行无行首 `^` 锚点，第 2870 行有 `^` 锚点。
- `mget` 端点：同上，动作不一致；写法差异——第 2358 行无 `^` 锚点且斜杠未转义（`https?://`），第 2869 行有 `^` 锚点且斜杠转义（`https?:\/\/`）。正则语义等价，`^` 使匹配更精确。
- 提案文档 §3 称「`…/mget` 同样两条并存」属实。

### 统一后的一行（原样，每端点一行）

`get` 端点（取第 2870 行的带 `^` pattern，动作改为 reject-200）：

```
^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/get(Ruled|Preload|PasMultiNotices) - reject-200
```

`mget` 端点（取第 2869 行的带 `^` pattern，动作改为 reject-200）：

```
^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/mget - reject-200
```

### 理由与风险

- 理由：同第 2 组——开屏/活动配置接口用 200 空响应更不易触发 App 异常分支，与淘宝/闲鱼开屏口径一致；pattern 取带 `^` 锚点的精确形式，避免无锚点误匹配更长 URL。
- 风险：低。按「首条匹配胜出」，第 2358/2359 行（reject-200）在第 2869/2870 行之前，当前实际生效的已是 reject-200，统一后行为不变（前提同第 2 组，须验证）。
- 附注（不属本次清理范围，但影响验证）：`mget` 端点在 `[Map Local]` 段另有两条并存——第 3941 行（带 `\?` 查询串）与第 3942 行（带 `$` 锚点），均返回 `{}`、status-code 200、Content-Type application/json。本次清理不动 Map Local；但 URL Rewrite 与 Map Local 同命中 `mget` 时的生效顺序，须以真机实测为准。两种机制返回的都是 200 空/空 JSON，语义方向一致，冲突风险低。

---

## 4. 闲鱼 — mtop.*splash.ads（近重复 → 保留 (g-)? 超集）

### 现状行（原样＋行号）

第 2673 行：

```
^https?:\/\/acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200
```

第 3455 行：

```
^https?:\/\/(g-)?acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200
```

### 判定：近重复，动作一致

- 两行动作相同（均为 `- reject-200`），端点模式相近。
- 第 3455 行的 pattern 是第 2673 行的**超集**：多一个可选 `(g-)?` 前缀，额外覆盖 `g-acs.m.goofish.com`，同时完全覆盖 `acs.m.goofish.com`。
- 该扩展非空泛：`[MITM]` hostname 段（第 4052 行）已同时包含 `acs.m.goofish.com` 与 `g-acs.m.goofish.com`，说明 g- 前缀主机是真实存在的 MITM 目标，有实际覆盖意义。

### 统一后的一行（原样）

```
^https?:\/\/(g-)?acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200
```

即保留第 3455 行文本，删除第 2673 行。

### 理由与风险

- 理由：动作一致、覆盖面为超集关系，保留一条即无任何覆盖损失；去重后规则更简洁，与闲鱼开屏既有 reject-200 口径一致。
- 风险：极低。统一前后行为与覆盖面均不变。真机验证可选：确认闲鱼冷启动无开屏即可。
- 附注（不属本次清理范围）：第 3813 行 `^https:\/\/acs\.m\.goofish\.com\/gw\/mtop\.taobao\.idlecommerce\.splash\.ads - reject-dict` 是更窄的另一端点（闲鱼淘宝闲置开屏），本次不动；但按「首条匹配胜出」语义，宽泛的 `mtop.*splash.ads`（第 2673/3455 行）在前，该窄端点的 reject-dict 可能已被遮蔽——属既有现象，建议真机验证时顺带确认，不在本次清理内改动。

---

## 5. 汇总：统一方案一览

| 组 | 端点 | 统一后保留的一行（原样） | 删除的行 | 动作变化 |
|---|---|---|---|---|
| 京东 | `router-app-api.jdcloud.com/v\d/board/routerAppSplash` | `^https?:\/\/router-app-api\.jdcloud\.com\/v\d\/board\/routerAppSplash - reject-200` | 第 2443 行 | 无（均为 reject-200） |
| 拼多多 | `api.(pinduoduo\|yangkeduo).com/api/cappuccino/splash` | `^https?:\/\/api\.(pinduoduo\|yangkeduo)\.com\/api\/cappuccino\/splash - reject-200` | 第 3603 行 | reject → reject-200（预期无行为变化，见下） |
| 滴滴 get | `res.xiaojukeji.com/resapi/activity/get(Ruled\|Preload\|PasMultiNotices)` | `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/get(Ruled\|Preload\|PasMultiNotices) - reject-200` | 第 2359、2870 行（二合一） | reject → reject-200（预期无行为变化，见下） |
| 滴滴 mget | `res.xiaojukeji.com/resapi/activity/mget` | `^https?:\/\/res\.xiaojukeji\.com\/resapi\/activity\/mget - reject-200` | 第 2358、2869 行（二合一） | reject → reject-200（预期无行为变化，见下） |
| 闲鱼 | `acs.m.goofish.com/gw/mtop.*splash.ads` | `^https?:\/\/(g-)?acs\.m\.goofish\.com\/gw\/mtop.*splash\.ads - reject-200` | 第 2673 行 | 无（均为 reject-200） |

净效果：URL Rewrite 段减少 5 行（京东 1、拼多多 1、滴滴 2、闲鱼 1），无新增端点、无覆盖损失。

---

## 6. 落点说明

- **做在哪一步**：该清理应在构建管线中 **URL Rewrite 装配完成后的显式去重/归一化步骤**里做——即各来源（adlite、adultramax 等）合并、URL Rewrite 段装配完毕之后，最终写出模块文件之前。
- **做什么**：在该步骤内，对装配后的 URL Rewrite 行集合执行：① 按归一化端点（忽略 `^https?` / `^https` 前缀差异、`\/` 与 `/` 转义差异、行首 `^` 锚点有无）识别重复/近重复组；② 每组只保留本规格第 5 节所列的唯一一行；③ 动作冲突时按「开屏类端点保留 reject-200」的规则归一。
- **不做什么**：本规格不涉及 `build.py` 的具体代码修改（`build.py` 本阶段不在工作范围内）；不改动 `[Map Local]`、`[Script]`、`[Rule]` 等其他段；不引入新端点；不改动 MITM hostname。
- **验证要求**：清理后须跑通既有校验（`check.py`），并真机验证 4 个 App 冷启动：开屏仍被拦截、无异常重试/启动延迟；同时验证「URL Rewrite 首条匹配胜出」这一前提是否成立（拼多多、滴滴两组的「行为不变」结论依赖该前提）；滴滴 `mget` 另须确认 URL Rewrite 与 Map Local 同命中时的实际生效方。
