# Phase 4 基础过滤重构总报告

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第四阶段（只出方案与输入文件，不改生成物）
- 权威依据：项目执行任务书 §4 / §6.1 / §6.3 / §7 / §8 / §10 / §11；`research/adrules.md`、`research/compat.md`、`research/video.md`、`research/kelee.md`；`Audit/Reports/phase1-audit-2026-12-10.md` §5；`Audit/Reports/phase2-synthesis-2026-12-10.md` §2 / §5；`Audit/coverage-matrix.json`；`Audit/Sources.json`；`build.py`（仅读 `_gap_decide` 一带，未改动）。
- 合规声明：本次工作**未改动** `Van-ADBlock.sgmodule`、`build.py`、`check.py`、场景配置文件、任何 `sources/` 或 `scripts/` 文件；未向 Van 发消息；未推仓库。全部产出为新文件（见 §6）。

## 1. 五项汇总

### 1.1 域名层重构（→ `reference/base-ad-domains-v2.txt`）

| 计数 | 条数 |
|---|---|
| 当前模块 DOMAIN / DOMAIN-SUFFIX 行 | 1,902（DOMAIN 453＋DOMAIN-SUFFIX 1,449） |
| 保留 | 1,472 |
| 删除 | 430（404 条被更宽后缀覆盖的冗余行＋26 条与同值后缀行重复的 DOMAIN 行折叠；零覆盖损失） |
| 新增 | 617（anti-AD × AWAvenue 交叉验证 328＋anti-AD 仅有 287＋自有配置 2） |
| v2 域名层总计 | 2,089（净 +187） |
| 候选中被拒 | 530（理由见 `reference/base-ad-domains-v2-rejected.tsv`） |

方法（§7.3 语义去重＋§8.7 规模控制）：anti-AD 在 Sources.json 所 pin commit `593d3d7ac36a5c386b24d4f3b88ca0598dc25b52` 下的 `anti-ad-surge.txt`（102,453 条，全 DOMAIN-SUFFIX，头部 `#VER=20261208140942`，SHA256 `263423a0abded3380c5abb0942021e6e065dc48d48b302081888c6765b2604b4`，git blob SHA `974cccffa50332bf38ade696dbb239f78d4d2709`，获取日期 2026-12-10）。其中未被模块覆盖 101,419 条，**未整库并入**；仅注册域在 `build.py` 的 `GAPFILL_ALLOW_REGDOMS` 白名单（154 个注册域：Van 的 11 个 App＋通用广告 SDK）内的 608 条进入复核，其余 100,811 条未进入本次重构（不代表无广告属性，仅代表与 11 个 App 及通用广告 SDK 无关或未经复核）。

AWAvenue 差集对照（`reference/AWAvenue.list`，SHA256 `6d280dbbb091b4f91ec2dcd8cc7645e187b9fbe7ef0307aaf927a570e56e363e`，977 个去重域名）：未被模块覆盖 561 条；其中 471 条 anti-AD 精确包含、80 条 anti-AD 后缀覆盖，合计 551 条交叉验证通过，进入复核，最终保留 328 条；剩余 10 条见缺口清单。

AWAvenue 缺口清单（10 条，仅 1 条并入，其余 9 条只列缺口、不并入）：`a0.app.xiaomi.com`、`api.statsig.com`、`c.evidon.com`、`log-upload.mihoyo.com`、`metrics.icloud.com`、`mobilelog.kugou.com`、`pkoplink.com`、`tagtic.cn`、`tracker.ai.xiaomi.com`、`update.avlyun.sec.miui.com`。其中 `metrics.icloud.com` 经自有配置（`-Mac.conf` §2，phase 1 §5 已决定迁移）独立验证后并入 v2 文件 D 节（连同 `metrics-config.icloud.com`，共 2 行，DOMAIN, REJECT）；其余 9 条无 MIT/公开来源交叉验证，不并入。

被拒 530 条的主要理由（前五）：已修剪 App 专属域 94、通用对象存储桶 61、Adobe 营销自动化 36、百度功能域 33、营销落地页 24。关键判断（已逐组复核）：`detail.taobao.com`（商品页）排除；`checkip.amazonaws.com`、通用 `execute-api`/`elb`/`oss-*` 桶、崩溃上报（Bugly/Sentry/`crash.*`）、推送通道、P2P 传输、营销自动化落地页农场（Adobe `lp.*`/`data.email.*`）与全部已修剪 App 广告域排除。**未使用名称子串匹配筛选**：曾试行的 "ad-signal" 子串过滤会误删已知广告域名（`imasdk.googleapis.com`、`alitui.weibo.com`、新浪广告交易 `sax*.sina.com.cn`、腾讯分析 `tajs`/`tcss`、`51y5.net`、`sigmob.com`、`metrika.yandex.ru`），已废弃；本次选择依据是 anti-AD 收录＋注册域相关性＋功能域排除。

保留的 1,472 行中非 REJECT 动作共 5 条，原样保留：`DOMAIN-SUFFIX,uve.weibo.com,DIRECT`；`DOMAIN,ad.12306.cn,DIRECT`；`DOMAIN,dorangesource.alicdn.com,DIRECT`；`DOMAIN,app.tubemaxapp.com,PROXY`；`DOMAIN,bsbsb.top,PROXY`。

### 1.2 开屏专项筛选（→ `Audit/phase4-splash-proposals.md`）

按 osuphi 筛选方法论（精确开屏端点、保护正常请求），以 fmz200/wool_scripts（pin commit `3e778e676b8850862f4dd6501f0931e2ab3dc5b5`，`blockAds.srmodule` SHA256 `e1bea58c7ff25f27cca86425427609dbac89dad3c4a41293d0b5df98d222e728`）与 osuphi/StartupAds（pin commit `85ce016b6ad54663018efe1b54b7bd66c93808ca`，164 条规则）为源，逐 App 筛选 11 个 App。

**核心结论：净新增提案仅 2 条（均为微博 Rule）**，其余 App 均为已覆盖或源库无规则——当前模块的开屏规则本就大量源自 adultramax 对 fmz200 的吸收，差集复核证实了这一点：

| App | 结论 |
|---|---|
| 微博 | 新增 2 条提案：W-1 `URL-REGEX,api.weibo.cn/2/(push/active\|client/addlog_batch\|ad/preload),REJECT-DROP`（须验证 push/active 副作用）；W-2 `DOMAIN,bootpreload.uve.weibo.com,REJECT`（须排在 `DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 之前） |
| 淘宝/京东/拼多多/小红书/美团/闲鱼/滴滴 | 0 新增（fmz200/osuphi 开屏规则已全部等效覆盖） |
| 抖音/携程 | 0 新增（两源库均无规则；抖音开屏缺口待抓包自研，携程开屏靠 CtripAdBlock 来源未在本阶段核查） |
| 油管 | 不适用（无传统开屏广告） |

另记录：待验证 3 项（网易 `support.you.163.com` 启动媒体接口、滴滴 6 条 IP-CIDR、抖音/携程开屏缺口）；构建期清理 4 组（京东 `routerAppSplash` 完全重复 2 条、拼多多与滴滴同一端点 `- reject` / `- reject-200` 并存、闲鱼 `splash.ads` 近重复 2 条）；§5.4 的 9 条已修剪 App 专属域列入待 P1 决定清单（优酷 ×3、爱奇艺 ×3、喜马拉雅 ×2、`stats.chinaz.com`），**未悄悄加回**。

### 1.3 滴滴独立重写（→ `Audit/phase4-didi-rewrite.md`）

范本 `sources/DiDiClean.sgmodule`（iab0x00，转自@怎么肥事、@可莉；无许可证、作者禁转，仅参考）。实际贡献核查：

| 段 | 范本条数 | 已并入模块 | 备注 |
|---|---|---|---|
| [Rule] | 4 | 1（`gwp.xiaojukeji.com`） | `hd.xiaojukeji.com` 未以 Rule 并入（URL 层已覆盖）；2 条 AND（IP-ASN＋DST-PORT）未并入（`DST-PORT` 为非标准写法，见 compat.md §5.6） |
| [Body Rewrite] | 5 | 5（逐字） | jq 在 Shadowrocket 下无官方确认，可能不生效 → 重写为 JS |
| [URL Rewrite] | 9 | 3（等效） | 6 条缺失 → 提案 U-1～U-6 |
| [Map Local] | 0 | 0 | 模块 18 条均来自 adultramax/fmz200 |
| [Script] | 0 | 0 | 模块滴滴 Script 为 0 条 |
| [MITM] | 14 | 7（域名） | IP 段 7 项不并入（无法作 SNI 匹配；腾讯云共享段） |

重写方案：① 全新编写的 JS（`scripts/didi/didiAds.js` 提案，MIT），实现 5 组 jq 变换＋fmz200 独有的 `/common/v5` 小程序过滤，结构与任一来源均不同；② 6 条 URL Rewrite 提案（U-1～U-6，模块写法 `- reject-dict`），其中 U-3～U-6（货运网关、首页快/慢配、动态配置）须抓包验证；③ [Rule] 不新增（`hd` 不补域名级拦截，AND 不补回）；④ 5 条 jq 待 JS 验证生效后再删（先立后破）；⑤ kelee.one 那条 Map Local 不在方案内（另有人处理）。行为溯源：fmz200 `Scripts/didi/didiAds.js`（2024-08-20）用 JS 实现了相同的 5 组变换，证明其为 App 可观测行为而非一家独有表达；两处分歧（导航保留清单 3 项 vs 4 项含 `carmate`；钱包 bottom_items「天天神券」vs「出行里程」）须 Van 定。

### 1.4 HTTPDNS 单独立项审计（→ `Audit/phase4-httpdns-audit.md`）

`reference/BlockHttpDNS.list` 63 条逐条审计（build.log：total=63、covered=4、added=54、skipped=5）：

| 结论 | 条数 |
|---|---|
| 保留 | 57（IP-CIDR 41＋域名/后缀 16） |
| 不并入（保持跳过） | 5（网易 ×4：`httpdns.music.163.com`、`httpdns.n.netease.com`、`lofter.httpdns.c.163.com`、`music.httpdns.c.163.com`；OPPO 推送 ×1：`httpdns.push.oppomobile.com`；均由 `DROP_REGDOMS` 跳过） |
| 待验证（保留现状） | 1（`httpdns.calorietech.com`，归属未核实） |

另：审计中发现列表外的 2 条 HTTPDNS 主机（`httpdns.ocloud.oppomobile.com`、`httpdns.bcelive.com`），结论均为待验证、不并入。维护方法已写入文档 §4：上游 blackmatrix7 已归档停更，须从官方 HTTPDNS 文档＋抓包另找活源；每季度复核一次（域名重解析、IP 归属＋443 探测）；IP 轮换即剔除/替换；新增端点先待验证；全部 IP-CIDR 行保留 `no-resolve` 后缀。

**未解决差异 1 条**：build.log 记 covered=4，按当前 `reference/adultramax.module` 独立复核为 5 条候选（`dns.jd.com`、`httpdns.alicdn.com`、`httpdns.baidubce.com`、`180.76.76.200/32`、`203.107.1.0/24`，覆盖规则均逐字存在）。差 1 条，可能源于参考文件在 v1 构建后有更新；须 P5 构建复跑仲裁。逐条保留结论不受影响。

### 1.5 隐私过滤分类（→ `Audit/phase4-privacy-classification.md`）

模块 [Rule] 段命中 `metrics|analytics|log|tracking|trace|telemetry` 子串的 86 条规则逐条分类：

| 分类 | 条数 |
|---|---|
| 广告追踪 | 56 |
| 崩溃报告 | 5 |
| 安全风控 | 1 |
| 登录认证 | 1（`apd-pcdnwxlogin.teg.tencent-cloud.net`，微信登录 PCDN） |
| 正常功能配置 | 6（Apple 遥测 2＋误伤功能域 4） |
| 实验分组 | 0 |
| 待验证 | 17 |

建议：**保留 62 条、删除 8 条、待验证（保留现状）16 条**。删除的 8 条＝4 条误伤功能域（`py/py2/gu.qlogo.cn` QQ 头像 CDN、`catalog.video.msn.com` MSN 视频目录接口；"log" 只是域名子串）＋4 条重复行（`DOMAIN,mobads-logs.baidu.com`、`DOMAIN,log-api.pangolin-sdk-toutiao(-b).com` ×2、`DOMAIN,trace.qq.com`，均被同名后缀/关键词行完全覆盖，去重后覆盖不变）。集群：友盟 13 条、字节 10 条、百度 7 条、暴风 5 条。待验证 16 条清单与核实路径见该文档 §4.4。

## 2. 许可证口径说明

- **MIT（可原样并入）**：anti-AD（唯一域名层来源）、自有配置（`-Mac.conf` 迁移的 2 条 icloud 域名）、本次独立重写的全部内容（滴滴 JS、URL Rewrite 提案、微博 Rule 提案的事实性内容）。
- **GPL-3.0（仅参考，不得原样并入）**：AWAvenue（差集对照；其缺口域名每条须独立验证，本次仅 `metrics.icloud.com` 经自有配置验证后并入）、fmz200/wool_scripts（开屏筛选源；提案须抓包验证后用自有表述实施）、osuphi/StartupAds（方法论与规则对照）。
- **GPL-2.0（仅参考）**：blackmatrix7 系（BlockHttpDNS.list、AdvertisingLite.list）。
- **无许可证＋作者禁转（仅参考思路，独立重写）**：iab0x00/DiDiClean（本次重写未复制其代码与规则文本；URL Rewrite 按模块写法重写，JSON 改写以 JS 全新编写）。
- **LOWERTOP（无许可证）**：CtripAdBlock 等来源未在本阶段并入新内容。
- YouTube 音乐后台播放：冻结，未触碰（research/video.md 与 Van 实测一致：服务端 gating，无解）。

## 3. 计数总览

| 项 | 数 |
|---|---|
| v2 域名层总计 | 2,089 行（保留 1,472＋新增 617） |
| 域名层删除 | 430 行（零覆盖损失） |
| 开屏净新增提案 | 2 条（微博 Rule） |
| 滴滴重写提案 | 1 个 JS 脚本＋6 条 URL Rewrite（U-1～U-6） |
| HTTPDNS 保留 | 57 / 63 条 |
| 隐私分类保留 | 62 / 86 条；建议删除 8 条；待验证 16 条 |

## 4. 未解决项

1. HTTPDNS covered 4 vs 5 的 1 条差异（§1.4），须 P5 构建复跑仲裁。
2. HTTPDNS 待验证 3 条：`httpdns.calorietech.com`、`httpdns.ocloud.oppomobile.com`、`httpdns.bcelive.com`。
3. 隐私待验证 16 条（清单见 phase4-privacy-classification.md §4.4），须厂商文档或抓包核实。
4. 开屏待验证 3 项：网易启动媒体接口、滴滴 6 条 IP-CIDR、抖音/携程开屏端点缺口（须抓包自研）。
5. 构建期清理 4 组重复/动作不一致行（京东/拼多多/滴滴/闲鱼），P5 构建时统一。
6. 滴滴 5 条 jq Body Rewrite 行在 JS 验证生效前不得删除（先立后破）；`/common/v5` 宿主域名待抓包确认。
7. AWAvenue 缺口剩余 9 条（无独立验证，不并入；若将来有 MIT/公开来源佐证可复议）。
8. anti-AD 未进入复核的 100,811 条（与 11 个 App 及通用广告 SDK 无关或未经复核；§8.7 规模控制，不整库并入）。
9. 携程开屏规则来源 CtripAdBlock（LOWERTOP）未在本阶段审计。

## 5. 需 Van 定的事

1. **滴滴导航是否保留 `carmate`**（车主服务入口）：fmz200 留 3 项，DiDiClean 留 4 项；提案暂按 3 项（Van 为乘客身份）。
2. **滴滴钱包卡 bottom_items 保留清单**：fmz200「省钱套餐＋天天神券」vs DiDiClean「省钱套餐＋出行里程」；提案取并集 3 项（少删多留）。
3. **滴滴 `/common/v5` 小程序过滤是否纳入**：仅 fmz200 有，宿主域名待抓包确认。
4. **滴滴 U-3～U-6（货运网关、首页快/慢配、动态配置）是否采纳**：须抓包验证返回 `{}` 后功能正常，否则放弃。
5. **微博 W-1 是否采纳**：其正则同时覆盖 `push/active` 与 `client/addlog_batch`，须确认拦截后推送不受影响，否则拆分为仅 `ad/preload`。
6. **§5.4 的 9 条已修剪 App 专属域（优酷/爱奇艺/喜马拉雅＋stats.chinaz.com）是否补回**：取决于 P1 是否覆盖这三家 App。
7. **隐私分类中 Apple 遥测 2 条（`metrics.apple.com`、`securemetrics.apple.com`）的保留**：本次建议保留（非广告、拦截不影响功能）；若 Van 倾向放行 Apple 遥测，改为删除。
8. **隐私误伤 4 条（QQ 头像 CDN ×3、MSN 视频目录 ×1）的删除**：建议删除以恢复功能，P5 实施时确认。

## 6. 交付物清单（全部新文件，未改动任何生成物）

| 文件 | 内容 |
|---|---|
| `reference/base-ad-domains-v2.txt` | v2 域名层基线：2,089 条规则行（保留 1,472＋新增 617），分 A/B/C/D 四节注明来源与许可证口径；文末附 AWAvenue 缺口清单（9 条未并入） |
| `reference/base-ad-domains-v2-rejected.tsv` | 被拒 530 条候选（域名＋理由），供 P5 复核 |
| `Audit/phase4-splash-proposals.md` | 11 个 App 开屏筛选提案（净新增 2 条）＋待验证 3 项＋构建期清理 4 组＋P1 决定清单 9 条 |
| `Audit/phase4-didi-rewrite.md` | DiDiClean 实际贡献清单＋独立重写（JS 脚本提案＋6 条 URL Rewrite 提案＋每条改写依据） |
| `Audit/phase4-httpdns-audit.md` | BlockHttpDNS.list 63 条逐条审计＋维护方法 |
| `Audit/phase4-privacy-classification.md` | 86 条隐私类规则逐条分类＋保留/删除建议 |
| `Audit/phase4-base-reconstruction.md` | 本总报告 |
