# Phase 4 隐私过滤分类

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第四阶段第 5 项（只出方案与输入文件，不改生成物）
- 审计对象：模块 [Rule] 段中命中 `metrics|analytics|log|tracking|trace|telemetry` 子串的全部 86 条规则（均为 REJECT 动作）
- 方法：逐条按主机名与厂商知识分类；**关键字命中 ≠ 日志功能**——"log" 子串会误伤 `qlogo.cn`（QQ 头像 CDN）与 `catalog.video.msn.com`（视频目录接口）等非日志端点，已逐条排除。分类标准见 §1。
- 总原则：不得把 metrics/analytics/log/tracking 类域名无条件屏蔽；无法区分的标「待验证」，不猜。

## 1. 分类标准

| 分类 | 定义 | 默认建议 |
|---|---|---|
| 正常功能配置 | 端点承载 App 正常功能（头像/图片 CDN、目录接口等），或厂商第一方遥测/诊断（拦截不影响功能） | 误伤功能域→删除；厂商遥测→保留 |
| 实验分组 | 端点用于 A/B 测试分组下发（abtest / experiment / 分组配置） | 保留（拦截不影响功能，分组失效只影响实验） |
| 崩溃报告 | 端点用于崩溃/错误上报（errlog / crash / Firebase 诊断） | 保留（拦截不影响功能，属标准隐私保护） |
| 安全风控 | 端点用于反作弊/风控/安全遥测（TPS / 安全上报） | 保留（拦截不影响正常功能） |
| 登录认证 | 端点用于登录/鉴权流程（wxlogin / 登录） | 保留＋观察（若登录异常，排查时先放行此条） |
| 广告追踪 | 端点用于广告归因、行为统计、第三方分析 SDK（友盟/穿山甲/百度统计/Google Analytics 等） | 保留 |
| 待验证 | 归属或用途无法从公开资料确认，无法单一定性 | 保留现状，待核实后复议；不猜、不删 |

注：六类中没有纯「遥测/诊断」桶，第一方厂商遥测（Apple metrics）归入「正常功能配置」并注明「厂商遥测」。本次 86 条中**实验分组为 0 条**（命中列表里没有明确的 abtest/experiment 端点；`abtest-ch.snssdk.com` 等实验域不在命中列表内，因其不含六个关键词）。

## 2. 分类统计

| 分类 | 条数 | 保留 | 删除 | 待验证（保留现状） |
|---|---|---|---|---|
| 广告追踪 | 56 | 53 | 3（重复行去重） | 0 |
| 崩溃报告 | 5 | 5 | 0 | 0 |
| 安全风控 | 1 | 1 | 0 | 0 |
| 登录认证 | 1 | 1 | 0 | 0 |
| 正常功能配置 | 6 | 2（Apple 遥测） | 4（误伤功能域） | 0 |
| 实验分组 | 0 | 0 | 0 | 0 |
| 待验证 | 17 | 0 | 1（重复行去重） | 16 |
| 合计 | 86 | 62 | 8 | 16 |

按建议汇总：**保留 62 条、删除 8 条、待验证（保留现状）16 条**。删除的 8 条中 4 条为误伤功能域（恢复 QQ 头像与 MSN 视频目录），4 条为重复行（去重，覆盖不变）。

## 3. 逐条分类

| 规则 | 分类 | 建议 | 理由 |
|---|---|---|---|

| `DOMAIN-SUFFIX,adlog-ztjy.szy.cn,REJECT` | 广告追踪 | 保留 | 广告日志端点（adlog）。 |
| `DOMAIN-SUFFIX,xlog.snssdk.com,REJECT` | 广告追踪 | 保留 | 字节跳动应用行为日志（xlog），含广告归因。 |
| `DOMAIN-SUFFIX,xlog-va.byteoversea.com,REJECT` | 广告追踪 | 保留 | 字节海外版应用行为日志，同上。 |
| `DOMAIN-SUFFIX,www.google-analytics.com,REJECT` | 广告追踪 | 保留 | Google Analytics。 |
| `DOMAIN-SUFFIX,wmlog.meituan.com,REJECT` | 广告追踪 | 保留 | 美团行为日志（wmlog）。 |
| `DOMAIN-SUFFIX,unilog.wostore.cn,REJECT` | 待验证 | 保留现状 | 沃商店统一日志（unilog），厂商与用途未核实：可能是统计，也可能是功能日志。 |
| `DOMAIN-SUFFIX,ulog.imap.baidu.com,REJECT` | 广告追踪 | 保留 | 百度应用日志（ulog）。 |
| `DOMAIN-SUFFIX,slog.sina.com.cn,REJECT` | 广告追踪 | 保留 | 新浪日志（slog）。 |
| `DOMAIN-SUFFIX,slog.sina.cn,REJECT` | 广告追踪 | 保留 | 新浪日志，同上。 |
| `DOMAIN-SUFFIX,rplog.baidu.com,REJECT` | 广告追踪 | 保留 | 百度日志（rplog）。 |
| `DOMAIN-SUFFIX,qmlog.cn,REJECT` | 待验证 | 保留现状 | qmlog.cn 归属与用途未核实。 |
| `DOMAIN-SUFFIX,py2.qlogo.cn,REJECT` | 正常功能配置 | 删除 | 误伤：QQ 头像 CDN（qlogo），"log" 只是域名子串，并非日志端点。REJECT 会导致 QQ 头像加载失败。 |
| `DOMAIN-SUFFIX,py.qlogo.cn,REJECT` | 正常功能配置 | 删除 | 误伤：QQ 头像 CDN，同上。 |
| `DOMAIN-SUFFIX,pvlog.moviebox.baofeng.net,REJECT` | 广告追踪 | 保留 | 暴风影音行为日志（pvlog）。 |
| `DOMAIN-SUFFIX,nlog.baidu.com,REJECT` | 广告追踪 | 保留 | 百度日志（nlog）。 |
| `DOMAIN-SUFFIX,nclog.pad.baofeng.net,REJECT` | 广告追踪 | 保留 | 暴风日志（nclog）。 |
| `DOMAIN-SUFFIX,nclog.mars.baofeng.net,REJECT` | 广告追踪 | 保留 | 暴风日志，同上。 |
| `DOMAIN-SUFFIX,mobads-logs.baidu.com,REJECT` | 广告追踪 | 保留 | 百度移动广告日志（mobads-logs）。注意与 DOMAIN 行重复，见 §3。 |
| `DOMAIN-SUFFIX,metrics.cnn.com,REJECT` | 广告追踪 | 保留 | CNN 统计（metrics）。 |
| `DOMAIN-SUFFIX,logonext.tv.kuyun.com,REJECT` | 广告追踪 | 保留 | 酷云 TV 大数据日志（logonext）。 |
| `DOMAIN-SUFFIX,logger.adthrive.com,REJECT` | 广告追踪 | 保留 | AdThrive 广告日志。 |
| `DOMAIN-SUFFIX,log2.air.yoyi.com.cn,REJECT` | 广告追踪 | 保留 | 易传媒（Yoyi）广告日志。 |
| `DOMAIN-SUFFIX,log.cs.pp.cn,REJECT` | 待验证 | 保留现状 | PP 助手日志？归属未核实。 |
| `DOMAIN-SUFFIX,log.aliyuncs.com,REJECT` | 待验证 | 保留现状 | 阿里云日志服务 SLS 通用端点：任意应用的后端日志上传都可能走这里，无法确认是否只承载广告/统计。误伤面未知，先保留现状。 |
| `DOMAIN-SUFFIX,listlog.baofeng.net,REJECT` | 广告追踪 | 保留 | 暴风日志（listlog）。 |
| `DOMAIN-SUFFIX,kissmetrics.com,REJECT` | 广告追踪 | 保留 | Kissmetrics 第三方分析。 |
| `DOMAIN-SUFFIX,gu.qlogo.cn,REJECT` | 正常功能配置 | 删除 | 误伤：QQ 头像 CDN（qlogo），同 py.qlogo.cn。 |
| `DOMAIN-SUFFIX,google-analytics.com,REJECT` | 广告追踪 | 保留 | Google Analytics。 |
| `DOMAIN-SUFFIX,extlog.snssdk.com,REJECT` | 广告追踪 | 保留 | 字节扩展日志（extlog）。 |
| `DOMAIN-SUFFIX,clicklog.moviebox.baofeng.net,REJECT` | 广告追踪 | 保留 | 暴风点击日志（clicklog）。 |
| `DOMAIN-SUFFIX,catalog.video.msn.com,REJECT` | 正常功能配置 | 删除 | 误伤：MSN 视频目录接口（catalog），"log" 只是子串，并非日志端点。REJECT 会导致 MSN 视频目录加载失败。 |
| `DOMAIN-SUFFIX,bglog.bitauto.com,REJECT` | 广告追踪 | 保留 | 易车行为日志（bglog）。 |
| `DOMAIN-SUFFIX,analytics.query.yahoo.com,REJECT` | 广告追踪 | 保留 | Yahoo 分析。 |
| `DOMAIN-SUFFIX,analytics.meituan.net,REJECT` | 广告追踪 | 保留 | 美团分析。 |
| `DOMAIN-SUFFIX,alexametrics.com,REJECT` | 广告追踪 | 保留 | Alexa 统计（alexametrics）。 |
| `DOMAIN-SUFFIX,aeventlog.beacon.qq.com,REJECT` | 待验证 | 保留现状 | 腾讯 Beacon 事件日志：监控＋崩溃＋行为混合平台，无法单一定性为广告追踪或崩溃报告。 |
| `DOMAIN-SUFFIX,adlog.flurry.com,REJECT` | 广告追踪 | 保留 | Flurry 广告日志。 |
| `DOMAIN-KEYWORD,news-log.51y5.net,REJECT` | 待验证 | 保留现状 | 51y5.net 归属与用途未核实（疑似小众 SDK），news-log 是否为广告日志无法确认。 |
| `DOMAIN-KEYWORD,login.push.51y5.net,REJECT` | 待验证 | 保留现状 | 含 login 关键字，但 51y5.net 归属未核实，无法确认为登录认证。 |
| `DOMAIN-KEYWORD,log-dmp.suishenyun.cn,REJECT` | 广告追踪 | 保留 | DMP（数据管理平台）日志：广告人群数据用途明确。 |
| `DOMAIN-KEYWORD,log-api.pangolin-sdk-toutiao.com,REJECT` | 广告追踪 | 保留 | 穿山甲广告 SDK 日志接口（log-api）。注意与 DOMAIN 行重复，见 §3。 |
| `DOMAIN-KEYWORD,log-api.pangolin-sdk-toutiao-b.com,REJECT` | 广告追踪 | 保留 | 穿山甲广告 SDK 日志接口（备用域），同上。 |
| `DOMAIN-KEYWORD,applogapi.autohome.com,REJECT` | 广告追踪 | 保留 | 汽车之家应用日志（applogapi）。 |
| `DOMAIN,ulogs.umeng.com,REJECT` | 广告追踪 | 保留 | 友盟统计（ulogs）。 |
| `DOMAIN,toblog.ctobsnssdk.com,REJECT` | 待验证 | 保留现状 | 字节 toB SDK 日志（toblog），toB 侧用途未核实：可能是统计，也可能是功能日志。 |
| `DOMAIN,securemetrics.apple.com,REJECT` | 正常功能配置 | 保留 | Apple 第一方遥测/诊断（securemetrics）。非广告；拦截不影响核心功能，保留。 |
| `DOMAIN,o2o-ad-log-gateway.alibaba.com,REJECT` | 广告追踪 | 保留 | 阿里 O2O 广告日志网关（ad-log-gateway）。 |
| `DOMAIN,mobads-logs.baidu.com,REJECT` | 广告追踪 | 删除 | 与 DOMAIN-SUFFIX,mobads-logs.baidu.com 完全重复（后缀行已覆盖该主机），去重删除本行，覆盖不变。 |
| `DOMAIN,metrics.apple.com,REJECT` | 正常功能配置 | 保留 | Apple 第一方遥测/诊断（metrics）。非广告；拦截不影响核心功能，保留。 |
| `DOMAIN,log.ycapp.yiche.com,REJECT` | 广告追踪 | 保留 | 易车应用日志。 |
| `DOMAIN,h.trace.qq.com,REJECT` | 待验证 | 保留现状 | 腾讯 trace 端点：追踪与安全风控混合，无法单一定性。 |
| `DOMAIN,errlog.umeng.com,REJECT` | 崩溃报告 | 保留 | 友盟崩溃日志（errlog）。拦截崩溃上报不影响 App 功能，属标准隐私保护。 |
| `DOMAIN,applog.zijieapi.com,REJECT` | 广告追踪 | 保留 | 字节应用日志（applog）。 |
| `DOMAIN,apd-pcdnwxlogin.teg.tencent-cloud.net,REJECT` | 登录认证 | 保留 | 微信登录 PCDN 端点（wxlogin）。拦截不影响已登录会话；若微信首次登录资源加载异常，排查时先放行此条。 |
| `DOMAIN,analytics.tuhu.com,REJECT` | 广告追踪 | 保留 | 途虎分析。 |
| `DOMAIN,log3-applog.fqnovel.com,REJECT` | 广告追踪 | 保留 | 番茄小说应用日志（log3-applog）。 |
| `DOMAIN,log5-applog.fqnovel.com,REJECT` | 广告追踪 | 保留 | 番茄小说应用日志（log5-applog）。 |
| `DOMAIN,rtlog3-applog.fqnovel.com,REJECT` | 广告追踪 | 保留 | 番茄小说实时应用日志（rtlog3-applog）。 |
| `DOMAIN,rtlog5-applog.fqnovel.com,REJECT` | 广告追踪 | 保留 | 番茄小说实时应用日志（rtlog5-applog）。 |
| `URL-REGEX,"^http:\/\/log\.stat\.kugou\.com\/mobile\/ad\.html",REJECT` | 广告追踪 | 保留 | 酷狗统计域下的广告页（/mobile/ad.html），路径已限定为广告页。 |
| `DOMAIN,tpstelemetry.tencent.com,REJECT` | 安全风控 | 保留 | 腾讯 TPS（保护服务）遥测（telemetry）。安全风控类上报，拦截不影响 App 功能。 |
| `DOMAIN-KEYWORD,trace.qq.com,REJECT` | 待验证 | 保留现状 | 腾讯追踪关键字：追踪与安全风控混合，无法单一定性。注意与 DOMAIN 行重复，见 §3。 |
| `DOMAIN-KEYWORD,trace.video.qq.com,REJECT` | 待验证 | 保留现状 | 腾讯视频追踪：广告追踪与安全风控混合，无法单一定性。 |
| `DOMAIN,alog.umeng.com,REJECT` | 广告追踪 | 保留 | 友盟统计（alog）。 |
| `DOMAIN,alogsus.umeng.com,REJECT` | 广告追踪 | 保留 | 友盟统计（alogsus）。 |
| `DOMAIN,alogus.umeng.com,REJECT` | 广告追踪 | 保留 | 友盟统计（alogus）。 |
| `DOMAIN,analytics.s3.amazonaws.com,REJECT` | 待验证 | 保留现状 | S3 托管的分析端点：桶归属不明，无法确认是某 SDK 的统计端点还是业务功能。 |
| `DOMAIN,analyticsengine.s3.amazonaws.com,REJECT` | 待验证 | 保留现状 | 同上（analyticsengine）。 |
| `DOMAIN,cnlogs.umeng.com,REJECT` | 广告追踪 | 保留 | 友盟统计（cnlogs）。 |
| `DOMAIN,cnlogs.umengcloud.com,REJECT` | 广告追踪 | 保留 | 友盟统计（cnlogs，云域）。 |
| `DOMAIN,errlogos.umeng.com,REJECT` | 崩溃报告 | 保留 | 友盟崩溃日志（errlogos）。 |
| `DOMAIN,errnewlog.umeng.com,REJECT` | 崩溃报告 | 保留 | 友盟崩溃日志（errnewlog）。 |
| `DOMAIN,errnewlogos.umeng.com,REJECT` | 崩溃报告 | 保留 | 友盟崩溃日志（errnewlogos）。 |
| `DOMAIN,fclog.baidu.com,REJECT` | 广告追踪 | 保留 | 百度日志（fclog）。 |
| `DOMAIN,firebaselogging-pa.googleapis.com,REJECT` | 崩溃报告 | 保留 | Firebase 诊断/崩溃日志（firebaselogging-pa）。拦截不影响 App 功能。 |
| `DOMAIN,log-api.pangolin-sdk-toutiao-b.com,REJECT` | 广告追踪 | 删除 | 与 DOMAIN-KEYWORD,log-api.pangolin-sdk-toutiao-b.com 完全重复（关键词行已覆盖该主机及子域），去重删除本行。 |
| `DOMAIN,log-api.pangolin-sdk-toutiao.com,REJECT` | 广告追踪 | 删除 | 与 DOMAIN-KEYWORD,log-api.pangolin-sdk-toutiao.com 完全重复，去重删除本行。 |
| `DOMAIN,log.amemv.com,REJECT` | 广告追踪 | 保留 | 字节（抖音）日志（log.amemv.com）。 |
| `DOMAIN,log.fc.yahoo.com,REJECT` | 广告追踪 | 保留 | Yahoo 日志。 |
| `DOMAIN,log.tbs.qq.com,REJECT` | 待验证 | 保留现状 | 腾讯 TBS（浏览服务）日志：功能日志与统计混合，无法单一定性。 |
| `DOMAIN,log.zijieapi.com,REJECT` | 广告追踪 | 保留 | 字节日志（log.zijieapi.com）。 |
| `DOMAIN,plbslog.umeng.com,REJECT` | 待验证 | 保留现状 | 友盟 plbs 日志：plbs 含义未核实（疑似位置 lbs 相关），无法定性。 |
| `DOMAIN,tobapplog.ctobsnssdk.com,REJECT` | 待验证 | 保留现状 | 字节 toB 应用日志（tobapplog），toB 侧用途未核实。 |
| `DOMAIN,trace.qq.com,REJECT` | 待验证 | 删除 | 本身无法单一定性（追踪与安全风控混合）→ 待验证；但本行建议删除的理由与分类无关：它被 `DOMAIN-KEYWORD,trace.qq.com` 完全覆盖，去重删除不改变覆盖。关键词行本身保留现状、待验证。 |
| `DOMAIN,ulogs.umengcloud.com,REJECT` | 广告追踪 | 保留 | 友盟统计（ulogs，云域）。 |
| `DOMAIN,xlog.jd.com,REJECT` | 广告追踪 | 保留 | 京东行为日志（xlog）。 |

## 4. 重点说明

### 4.1 误伤功能域（4 条，建议删除）

- `DOMAIN-SUFFIX,py.qlogo.cn` / `py2.qlogo.cn` / `gu.qlogo.cn`：QQ 头像 CDN。"log" 只是 `qlogo` 的子串，与日志无关。REJECT 会导致 QQ 头像加载失败，属明确误伤，建议删除。
- `DOMAIN-SUFFIX,catalog.video.msn.com`：MSN 视频目录接口。"log" 只是 `catalog` 的子串。REJECT 会导致视频目录加载失败，建议删除。
- 教训：上游列表（adultramax）按关键字批量收录时会产生此类误伤；P5 构建时对关键词型规则应做一次「子串误伤」复核（`qlogo`、`catalog`、`dialog`、`blog` 等含 log 子串的正常词）。

### 4.2 重复行（4 条，建议删除，去重后覆盖不变）

- `DOMAIN,mobads-logs.baidu.com`：被 `DOMAIN-SUFFIX,mobads-logs.baidu.com` 完全覆盖。
- `DOMAIN,log-api.pangolin-sdk-toutiao.com` / `DOMAIN,log-api.pangolin-sdk-toutiao-b.com`：被同名 `DOMAIN-KEYWORD` 行完全覆盖（关键词匹配含子域）。
- `DOMAIN,trace.qq.com`：被 `DOMAIN-KEYWORD,trace.qq.com` 完全覆盖。注意：本行分类为「待验证」，但去重删除的理由与分类无关——关键词行已覆盖它，删本行不改变覆盖；关键词行本身保留现状、待验证。

### 4.3 集群说明（帮助复核，不改变逐条结论）

- **友盟集群（13 条）**：`alog*` ×3、`ulogs*` ×2、`cnlogs*` ×2、`errlog*` ×4、`plbslog` ×1，另 `aaid.umeng.com` 不在命中列表内。统计类（alog/ulogs/cnlogs）→ 广告追踪；崩溃类（errlog/errlogos/errnewlog/errnewlogos）→ 崩溃报告；`plbslog.umeng.com` 含义未核实 → 待验证。
- **字节集群（10 条）**：`xlog.snssdk.com`、`xlog-va.byteoversea.com`、`extlog.snssdk.com`、`applog.zijieapi.com`、`log.zijieapi.com`、`log.amemv.com`、`toblog/tobapplog.ctobsnssdk.com` ×2、`log3/5-applog.fqnovel.com`、`rtlog3/5-applog.fqnovel.com`。应用行为日志 → 广告追踪；toB 侧 2 条 → 待验证。
- **百度集群（7 条）**：`ulog.imap`、`rplog`、`nlog`、`fclog`、`mobads-logs` ×2（含重复行）。应用/广告日志 → 广告追踪。
- **暴风集群（5 条）**：`pvlog/nclog×2/clicklog/listlog.moviebox/nclog.baofeng.net`。行为日志 → 广告追踪。暴风为已修剪 App，但其日志端点保留无功能风险。
- **Apple 遥测（2 条）**：`metrics.apple.com`、`securemetrics.apple.com`。第一方遥测，非广告；拦截不影响核心功能，保留。另：`metrics.icloud.com` / `metrics-config.icloud.com` 不在本次 86 条内（模块中本无此规则），已作为自有配置迁移并入 v2 基线 D 节（见 base-ad-domains-v2.txt）。

### 4.4 待验证清单（16 条保留现状，待核实后复议）

`unilog.wostore.cn`、`qmlog.cn`、`log.cs.pp.cn`、`log.aliyuncs.com`、`aeventlog.beacon.qq.com`、`news-log.51y5.net`、`login.push.51y5.net`、`toblog.ctobsnssdk.com`、`h.trace.qq.com`、`trace.qq.com`（关键词行）、`trace.video.qq.com`、`analytics.s3.amazonaws.com`、`analyticsengine.s3.amazonaws.com`、`log.tbs.qq.com`、`plbslog.umeng.com`、`tobapplog.ctobsnssdk.com`。核实路径：厂商公开文档确认端点用途，或抓包确认该端点在 App 正常功能流程中是否出现；确认是功能/登录类则删除或放行，确认是统计/广告类则改分类为广告追踪并保留。

## 5. 统计

| 项 | 数 |
|---|---|
| 审计条数 | 86（后缀 37＋关键词 6＋域名 42＋URL-REGEX 1） |
| 广告追踪 | 56 |
| 崩溃报告 | 5 |
| 安全风控 | 1 |
| 登录认证 | 1 |
| 正常功能配置 | 6（Apple 遥测 2＋误伤功能域 4） |
| 实验分组 | 0 |
| 待验证 | 17 |
| 建议保留 | 62 |
| 建议删除 | 8（误伤 4＋重复 4） |
| 待验证（保留现状） | 16 |
