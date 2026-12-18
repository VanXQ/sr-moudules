# Van 去广告 · Shadowrocket 自写模块

自用去广告合集。规则与脚本全部来自已 fork 到自己名下的上游仓库（或上游原址），脚本文件托管在本仓库，Shadowrocket 直接拉 raw 链接安装。

第八阶段（2026-12-10）起拆为 3 个模块（合集保留为兼容件，见下）。启用顺序：**Base → AppCleanup → YouTube**。

## 安装

Shadowrocket → 配置 → 模块 → 右上角 `+` → 依次粘贴（dev 分支，第八阶段最新版）：

```
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Base.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-AppCleanup.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-YouTube.sgmodule
```

合集（兼容件，去重后，3,887 行）：

```
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-ADBlock.sgmodule
```

### 当前使用形态（2026-12-10，第十阶段）

- **目前只用合集**：dev 分支去重后 3,887 行版已装机试用；拆分三模块暂不上机（2026-12-10 定）。合集与三模块是同一内容，二选一，**不要同时启用**（规则与脚本会跑两遍）。
- 想试拆分形态时：先停用/删除合集，再按 Base → AppCleanup → YouTube 的顺序依次添加。

仓库必须是**公开**的，否则 Shadowrocket 拉不到 raw 链接。main 分支仍是 2026-12-09 发布的均衡版（3,873 行），未含第八阶段的去重与拆分。

## 文件

| 文件 | 说明 |
|---|---|
| `Van-Base.sgmodule` | 基础模块（3,047 行，约 175 KB）：通用广告域名/平台过滤 + 开屏/通用 URL Rewrite + [Header Rewrite] 1 条 + Map Local 5 条 + MITM 749 |
| `Van-AppCleanup.sgmodule` | App 净化模块（821 行，约 75 KB）：10 个 App 的专项净化（Script 21、Body Rewrite 50、Map Local 106）+ MITM 124 |
| `Van-YouTube.sgmodule` | YouTube 模块（47 行，约 3 KB）：油管 24 条 Rule + 3 条 URL Rewrite + 3 条 Script + MITM 2 |
| `Van-ADBlock.sgmodule` | 合并模块（3,887 行，约 252 KB）：三模块的并集，兼容件 |
| `scripts/` | 全部 9 个 `.js`，模块里的 script-path 全部指向这里 |
| `README.md` | 本文件 |

## 场景配置

### 场景定版表（Van，2026-12-12）

| 项目 | 在家 | 出门 | 出境 |
|---|---|---|---|
| 去广告模块 | 全局共用 | 同左 | 同左 |
| 内置 Tailscale | 常开，优先局域网 P2P | 常开，优先 P2P | 常开，优先 P2P |
| NAS 三入口 | 精确匹配域名、IPv4 /32 和 IPv6 /128，走 `TAILSCALE` | 按 ts.net 和 tailnet 网段走 `TAILSCALE` | 同出门 |
| Tinycast | 统一使用下方的 HTTPS 地址 | 同左 | 同左 |
| 境内外分流 | 境内直连、境外代理 | 境内直连、境外代理 | 默认直连，暂未启用回国影音 |

在 Shadowrocket 的「配置」页添加下表中的 Raw 链接。使用「全局路由 → 场景」时，把各场景绑定到新下载的文件。仅切换「配置」页的选中项可能仍会加载旧的场景绑定。节点、证书和 Tailscale 设置由 App 管理。三档都开启 Tailscale，关闭「始终使用 DERP」，共用同一套全局去广告模块。

| 配置 | NAS | 大陆服务 | 海外服务 | AI 固定出口与邮件分流 |
|---|---|---|---|---|
| [在家](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%9C%A8%E5%AE%B6.conf) | NAS 三入口走 Tailscale，优先局域网 P2P | 国内服务规则和 GEOIP CN 直连 | 默认代理 | `AI-US`（外 `select` + 内隐藏 `AI-US-Auto` `fallback`）+ 单行 `AI-JP` + `AI-Google` / `AI-Claude` + 隐藏 `Mail-SMTP` |
| [出门](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E9%97%A8.conf) | MagicDNS、tailnet IPv4 和 IPv6 经 Tailscale | 国内服务规则和 GEOIP CN 直连 | 默认代理 | 同在家 |
| [出境](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E5%A2%83.conf) | 同出门 | 默认直连，影音回国清单为空 | 默认直连 | 同在家 AI 架构（`AI-Google`/`AI-Claude` 末位保留 `DIRECT` 可选；邮件默认直连） |

### AI 固定出口与邮件分流（2026-12-18 实测升级）

- `AI-US`（纯子组 `select, AI-US-Auto, AI-US-Manual`，默认 `AI-US-Auto`；因 Shadowrocket 同行混写子组与 `policy-regex-filter` 会忽略子组，故将逃生池独立为 `AI-US-Manual`）：
  - 内层 `AI-US-Auto`（`fallback`，`interval=600, timeout=8`，`hidden=true`）：平时死锁 ① `美国 01-优化-GPT`（实测 `124ms`），超时 `>8s` 自动跨机场顺延 ② `美国F3`（正式线、`148ms`）→ ③ `美国 02 优化`（非机房标兜底）；
  - `AI-US-Manual`（纯正则 `select`，默认 `美国 01-优化-GPT`）：收录 12 个美区固定 IP 逃生节点，剔除动态 `US-BALANCER-*` 与已失效 `AG4`。
- `AI-JP`（精简为单行 `select`，移除后台 `fallback` 定时测速）：Mac 端日区账号已由 Cockpit Tools 独立走东京代理接管，此处仅保留东京 3 个 `AS51847` 节点供 iPhone 或跨区应急。
- `AI-Google`（`select, AI-US, AI-US-Manual, AI-JP`，默认 `AI-US`）：承载 Google / Gemini / Antigravity 与 `imap.gmail.com`；Google 单独送中时只需在 `AI-US-Manual` 选好逃生节点并将 `AI-Google` 切到 `AI-US-Manual`（或 `AI-JP`），不连坐 OpenAI 和 Claude。
- `AI-Claude`（`select, AI-US, AI-JP`，默认 `AI-US`）：承载 Claude / Anthropic 域名，保持固定 IP。
- 邮件分流（`在家` / `出门`）：
  - 国内邮箱（北交 / 新大 / 163 / QQ）与 Outlook（`outlook.office365.com` / `smtp.office365.com` / `login.microsoftonline.com`）显式 `DIRECT` 并连同 iCloud Mail（`imap/smtp.mail.me.com`）加入 `always-real-ip`；
  - `imap.gmail.com` 随 `AI-Google` 同出口；`smtp.gmail.com` 走隐藏容灾组 `Mail-SMTP`（`美国 01 | AnyTLS` → `美国 02 | AnyTLS` → `US-Fixed-03`，精准绕开优化线封禁出站 `587` 端口的问题）。
- 前置保护：`DOMAIN,play.googleapis.com,REJECT`（Antigravity 遥测拦截）与 `DOMAIN,youtubei.googleapis.com,PROXY`（出境为 `DIRECT`）均排在 `googleapis.com` 之前，防止被 `AI-Google` 覆盖或被 YouTube 流量占满 AI 专线。

**Tinycast 的 Web UI Address** 三档固定为 `https://hwnas.tailb2c131.ts.net:18081`。证书按域名校验，测试指定 IPv4 或 IPv6 时也要保留该域名。其他设备同样优先填 MagicDNS 名称。直接访问局域网地址 `192.168.10.2` 仍走本地网络。

在家档将 `hwnas.tailb2c131.ts.net`、`100.121.41.99/32` 和 `fd7a:115c:a1e0::e739:2964/128` 交给 `TAILSCALE`，移除三条旧的 `[Host]` 映射。Tailscale 根据网络条件选择实际路径。2026-12-12 在家实测，NAS 看到 Mac 对端为 `192.168.10.3:41641`，当时数据经局域网 P2P 传输。关闭「始终使用 DERP」仍允许在直连不可用时回退。

**对照实验**中，开启内置 TS 时旧映射未将目标转到局域网地址。关闭 TS 后，仅 MagicDNS 映射到 `192.168.10.2`，两个字面 IP 仍未转换，Tinycast 所需的 Tailscale Serve 也无法访问。此前 IPv6 明文 HTTP 18080 超时，HTTPS 18081 使用域名校验证书并指定 IPv6 时可用。

出境档以后可按服务逐项添加 `TAILSCALE` 规则，启用前先核实 NAS 已选为出口节点。影音候选为哔哩哔哩、腾讯视频、爱奇艺、优酷、芒果 TV、网易云音乐和 QQ 音乐。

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

携程原模块的「开屏广告 / 弹窗广告 / 瀑布广告」三个开关，第八阶段起不再提供——它们驱动的那条 Body Rewrite jq 是死代码（URL Rewrite 在请求阶段已拦截，jq 永收不到响应），行已删除，开关随之移除。合集 `Van-ADBlock.sgmodule` 的头里还留着这 3 个开关（无引用，仅 UI 显示，无害）。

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

拆分形态：3 个模块（Base 3,047 行 / AppCleanup 821 行 / YouTube 47 行），合集保留为兼容件；启用顺序 Base → AppCleanup → YouTube。详见 `Audit/phase8-decoupling.md` 与 `Audit/phase8-dedup.md`。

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

1. 合集版本回退：停用当前合集 → 从 `dev/v2-rebuild` 历史取上一版合集（commit `1c3b5ee8`，4,052 行，去重前、拆分前）装回 → 确认 MITM 证书仍信任 → 按 `Audit/phase9-device-plan.md` R-01~R-18 做最小回归抽查。注意 `1c3b5ee8` 是临时回退件（含恒电行与未去重冗余），回退后须记录问题现象、待修复后重新升级。
2. 形态回退（拆分 → 合集）：停用三个拆分模块 → 启用合集新版（3,887 行）→ 同上做最小回归抽查。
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
