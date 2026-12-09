# Van 去广告 · Shadowrocket 自写模块

自用去广告合集 v1。规则与脚本全部来自已 fork 到自己名下的上游仓库（或上游原址），脚本文件托管在本仓库，Shadowrocket 直接拉 raw 链接安装。

## 安装

Shadowrocket → 配置 → 模块 → 右上角 `+` → 粘贴：

```
https://raw.githubusercontent.com/VanXQ/sr-moudules/main/Van-ADBlock.sgmodule
```

仓库必须是**公开**的，否则 Shadowrocket 拉不到 raw 链接。

## 文件

| 文件 | 说明 |
|---|---|
| `Van-ADBlock.sgmodule` | 合并模块（3,873 行，约 261 KB） |
| `scripts/` | 全部 9 个 `.js`，模块里的 script-path 全部指向这里 |
| `README.md` | 本文件 |

## 覆盖表（v1）

| App | 去广告手段 | 备注 |
|---|---|---|
| 开屏/通用 | [Rule] 2,894 条 + [URL Rewrite] 2,122 条（adlite + adultramax 全量） | 覆盖几十个 App 的开屏与广告接口 |
| 抖音 | 1 条 Script（`douyin-adblock.js`，删 `is_ads` 字段）+ Map Local 1 条 | 脚本来自 VanXQ/surge 原样 |
| 油管 | 3 条 Script（`youtube.response.js` 压缩 bundle + `youtube.request.js`） | 脚本来自 VanXQ/sgmodule（Maasea）原样；见下方说明 |
| 淘宝 | 2 条 Script（`taobao.js`）+ Map Local 24 条 | 来自 VanXQ/ukix |
| 京东 | 1 条 Script（`jd.js`）+ Map Local 1 条 | 来自 VanXQ/ukix |
| 拼多多 | 1 条 Script（`pinduoduo.js`）+ Map Local 21 条 | 来自 VanXQ/ukix |
| 小红书 | 12 条 Script（`xiaohongshu.js`）+ 35 条 Body Rewrite jq（向晚）+ Map Local 5 条 | 脚本来自 VanXQ/ukix，jq 来自 LOWERTOP 向晚版 |
| 美团 | Map Local 6 条（开屏） | 来自 VanXQ/ukix |
| 闲鱼 | 16 条 Body Rewrite jq + Map Local 7 条 | 来自 VanXQ/ukix |
| 滴滴 | 5 条 Body Rewrite jq + Map Local 18 条 | jq 来自 iab0x00/ProxyRules |
| 携程 | 1 条 Body Rewrite jq + Map Local 2 条 | 来自 LOWERTOP；开关见下方 |
| 微博 | 4 条 Script（`weibo_main.js` + `weibo_launch.js`）+ Map Local 26 条 | 脚本来自 zmqcherish/proxy-script |

模块级开关（装好后在模块详情里改）：

- YouTube：屏蔽上传按钮 / 屏蔽选段按钮 / 屏蔽Shorts按钮 / 字幕翻译语言（语言代码或 off）/ 启用调试模式
- 携程：开屏广告 / 弹窗广告 / 瀑布广告（默认全开）

携程原模块还有「追踪埋点 / 携程网关」两个开关，v1 没收——它们驱动的是携程的 [Rule]，v1 没收那段规则，所以开关也一并去掉。

## 轻量说明（均衡版，2026-12-09）

v1 是 adlite + adultramax 全量拼出来的，均衡版把 adultramax 里与 Van 的 11 个 App 无关的部分砍掉，只留 11 个 App 相关 + 通用开屏/广告接口。上面覆盖表里「开屏/通用」一行写的「adlite + adultramax 全量」是 v1 的口径，均衡版起改为「adlite 全量 + adultramax 修剪版」。

| 指标 | v1 | 均衡版 | 变化 |
|---|---|---|---|
| 总行数 | 5,243 | 3,611 | −1,632（−31%） |
| 文件大小 | 346,132 字节（约 338 KB） | 257,871 字节（约 252 KB） | −88,261（−26%） |
| [Rule] | 2,894 | 1,849 | −1,045 |
| [URL Rewrite] | 2,122 | 1,535 | −587 |
| MITM host | 1,315 | 1,155 | −160 |

**砍掉的**：adultramax 里 1,780 条规则（[Rule] 1,047 条 + [URL Rewrite] 733 条），全部是明确属于清单之外 App 的专属广告接口。砍得最多的：酷狗 53、网易系（163.com 51、126.net 26、有道 47）、知乎 48、芒果 TV 42、爱奇艺 38、搜狐 38、UC 浏览器 37+26、高德 32、优酷 31、酷我 29、喜马拉雅 24、小米/MIUI 22+21、58 同城 19、LINE 18+14、顺丰 15，另有银行/支付类规则（支付宝、财付通、银联等，一并去掉）。判断方法是逐行提取域名、换算成注册域，只有整行域名全在「其它 App + 银行/支付」清单里才去掉；过滤逻辑写在 `build.py` 的 `DROP_REGDOMS` 里，重新跑构建即可复现。

**保留的**：全部 9 个脚本和 24 条 Script 条目；全部 Body Rewrite jq（57 条）；全部 Map Local（112 条）；adlite 全量（轻量开屏专项，[Rule] 6 条 + [URL Rewrite] 449 条）；[Header Rewrite] 1 条；模块级开关不变。adlite 里有 2 条规则（如 `ad.12306.cn` 的 DIRECT 白名单）与被砍的 adultramax 规则重复，合并后仍通过 adlite 留着。

**拿不准的都留着**：新浪系全部保留（`mobile.sina.cn` 上有微博 SDK 的 wb*/sdk* 端口，归属不明）；通用广告联盟与统计 SDK 全部保留（百度、腾讯、搜狗、adobe、yahoo、msn、onetad、umeng、个推、51y5.net 推送、随身云 DMP 等）；ByteDance 广告基建（穿山甲/pstatp/snssdk）与阿里广告基建全部保留。被砍的 App 里如果 Van 以后用上了（比如有道词典、高德、顺丰、饿了么、菜鸟），把对应域名从 `DROP_REGDOMS` 里删掉、重新构建即可加回来。

MITM 跟着瘦了 160 个 host：银行/支付/微信安全剔除仍是 76 个，一个没回来；「用不到」剔除从 304 增至 464（被砍规则才用的域名）。

模块已接手原配置第 5 节的去广告覆盖：三份 RULE-SET（BlockHttpDNS、AWAvenue、AdvertisingLite 精简版）+ 5.4 显式兜底共补了 262 条 [Rule]（BlockHttpDNS 54、AWAvenue 148、AdvertisingLite 54、5.4 兜底 6），[Rule] 从 1,849 增至 2,111，总行数 3,611 → 3,873。只补了属于 11 个 App 或通用开屏/广告接口的缺口（另两份的广告服务器 IP 没补：易变、量大，其中还有私网段）；MITM 不变（1,155 个 host——[Rule] 不参与 MITM 取并集）。补缺口的逻辑写在 `build.py` 的 `_gap_decide` 里，三份列表存在 `reference/` 下，重新跑构建即可复现。

## 不覆盖的

| App / 类 | 原因 |
|---|---|
| Telegram | Sponsored 广告走 MTProto 加密通道，不走 HTTPS 广告接口，任何模块都拦不住。只能开 Telegram Premium（官方：Premium 用户不看 Sponsored），或把频道 Boost 到 50 级。 |
| X、Instagram | 不存在 Shadowrocket 模块，只有安卓 Xposed / 用户脚本 / 浏览器插件方案。 |
| 支付宝、银行类 App | SSL Pinning，MITM 会触发风控；**一个 host 都没进 MITM**。不碰支付类流量是底线。 |
| 养基宝 | 基金记账工具，无人写模块。 |
| 抖省省 | 抖音官方团购 App，无人写模块。 |
| 豆包 | 几乎没广告，不需要。 |

## MITM 说明

- MITM 共 1,155 个 host（含 1 条排除项 `-i.vip.iqiyi.com`），全部带 `%APPEND%`。
- 取并集的口径：上面所有内容实际需要的 hostname，**且至少被一条规则/脚本/rewrite 用到**；用不到的 464 个 host 已剔除（多为 adlite/adultramax 其它 App 的脚本才用的域名，以及裸 IP 段）。
- 以下 76 个银行/支付/金融/微信安全域名**已从 MITM 里剔除**（即使上游模块里有）：

```
95598.csg.cn、ad.ysepay.com、ads.95516.com、ads.ysepay.com、adv.ccb.com、
api.51credit.com、api.jr.mi.com、app.95504.net、app.95598pay.com、
app.api.qjjfin.com、app.duxiaoman.com、ccmsupport-sz.tenpay.com、
cdn-xyk-app.bankofbeijing.com.cn、cdn.jlbank.com.cn、
cdnmobibank.bankofbeijing.com.cn、cgbank.oss-cn-shenzhen.aliyuncs.com、
creditcard.bankcomm.cn、creditcard.bankcomm.com、
creditcardapp.bankcomm.cn、creditcardapp.bankcomm.com、d.psbc.com、
direct.z-bank.com、elife.icbc.com.cn、enjoy.cdn-static.abchina.com、
file.cibfintech.com、hcz-member.pingan.com.cn、image.spdbccc.com.cn、
images.cib.com.cn、imcs.citicbank.com、intellicc.bas.cmbchina.com、
intellicc.bcs.cmbchina.com、iobs.pingan.com.cn、jz.wacaijizhang.com、
lban.spdb.com.cn、m.creditcard.ecitic.com、m.prod.app.hsbcfts.com.cn、
m.stock.pingan.com、maam.pingan.com.cn、mbank.grcbank.com、
mbank5.jsbchina.cn、mbasecc.bas.cmbchina.com、mbasecc.bcs.cmbchina.com、
mbmodule-openapi.paas.cmbchina.com、mcc.psbc.com、midc.cdn-static.abchina.com.cn、
minipro.95504.net、mlife.jf365.boc.cn、mobile.cebbank.com、
mobilepaas.abchina.com.cn、mpos-pic.helipay.com、mps.95508.com、
mres.aibank.com、ms.jr.jd.com、openapi.boc.cn、pacdn.m.stock.pingan.com、
promote-trx.helipay.com、pv.elife.icbc.com.cn、rs.creditcard.cmbc.com.cn、
security.wechat.com、sichuan.95504.net、static.95508.com、
static.creditcard.hxb.com.cn、static.mobile-bank.psbc.com、static.psbc.com、
tysdk.95516.com、ump.sz.creditcard.ecitic.com、v.icbc.com.cn、
wallet.95516.com、wap.bank.ecitic.com、wap.spdb.com.cn、
webappcfg.paas.cmbchina.com、weixin110.qq.com、www.cmbc.com.cn、
yghsh.cebbank.com、yunbusiness.ccb.com、zjmbank.js96008.com
```

注意：`*.bcebos.com`（百度云 CDN）**不在**剔除之列——它是百度对象存储，不是光大银行（`ceb` 关键字会误伤它，已特意排除在关键词之外）。

## 已知外部依赖

- Map Local 里有 1 条引用了第三方文件：滴滴小桔充电页面的替换 JS，`https://kelee.one/Resource/JavaScript/XiaojukejiCharge/XiaojukejiCharge_remove_ads.js`。这个文件拉不到本地——kelee.one 对外网 curl 返回 Cloudflare 拦截页，所以没法托管进自己仓库，暂留原地址。Mac 上 Shadowrocket 运行时再拉，大概率能过；如果这条规则失效，只影响滴滴充电页那一个页面，不影响其它。

## 诚实说明

- YouTube 的 `youtube.response.js` 是压缩过的 bundle（132 KB，3 行），**原样拿来用、没逐行审过**。它来自已 fork 的 Maasea/sgmodule，版本是上游 2026/7/19 的 Build。
- [Rule] / [URL Rewrite] 的 3,600 多条规则来自 yfamilys 的 adlite + adultramax，是按域名/URL 拦截的静态规则，本身不执行代码，风险低；但 MITM 范围因此比较大（1,155 个 host），都是广告/统计类域名。
- adultramax 的 [Header Rewrite] 只收了 1 条（小餐科技 banner/popup 置空）；另 1 条是 Bilibili grpc 状态微调、与去广告无关，没收。

## 上游同步规矩

**合上游更新前先 diff 再合，绝不直接覆盖。**

- 本模块的源头：adlite / adultramax（yfamilys）、VanXQ/surge（抖音）、VanXQ/sgmodule（油管）、VanXQ/ukix（淘宝/京东/拼多多/小红书/美团/闲鱼）、iab0x00/ProxyRules（滴滴）、LOWERTOP/Shadowrocket-First（携程、向晚小红书）、zmqcherish/proxy-script（微博）。
- 更新流程：拉新版源文件 → diff 看改了什么 → 只合入广告相关的改动 → 重新跑本地构建脚本核对 MITM 与脚本 → 再推仓库。
- 来路不明的改动不合；银行/支付类域名永远不进 MITM。

## v1 没收的（留给 v1.1 决定）

- 拼多多 7 条 jq、Reukix 小红书 4 条 jq、抖音 3 条 URL-REGEX、油管 2 条 QUIC 规则 + 5 条 URL Rewrite、闲鱼 7 条 Map Local、美团 5 条 Map Local、淘宝/京东/拼多多/小红书（Reukix 版）的 [Rule] + [Map Local]、向晚小红书的 [Rule] 9 条 + [URL Rewrite] 11 条、滴滴 [Rule] 4 条 + [URL Rewrite] 9 条、携程 [Rule] 3 条。
- 酷我会员解锁、百度云倍速：不是去广告，不收。
- master-zen 的 `douyin-ad.js`：只作备选，v1 不放。
