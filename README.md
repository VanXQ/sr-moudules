# Van 去广告 · Shadowrocket 自写模块

自用去广告合集。规则与脚本全部来自已 fork 到自己名下的上游仓库（或上游原址），脚本文件托管在本仓库，Shadowrocket 直接拉 raw 链接安装。

三档场景共用一套去广告模块。以下 **三种装机形态三选一（不要混用）**：
1. **合集单条**（最省事）：`Van-ADBlock.sgmodule`
2. **三件套拆分**：`Van-Base` → `Van-AppCleanup` → `Van-YouTube`
3. **按应用独立开关（推荐精细控制）**：`Van-Base` + `Van-YouTube` + 按需勾选 `modules/apps/Van-App-*.sgmodule`（在 Shadowrocket 模块页一键启停单个 App 的全部规则、脚本与 MITM 解密）

所有形态均由 `tools/build_modules.py` 从单一真源（`Van-Base` + `modules/apps/` + `Van-YouTube`）自动汇总并校验等价，零漂移。

## 安装

### 形态一：合集（单条订阅）

```
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-ADBlock.sgmodule
```

### 形态二：三件套拆分（按顺序添加）

```
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Base.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-AppCleanup.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-YouTube.sgmodule
```

### 形态三：按应用独立开关（底座 + 油管 + 按需选装 App）

在 Shadowrocket 模块页关闭任意单个 App 模块即可同时关闭其规则、脚本与 MITM：

```
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Base.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-YouTube.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Douyin.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Weibo.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Xiaohongshu.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Meituan.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Didi.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Taobao.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-JD.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Pinduoduo.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Goofish.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Ctrip.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Amap.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-BaiduNetdisk.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Bilibili.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Misc.sgmodule
```

### 同步构建与校验

修改 `Van-Base.sgmodule`、`modules/apps/Van-App-*.sgmodule` 或 `Van-YouTube.sgmodule` 后运行：

```sh
python3 -B tools/build_modules.py --build
python3 -B tools/build_modules.py --check
```

### 订阅来源

场景文件来自 `codex/scene-configs`，模块和所引用的脚本来自 `dev/v2-rebuild`。场景分支从早期提交 `fe4a1292` 分出，继承的旧模块引用 `main` 脚本。更新场景时请保留模块订阅来源。

切换形态时先停用原形态的全部去广告模块，再启用目标形态，避免规则与脚本重复执行。

## 文件

| 文件 | 说明 |
|---|---|
| `Van-Base.sgmodule` | 通用广告域名、HTTPDNS 和平台过滤 |
| `Van-AppCleanup.sgmodule` | 应用专项规则、响应改写与脚本 |
| `Van-YouTube.sgmodule` | YouTube 规则与脚本 |
| `Van-ADBlock.sgmodule` | 三个拆分模块的合集（与三件套二选一） |
| `Van-Enhance.sgmodule` | 可选增强：外链去追踪直跳、微信拦截页手动直开卡片（保留原提示页；关闭模块即恢复） |
| `Van-MapKit.sgmodule` | 苹果地图增强（QUIC 回退优先于 PROXY；出境如需随当地网络可手动停用本模块） |
| `Van-WeatherKit.sgmodule` | 苹果天气增强（支持 `ids=` 位于查询首位或后续位置） |
| `modules/` | 5 个备用模块（3 个 B 站、2 个 DualSubs），默认停用 |
| `scripts/` | 本地托管脚本，以实际启用模块的 `script-path` 为准 |
| `README.md` | 本文件 |

## 2026-12-21 联合审计与加固

- **安全浏览恢复（A01 / D1）**：移除对 Google（`safebrowsing.googleapis.com`）、Apple（`safebrowsing.apple`、`safebrowsing.g.applimg.com`）与腾讯安全浏览（`safebrowsing.urlsec.qq.com`）的默认拒绝，回归场景路由。
- **7 个 JSON 脚本长整数保真（A02）**：`douyin-adblock.js`、`jd.js`、`taobao.js`、`pinduoduo.js`、`weibo_launch.js`、`weibo_main.js`、`xiaohongshu.js` 全部加入词法级超安全整数保护与无广告原样透传（修复微博无广告强改写与拼多多无推广插样式问题）。
- **业务误伤与容错加固（A03 / A04 / D4）**：收窄美团 `openscreen` / `appstatus` 参数边界并移除重叠 `openscreen` 兜底；滴滴 5 条 jq 全部包裹类型检查与 `try ... catch $original` 并保留安全中心/钱包余额；撤下闲鱼 `trade.full.info` 3 组件白名单；移除 Adobe 5 条授权/激活域名及 `apd-pcdnwxlogin.teg.tencent-cloud.net`、`qiyukf.com`、`yunxinfw.com` 误拦。
- **路由边界与增强修正（A05 / A10 / D2 / D3）**：MapKit 三条 `QUIC` 规则移至 `PROXY` 之前；清理 Base 残留的 4 条不明出口规则（`bsbsb.top`、`app.tubemaxapp.com`、`8.210.3.170/32`、`47.75.72.47/32`）；WeatherKit 兼容 `ids=` 位于首位与后续位置。
- **自动化验证**：新增 48 组三场景×模块联合矩阵（`Audit/verify-joint-matrix.py`）、7 脚本长整数无损测试（`Audit/verify-scripts-bigint.js`）、jq 回归测试（`Audit/verify-jq.py`）及前置直连遮蔽模型校验（`Audit/verify-feedback-model.py`）。

## 覆盖表（v1）

| App | 去广告手段 | 备注 |
|---|---|---|
| 开屏/通用 | [Rule] 2,227 条 + [URL Rewrite] 1,441 条（adlite + adultramax 修剪版，第八阶段去重后） | 覆盖几十个 App 的开屏与广告接口 |
| 抖音 | 1 条 Script（`douyin-adblock.js`，删 `is_ads` 字段）+ Map Local 1 条 | 脚本来自 VanXQ/surge 原样 |
| 油管 | 3 条 Script（`youtube.response.js` 压缩 bundle + `youtube.request.js`） | 脚本来自 VanXQ/sgmodule（Maasea）原样；见下方说明 |
| 淘宝 | 2 条 Script（`taobao.js`）+ Map Local 24 条 | 来自 VanXQ/ukix |
| 京东 | 1 条 Script（`jd.js`）+ Map Local 1 条 | 来自 VanXQ/ukix |
| 拼多多 | 1 条 Script（`pinduoduo.js`）+ Map Local 21 条 | 来自 VanXQ/ukix |
| 小红书 | 12 条 Script（`xiaohongshu.js`）+ 31 条 Body Rewrite jq（向晚）+ Map Local 5 条 | 脚本来自 VanXQ/ukix，jq 来自 LOWERTOP 向晚版 |
| 美团 | Map Local 6 条（开屏） | 来自 VanXQ/ukix |
| 闲鱼 | 14 条 Body Rewrite jq + Map Local 7 条 | 来自 VanXQ/ukix |
| 滴滴 | 5 条 Body Rewrite jq + Map Local 18 条 | jq 来自 iab0x00/ProxyRules |
| 携程 | Map Local 2 条 | 来自 LOWERTOP；第八阶段起 Body Rewrite jq 已删（死代码，见下方） |
| 微博 | 4 条 Script（`weibo_main.js` + `weibo_launch.js`）+ Map Local 26 条 | 脚本来自 zmqcherish/proxy-script |

模块级开关（装好后在模块详情里改）：

- YouTube：屏蔽上传按钮 / 屏蔽选段按钮 / 屏蔽Shorts按钮 / 字幕翻译语言（语言代码或 off）/ 启用调试模式
- 拼多多：`屏蔽多多视频`（默认 `true`，屏蔽底部「多多视频」标签）
- 京东：`屏蔽逛与短视频`（默认 `true`，屏蔽底部「逛」与短视频标签）

携程的开屏、弹窗和瀑布广告开关已随对应的 Body Rewrite 规则移除。当前 dev 合集头只提供 YouTube 参数。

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

## 第八阶段（去重与解耦，2026-12-10）

| 指标 | 第七阶段终态 | 第八阶段 | 变化 |
|---|---|---|---|
| 总行数（合集） | 4,047 | 3,887 | −160（零行为变化的删除） |
| 文件大小（合集） | 274,691 字节 | 258,395 字节 | −16,296 |
| [Rule] | 2,291 | 2,227 | −64（父级覆盖删除；另 4 条跨模块覆盖保留） |
| [URL Rewrite] | 1,530 | 1,441 | −88（归一化去重）−1（恒电行，§10.1 合规删除） |
| [Body Rewrite] | 57 | 50 | −7（死代码：URL Rewrite 已先行拦截） |
| MITM host | 1,154 | 875 | −279（`host_used` 改为 token 匹配 + http-only 行不计用量；删 290、增 11） |

拆分形态：三个模块，合集保留为兼容件；启用顺序 Base → AppCleanup → YouTube。详见 `Audit/phase8-decoupling.md` 与 `Audit/phase8-dedup.md`。

## MITM 说明

- MITM 共 875 个 host（含 1 条排除项 `-i.vip.iqiyi.com`），全部带 `%APPEND%`。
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

## 故障排查、回滚与维护（第十阶段补齐，任务书 §17.7）

### CA 证书要求

MITM 生效的前提是在 Shadowrocket 内安装并信任 CA 证书（Shadowrocket → 配置 → 证书）。证书由 Shadowrocket 本地生成，**不在仓库里**。证书未信任时，MITM host 不解密、响应脚本拿不到明文，净化失效但不断网。

### 故障排查

- 模块加载失败：检查 raw 链接能否打开、仓库是否公开；删掉重装一次。
- 广告复现：确认对应模块已启用、MITM 证书已信任；开屏类看 Base/合集，App 内广告看 AppCleanup/合集里的对应专项。
- App 打不开或功能异常：先停用对应 App 的专项（拆分形态）或停用合集定位；登录/支付/验证码问题优先怀疑 MITM 误伤——但支付类 host 已全部排除在 MITM 外（76 个银行/支付/金融/微信安全域名），先看是不是 App 自身问题。
- 发热/耗电异常：先停用脚本最多的专项（小红书 12 条脚本、微博 4 条），观察是否恢复；已知拼多多超大响应在 Mock 中耗时 25.9 秒（1.52MB，超 timeout=5），修复提案见 `Audit/phase9-failopen.md` P1，未实施。

### 独立禁用

拆分形态下三模块可各自独立停用：停 Base 只丢通用广告层，App 专项照常；停 AppCleanup 只丢 App 专项净化；停 YouTube 只影响油管。合集形态只有启用/停用两种状态，停用即退回仅场景主配置。

### 版本回滚（三条路径，详见 `Audit/phase9-degradation.md` §7）

1. 合集版本回退：停用当前合集 → 从 `dev/v2-rebuild` 历史取上一版合集（commit `1c3b5ee8`，去重前、拆分前）装回 → 确认 MITM 证书仍信任 → 按 `Audit/phase9-device-plan.md` R-01~R-18 做最小回归抽查。注意 `1c3b5ee8` 是临时回退件（含恒电行与未去重冗余），回退后须记录问题现象、待修复后重新升级。
2. 形态回退（拆分 → 合集）：停用三个拆分模块 → 启用合集新版→ 同上做最小回归抽查。
3. 全停：停用全部模块 → 网络退回仅场景主配置；分流、Tailscale、EasyTier、NAS 访问均不受影响；定位清楚后再恢复。

### 后续维护流程

上游变化 → 固定上游 Commit SHA → 生成差异 → 授权核查 → 安全审计 → Shadowrocket 适配 → 去重与冲突检测 → 性能及回归测试 → 生成候选 PR → 人工审核 → 真机验收 → 发布正式版本。只允许自动检测更新，**禁止自动部署未经审核的上游资源**、禁止自动合并、禁止自动发布。GitHub Actions 须最小权限、固定 Action SHA、不向不可信代码提供 Secret。

## 已知外部依赖

- （已删除）Map Local 里曾有 1 条引用第三方文件：滴滴小桔充电页面的替换 JS，`https://kelee.one/Resource/JavaScript/XiaojukejiCharge/XiaojukejiCharge_remove_ads.js`。第四阶段已删除该条（kelee.one 对外网 curl 返回 Cloudflare 拦截页，无法托管进自己仓库，留原地址违反任务书 §10.1）；删除只影响滴滴充电页那一个页面，不影响其它。

## 诚实说明

- YouTube 的 `youtube.response.js` 是压缩过的 bundle（132 KB，3 行），**原样拿来用、没逐行审过**。它来自已 fork 的 Maasea/sgmodule，版本是上游 2026/7/19 的 Build。
- [Rule] / [URL Rewrite] 的 3,600 多条规则来自 yfamilys 的 adlite + adultramax，是按域名/URL 拦截的静态规则，本身不执行代码，风险低；但 MITM 范围因此比较大（875 个 host），都是广告/统计类域名。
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
