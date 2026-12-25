# iPhone 反馈候选版 · 2026-12-11

基线为 `fe4a1292`。真机反馈包括美团「领券」「余额」页面无法打开，以及抖音、微博、携程开屏广告漏拦。

| App | 候选改动 | 证据和限制 |
|---|---|---|
| 美团 | 撤销 s3plus 整域拒绝，保留广告素材路径。放行共享页面配置、waimai-alita 包、AWP JSON、Horn 配置和两条规则中的 loadInfo。移除 AWP 和 Horn 的两条 MITM 主机。 | 现有规则确实命中这些静态样例。美团技术资料确认 AWP 和 Horn 用于业务前端与客户端配置。领券、余额的实际命中仍待 iPhone 验证。 |
| 抖音 | 增加 aweme.snssdk.com 的旧版 screen/ad 精确路径，含有无末尾斜杠及查询串。 | 公开规则记录了该端点；iPhone 上显示「已预加载」的素材来源仍未知。 |
| 微博 | 预加载保留同一主机与路径，覆盖 v1/v2 和带查询串的请求。 | 公开 iOS 记录包含 v1/v2。是否覆盖此次素材仍待真机验证。 |
| 携程 | 同一已解密主机补充精确的 json/getAdsList 并保留 tripAds。 | 公开规则记录该端点。复验开屏、机票/酒店搜索及订单页。 |

同步修改合集与 AppCleanup。JavaScript 和其他拆分模块保持原样。候选减少 1 条 Rule、2 条 URL Rewrite、2 个 MITM 项，未引入新的脚本或依赖。

本地校验使用 `python3.11+` 运行 `Audit/verify-iphone-feedback.py`，旧版 26/48、候选版 48/48 命中预期。六个规则段等价，MITM 共 873 项（含一个排除项）。同一台 Mac 的既有 Node Mock 测试两版均为 77/95 通过、18 项失败，失败编号一致。URL 样例验证匹配范围，iPhone App 行为待复验。

真机先用同一网络复验美团两个入口，再观察三款 App 的开屏广告。若切换合集版本，候选版的 72 小时稳定性计时从切换时重新起算。

- 美团 AWP 与 Horn [前端技术体系](https://tech.meituan.com/2017/05/12/hotel-fe-tech-system.html) [客户端高可用体系](https://tech.meituan.com/2018/05/31/waimai-client-high-availability.html)
- 接口参考 [抖音历史规则](https://github.com/lbrachel/Surge/blob/master/Shadowrocket.conf) [微博 iOS 请求记录](https://github.com/yichahucha/surge/issues/114) [携程广告接口记录](https://github.com/blackmatrix7/ios_rule_script/blob/master/rewrite/QuantumultX/AdvertisingLite/AdvertisingLite.conf)
