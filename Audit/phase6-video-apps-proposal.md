# 第六阶段提案：其他视频 App（腾讯视频 / 爱奇艺 / 优酷）＋ §5.4 九条

- 阶段：第六阶段（worker 4）
- 日期：2026-12-10
- 性质：**只出提案，不改任何生产文件**。本文件写完后，`Van-ADBlock.sgmodule`、`scripts/`、`sources/`、`build.py`、`check.py` 均未动；未跑 `build.py`；未做 git 操作。
- 模块基线：`Van-ADBlock.sgmodule` 4,052 行，分支 `dev/v2-rebuild`，HEAD `1c3b5ee8`。
- 覆盖矩阵现状：`Audit/coverage-matrix.json` 中腾讯视频、爱奇艺、优酷三家状态均为「暂不支持」；本提案不改变该状态，只给实现路线与决策清单。
- 核查方式：只读。上游以浏览器文本抓取方式读取网页与插件原文，未下载、未运行任何上游代码；模块以本地 grep 核查。凡写「未确认」的，都是没有抓包或官方资料佐证、不做推测。

---

## 1. 上游复核（需求层面）

### 1.1 fmz200/wool_scripts

2026-12-10 当日核实（GitHub 仓库页）：

- 许可证：**GPL-3.0**（仓库元数据与 LICENSE 文件一致；HEAD `3e778e676b8850862f4dd6501f0931e2ab3dc5b5`，与 `Audit/Sources.json` 记录的 SHA 一致；412 commits，6,111 stars，345 forks）。
- 性质：聚合仓。README 原文：「本库中部分内容收集于其他开源项目」——单条规则须按条溯源，不能把整仓当成同一作者的同一授权。
- 核心产物：Loon 插件 `Loon/plugin/blockAds.plugin`，插件头标注 2026-11-25、16,498 行、约 730 款 App/小程序（README 写约 538 款，已过时，以插件头为准）。Shadowrocket 无原生模块，README 指引经 Script-Hub 把 QX 重写/分流转换后使用。
- README 另有两条与本项目相关的声明：①「不要在中国大陆的任何平台传播」本项目内容；② FAQ 承认：广告与正常内容混在同一响应里时须解析响应体，而解析的前提是域名可 MITM，「有些域名禁止了 MITM，所以无法去广告」。
- 许可证后果：本项目许可证已定 MIT（Van 2026-12-10 定）。GPL-3.0 是 copyleft 许可证，**其代码不得原样并入 MIT 仓库**。fmz200 只取功能需求（接口、域名、广告位置），实现全部自研；引用时在 `THIRD_PARTY_NOTICES.md` 注明来源与 GPL-3.0，不并入代码。

#### 1.1.1 爱奇艺（fmz200 blockAds.plugin，2026-11-25 版）

- [Rule] 约 40 条域名，含 §5.4 三条（`afp.iqiyi.com`、`api.cupid.iqiyi.com`、`msga.cupid.iqiyi.com`），另有 `DOMAIN-SUFFIX,cupid.iqiyi.com`、`t7z.cupid.iqiyi.com`、`api.cupid.qiyi.com`、`ad.m.iqiyi.com`、`a.ckm.iqiyi.com`、`iqiyim.adtrack.enlightent.cn`；hostname 标注为 `-i.vip.iqiyi.com, *.iqiyi.com`（`-i.vip.iqiyi.com` 为排除项）。
- [Rewrite] 4 条：`act.vip.iqiyi.com/interact/api/v2/show?`（播放页开通会员提示）、`iface2.iqiyi.com/ivos/interact/video/data?`（播放页多余动效）、`iface2.iqiyi.com/video/3.0/v_interface_proxy?`（播放页升级白金会员按钮）、`iface2.iqiyi.com/views_pop/3.0/pop_control?`（青少年弹窗），均为 reject-dict。
- [Script] 共用 `Scripts/cnftp.js`，按接口分 tag：`cards.iqiyi.com` 的 `views_home/3.0/qy_home`、`waterfall/3.0/feed`（首页信息流广告）、`views_plt/3.0/player_tabs_v2`（播放详情页广告）、`views_search/3.0/search`（搜索页列表广告）、`views_category/3.0/category_home`；`iface2.iqiyi.com` 的菜单、通用开关、底部/顶部 tab；`search.video.iqiyi.com/q?`（搜索框填充词）；`(kjp|t7z).cupid.iqiyi.com/mixer?`（**开屏广告**）。即：cupid 系是爱奇艺的广告投放通道，开屏走 cupid mixer。
- 注意：该节 [Rule] 偏激进，同时 REJECT 了 `api.iqiyi.com`、`cm.passport.iqiyi.com`（登录）、`cloudpush.iqiyi.com`（推送）、`paopao.iqiyi.com`（社区）、`store.iqiyi.com`（商城）、`msg.iqiyi.com` 等功能域。**不得照搬**，须逐条抓包核实后再取。

#### 1.1.2 优酷（fmz200 blockAds.plugin，2026-11-25 版）

- [Rule] 活跃条目：`ad.mobile.youku.com`、`adx-core.youku.com`、`adx-open-service.youku.com`、`rhdc-acs.youku.com`、`amdc.m.youku.com`、`apiv4-iyes.youku.com`、`yk-ssp.ad.youku.com`、`ykad-data.youku.com`、`ad.api.3g.youku.com`、`ad.api.3g.tudou.com`、`ad.api.mobile.youku.com`、`gamex.mobile.youku.com`、`p.l/r.l/v.l.youku.com`、`l.ykimg.com`、`p-log.ykimg.com`、`s.p.youku.com`、`tdrec.youku.com`，以及第三方广告 SDK 域（`partner.uc.cn`、`ubixioe.com`、`uczzd.cn`、`ranfenghd.com`、`zconfig.alibabausercontent.com`、`bgg.baidu.com`、`httpdns.alicdn.com`、`adsmind.ugdtimg.com`）。
- [Rule] **已注释停用**（行首 `#`，即当前版不生效）：`c.yes.youku.com`、`das.api.youku.com`、`das.mobile.youku.com`、`iyes.youku.com`、`mc.atm.youku.com`、`push.m.youku.com`、`msg.youku.com`、`stat.youku.com`、`dev-push.m.youku.com`、`sdk.m.youku.com`、`actives.youku.com`、`a-dxk.play.api.3g.youku.com`、`b.smartvideo.youku.com` 等约 20 条。停用原因未在插件内说明，**未确认**（可能是域已死、可能曾误杀、可能被新接口替代）。
- [Rewrite] 仅 1 条活跃：`acs.youku.com/gw/mtop.youku.(pisp.scripts.get|xspace.play.position.preload.query|xspace.poplayer.position.query)` reject-dict（播放页弹窗动图）。**本项目模块 L3333 已有逐字相同的规则**（见 §2）。
- [Script] 共用 `Scripts/cnftp.js`：`acs.youku.com/gw/mtop.youku.columbus.(gateway.new.execute|home.feed|home.query|uc.query|ycp.query)`（首页信息流）、`mtop.youku.haidai.lantern.appconfig.get`（底部 tab）、`mtop.youku.huluwa.dispatcher.youthmode.config2`（青少年模式弹窗）、`mtop.youku.soku.yksearch`（搜索列表）；`push.m.youku.com/collect-api/get_push_interval_config_wx?`（热剧弹窗）；`un-acs.youku.com/gw/mtop.youku.play.ups.appinfo.get`（**开屏广告**）。

#### 1.1.3 腾讯视频（fmz200 blockAds.plugin，2026-11-25 版）

- **无任何活跃规则**。整节（L12364–12376）全部被注释停用，只剩 hostname 标注 `vv.video.qq.com` 与 5 条注释掉的候选规则：`vmind.qqvideo.tc.qq.com` / `defaultts.tc` / `finderpdd.video` 相关 CDN 域名（`apd-vlive.apdcdn.tc.qq.com`、`apd-*.v.smtcdns.com`）reject、`vv.video.qq.com/(diff|get)vmind` reject-dict、`vv.video.qq.com/getvinfo` 的响应体正则改写（剥离 `sppreviewtype` / `spsrt` 参数）。停用原因未在插件内说明，**未确认**。
- 无 [Argument] 开关、无 [Script]。三家之中，腾讯视频的上游支持最弱。

### 1.2 可莉插件中心（hub.kelee.one / luestr/ProxyResource）

依据本项目 `research/kelee.md`（2026-12-10 核查）与当日复核的仓库页（HEAD `b7f70ce6`，CC BY-NC-SA 4.0 徽章）：

- 授权结论不变：**插件本体（.lpx 清单 + kelee.one 托管的 JS/JQ 脚本）处于明确禁止二次修改与公开分发的状态**（站方声明 A：禁止爬取、二次修改、公开分发；声明 C：Loon 专用，不建议其他工具转换）。仓库的 CC BY-NC-SA 4.0 只覆盖配置模板，不得扩大解释到插件本体。**可莉只记需求、全部自研**；不复制、不转换、不订阅、不镜像。
- 需求层面（目录快照口径，2026-11-15 第三方移植仓快照，hub 当日条目数可能已有变化）：
  - 优酷视频去广告（作者：可莉；RuCu6）：「移除开屏广告、视频广告、信息流广告。**其余广告由于请求已加密，故无法移除**。」——即贴片之外的部分广告上游自认无解。
  - 爱奇艺去广告（作者：可莉）：「移除开屏广告、焦点图广告、瀑布流广告、搜索页面广告、移除青少年弹窗，精简底栏和我（的页面）。」
  - 腾讯视频去广告（作者：RuCu6）：「过滤腾讯视频客户端广告，如遇失效，则需要重新安装腾讯视频客户端。由于此插件不再维（护）……」（原文截断，含义为不再维护）。与 fmz200 该节全部停用互相印证：腾讯视频插件侧已停滞。
  - 喜马拉雅去广告（作者：可莉，音乐/音频分类）：「移除开屏广告、播放器广告、各类推荐内容，精简频道和我的页面。」

### 1.3 需求汇总（开屏 / 贴片 / 信息流 / 搜索推广）

「上游宣称」指插件原文声称覆盖，未经本项目真机验证；「已核实」指本项目模块内已有对应行（见 §2）。

| App | 开屏 | 贴片（播放前/中插） | 信息流 | 搜索推广 | 接口 / 域名（已知） |
|---|---|---|---|---|---|
| 腾讯视频 | 上游宣称（可莉）；fmz200 候选规则已停用 | 上游宣称（可莉）；已知候选 `vv.video.qq.com/getvmind`、`getvinfo`（fmz200 注释态） | 未确认（无上游明细） | 未确认（无上游明细） | `vv.video.qq.com`；`vmind.qqvideo.tc.qq.com` 系 CDN 域名（未确认是否仍在用） |
| 爱奇艺 | 上游宣称（可莉、fmz200：`(kjp\|t7z).cupid.iqiyi.com/mixer`） | 上游宣称（可莉「视频广告」未细化；贴片是否经 cupid 下发未确认） | 上游宣称（fmz200：`cards.iqiyi.com` views_home / waterfall feed，JS 改写） | 上游宣称（fmz200：`cards.iqiyi.com/views_search/3.0/search`，JS 改写；`search.video.iqiyi.com/q?` 填充词） | cupid 系（开屏）、`cards.iqiyi.com`、`iface2.iqiyi.com`、`act.vip.iqiyi.com` |
| 优酷 | 上游宣称（可莉、fmz200：`un-acs.youku.com` `mtop.youku.play.ups.appinfo.get`）；模块已有开屏类规则一条（`iyes.youku.com/uts/v*/start`，见 §2） | 上游宣称（可莉「视频广告」；fmz200 未给贴片专用接口，**未确认**贴片走哪条接口） | 上游宣称（fmz200：`acs.youku.com` mtop columbus `home.feed` / `home.query`，JS 改写） | 上游宣称（fmz200：`mtop.youku.soku.yksearch`，JS 改写） | `acs.youku.com`、`un-acs.youku.com`、`push.m.youku.com`、`iyes.youku.com` |
| 喜马拉雅（音频，非视频） | 上游宣称（可莉） | 不适用（音频播放器广告，非视频贴片） | 上游宣称（可莉「各类推荐内容」） | 未确认 | `adse.ximalaya.com`、`xdcs-collector.ximalaya.com`（见 §3） |

---

## 2. 当前模块内与三家相关的已有行核查

模块结构：`[Rule]` L9–2301；`[URL Rewrite]` L2302–3838；`[Script]` L3905–3937；`[MITM]` L4051–4052。**[Script] 段内无腾讯视频 / 爱奇艺 / 优酷 / 喜马拉雅的脚本**（现有脚本只覆盖抖音、油管、淘宝、京东、拼多多、小红书、微博）。

### 2.1 [Rule] 段（6 条）

| 行 | 规则 | 定性 | 说明 |
|---|---|---|---|
| L13 | `DOMAIN-SUFFIX,iyes.youku.com,REJECT` | 广告域 | 优酷广告服务域（iyes = 优酷广告系统）。多家规则库（h2y、Johnshall 现行版）收录；fmz200 现版已注释停用（原因未确认）。模块另有 L2347 的 URL Rewrite 覆盖同一域的开屏接口，两条并存、语义重复但不冲突。 |
| L1207 | `DOMAIN,iqiyim.adtrack.enlightent.cn,REJECT` | 广告 / 追踪域 | 域名含 `adtrack`，第三方广告追踪（enlightent.cn）。fmz200 爱奇艺节亦收录此域。 |
| L1430 | `DOMAIN,youku-acs.m.taobao.com,REJECT` | **未确认** | 名字像是阿里 ACS 网关供优酷使用；是广告网关还是业务网关未确认。fmz200 优酷节无此域。建议抓包核实后再定去留。 |
| L1521 | `DOMAIN,appcfg.v.qq.com,REJECT` | **未确认**（疑似广告配置） | `v.qq.com` 是腾讯视频业务域；`appcfg` 字面为 App 配置下发。可能是下发广告/运营配置的接口，也可能下发正常功能开关。整域 REJECT 有误杀风险。fmz200 无此域。建议抓包看返回内容后再定，不建议无验证保留为整域拒。 |
| L1530 | `DOMAIN,bsrv.qq.com,REJECT` | **未确认** | `bsrv` 全称未确认，疑似腾讯视频业务服务。fmz200 无此域。建议抓包核实。 |
| L1539 | `DOMAIN,commdata.v.qq.com,REJECT` | 疑似统计 / 广告上报 | `commdata` 字面为通用数据上报，`v.qq.com` 腾讯视频域。疑似广告曝光或行为上报，但端点级用途未确认。 |

### 2.2 [URL Rewrite] 段（5 条核心＋喜马拉雅簇）

| 行 | 规则 | 定性 | 说明 |
|---|---|---|---|
| L2347 | `iyes.youku.com/uts/v\d/start - reject-200` | 广告（开屏） | 优酷开屏下发接口。fmz200 现版无此条。 |
| L2808 | `vv.video.qq.com/getvmind? - reject-200` | 广告（贴片相关） | 腾讯视频贴片广告相关接口（vmind）。**注意与上游状态冲突**：fmz200 同款规则当前是注释停用态，本模块为活跃态。停用原因未确认；须真机验证播放是否受影响，若腾讯视频播放异常，优先排查此条。 |
| L3333 | `acs.youku.com/gw/mtop.youku.(pisp.scripts.get\|xspace.play.position.preload.query\|xspace.poplayer.position.query) - reject-dict` | 广告（播放页弹窗 / 广告位） | 与 fmz200 [Rewrite] 优酷节唯一活跃规则逐字相同。 |
| L3481 | `u\d.iqiyipic.com/image/[\w/]+/oad_ - reject` | 广告（图片） | 爱奇艺图片 CDN 上 `oad_` 前缀的广告图。 |
| L3609 | `act.vip.iqiyi.com/interact/api/show.do - reject` | 广告（互动展示） | 与 fmz200 的 `act.vip.iqiyi.com/interact/api/v2/show?` 同系不同路径；本模块的 `show.do` 是否仍在用未确认。 |
| L3460 | `(adse.wsa\|adse\|adbehavior\|xdcs-collector).xima.*.com/.* - reject` | 广告 / 追踪 | 喜马拉雅广告与数据采集域（adultramax 衍生，`reference/adultramax.module:4411` 同款）。覆盖 §5.4 两条喜马拉雅域名，见 §3。MITM 依赖 `*.xima*.*`。 |
| L3423–3438、L3082 | 喜马拉雅界面净化簇（`ting/`、`discovery-feed/`、`api/v*/adRealTime`、`hotWord`、`guideWord`、`collector/xl/v*` 等） | 界面净化 / 广告 | adultramax 衍生。说明喜马拉雅在模块内已有 URL Rewrite 层覆盖，不是零覆盖。 |

### 2.3 [MITM] 段（L4052，相关 host）

- 爱奇艺：`*.iqiyi.com`、` *cupid.iqiyi.com`（覆盖 `api.cupid`、`msga.cupid`、`t7z.cupid` 等全部 cupid 子域）、`intl.iqiyi.com`、`act.vip.iqiyi.com`，以及排除项 `-i.vip.iqiyi.com`（**保留**，疑似 VIP 播放相关，勿删）。
- 优酷：`acs.youku.com`、`iyes.youku.com`、`push.m.youku.com`、`un-acs.youku.com`——与 fmz200 的 hostname 标注完全一致。无 `*.youku.com` 通配。
- 腾讯视频：`vv.video.qq.com`、`splashqqlive.gtimg.com`（开屏图 CDN）、`bla.gtimg.com`（另有 L?? 的 `bla.gtimg.com/qqlive/\d{6}.+?\.png - reject-img`）。无 `*.v.qq.com` 通配。
- 喜马拉雅：`*.xima*.*`、`*.xmcdn.*`（宽泛通配，已覆盖 `adse` / `xdcs-collector`）。

### 2.4 小结：三家在模块内的真实状态

- 不是零覆盖：域名层 6 条、URL Rewrite 层 5 条核心规则、MITM 层 host 已齐，三家的主要广告域与控制接口 host 均已在 MITM 内。缺的是 **[Script] 层的响应改写**（信息流、搜索列表、首页 feed 这类与正常内容混在同一响应的广告，域名层拦不住，必须靠 JS）——这正是覆盖矩阵写「暂不支持」的原因。
- 九条 §5.4 域名在模块内逐字 grep 均为 0 命中（见 §3），但喜马拉雅两条已有 URL Rewrite 等效覆盖（MITM 依赖），其余七条无任何等效覆盖。

---

## 3. §5.4 九条逐条建议

背景：九条来自 `-Mac.conf` §5.4（37 条显式广告域兜底中的未覆盖部分），phase 1 审计定性为「已修剪 App 专属广告域，有意跳过」。另注意：覆盖矩阵备注里的「爱奇艺 38 条 / 优酷 31 条 / 喜马拉雅 24 条」是 phase 4 构建时 `DROP_REGDOMS` 按注册域修剪掉的数量（`build.log`），不是这九条的数量，不要混淆。

### 3.1 优酷 ×3

| 域 | 归属与用途 | 建议 | 理由 |
|---|---|---|---|
| `ad.mobile.youku.com` | 广告域。域名自带 `ad.mobile`；fmz200 现版活跃（L6358）、h2y / Johnshall 现行版收录。 | **补回**（`DOMAIN,ad.mobile.youku.com,REJECT`） | 多家现行规则库一致收录、命名明确、无功能耦合迹象，低风险。 |
| `c.yes.youku.com` | 广告域（多家规则库曾收录为优酷广告域；`yes` 全称未确认）。但 **fmz200 现版已注释停用**，停用原因未确认。 | **暂缓补回**，先抓包确认 | 须先确认当前版优酷 App 是否仍请求此域、返回是否纯广告。若确认仍活跃且纯广告，则补回；若已死域或曾误杀，则永久不补。 |
| `das.api.youku.com` | 广告 / 统计域（多家规则库曾收录；`das` 全称与端点用途未确认）。同样 **fmz200 现版已注释停用**。 | **暂缓补回**，先抓包确认 | 同上。另：`das.mobile.youku.com` 在 fmz200 亦为停用态，可一并核查。 |

### 3.2 爱奇艺 ×3

| 域 | 归属与用途 | 建议 | 理由 |
|---|---|---|---|
| `afp.iqiyi.com` | 广告域。fmz200 现版活跃（L702）、h2y issue #33 的爱奇艺列表收录（另有 `afp.qiyi.com`）。端点级用途未确认。 | **补回**（`DOMAIN,afp.iqiyi.com,REJECT`） | 多家现行规则库一致收录，低风险。 |
| `api.cupid.iqiyi.com` | 广告域。cupid 是爱奇艺广告投放通道（fmz200：`(kjp\|t7z).cupid.iqiyi.com/mixer` 为开屏广告下发；`api.cupid` 同系，fmz200 活跃 L704）。 | **补回**（`DOMAIN,api.cupid.iqiyi.com,REJECT`） | 与开屏链路同系；MITM 已有 `*cupid.iqiyi.com`，DOMAIN 补回不新增 MITM、不冲突。 |
| `msga.cupid.iqiyi.com` | 广告域（`msga` 全称未确认；cupid 同系，fmz200 活跃 L740）。 | **补回**（`DOMAIN,msga.cupid.iqiyi.com,REJECT`） | 同上。注意：10007_auto 对 `t7z.cupid.iqiyi.com` 设了网页版 `$document` 例外，理由是「网页版广告删了客户端没广告，网页就打不开」——那是网页版情形，与 App 侧 DOMAIN REJECT 不直接相关，但提示 cupid 域可能与播放存在耦合，补回后须真机验证播放。 |

### 3.3 喜马拉雅 ×2（音频，不是视频，单独说明）

| 域 | 归属与用途 | 建议 | 理由 |
|---|---|---|---|
| `adse.ximalaya.com` | 广告域。`adse` 字面疑似广告投放引擎（未经官方确认）；h2y 等规则库归类为「喜马拉雅跟踪和广告」；`reference/base-ad-domains-v2-rejected.tsv` 亦有此域（trimmed-app-P1）。 | **不补 [Rule]** | 模块 L3460 的 URL Rewrite 已等效覆盖（MITM 依赖 `*.xima*.*` 已有）。补 DOMAIN 仅省一次 TLS 握手，语义重复。 |
| `xdcs-collector.ximalaya.com` | 追踪 / 统计域。`collector` 字面为数据采集；h2y 等规则库同归类为「喜马拉雅跟踪和广告」。 | **不补 [Rule]** | 同上，L3460 已等效覆盖。 |

补充：喜马拉雅是音频 App，不属于本次视频三家。它的广告/推荐在模块内已有 URL Rewrite 簇覆盖（L3082、L3423–3438、L3460）。是否补两条 DOMAIN、是否做 JS 层，应随音频/隐私决策单独立项，不占用视频 P1 名额。

### 3.4 其他 ×1

| 域 | 归属与用途 | 建议 | 理由 |
|---|---|---|---|
| `stats.chinaz.com` | 第三方网站统计。chinaz = 站长之家（站长工具门户）；`stats.chinaz.com` 是其网站统计服务（网站内嵌的统计 beacon），**不属于三家 App，也不属于视频广告**。 | **不补** | 与视频专项无关，无对应验收场景。如做隐私/统计层，再单独评估是否拦截第三方统计 beacon；不建议塞进视频专项。 |

### 3.5 九条汇总

- 补回：4 条（`ad.mobile.youku.com`、`afp.iqiyi.com`、`api.cupid.iqiyi.com`、`msga.cupid.iqiyi.com`）。
- 暂缓、待抓包确认：2 条（`c.yes.youku.com`、`das.api.youku.com`）。
- 不补：3 条（喜马拉雅 ×2 已有等效覆盖；`stats.chinaz.com` 不属本阶段）。
- 九条全部以 `DOMAIN` 精确匹配补回，不用 `DOMAIN-SUFFIX`（这九个都是叶子域，无需后缀扩展；`cupid.iqiyi.com` 整系另有 MITM 通配覆盖，DOMAIN 层保持精确）。

---

## 4. 每家 App 的最小可行自研路线

通用顺序（任务书 §8.1）：精准 Rule → 精准 URL Rewrite → 简单 JS；只处理控制接口与广告元数据，不碰媒体流；fail-open；每步先抓包、后写规则、再真机验证。

### 4.1 优酷（自研难度：中）

1. **域名层**：先补 §3.1 的 1 条（`ad.mobile.youku.com`）；`c.yes` / `das.api` 待抓包确认后再定。fmz200 的其余活跃域（`adx-core`、`adx-open-service`、`yk-ssp`、`ykad-data`、`ad.api.3g.*` 等）**不一次全补**，先抓包看当前版 App 实际请求哪些，再按需取。
2. **URL Rewrite 层**：已有 `acs.youku.com` poplayer 规则（L3333）与 `iyes.youku.com/uts/start`（L2347）。候选新增（须抓包确认接口仍在用）：`un-acs.youku.com/gw/mtop.youku.play.ups.appinfo.get` reject-dict（开屏）；`push.m.youku.com/collect-api/get_push_interval_config_wx?` reject-dict（热剧弹窗）。
3. **JS 层**（新写 `youku.js`，独立文件、fail-open）：`acs.youku.com/gw/mtop.youku.columbus.(home.feed|home.query)`（首页信息流去广告卡片）、`mtop.youku.soku.yksearch`（搜索列表）、`mtop.youku.haidai.lantern.appconfig.get`（底部 tab）、`mtop.youku.huluwa.dispatcher.youthmode.config2`（青少年弹窗）。fmz200 用的是通用 `cnftp.js` 共享脚本，本项目不照搬，按 App 拆独立脚本。
4. **MITM 增量：无**。`acs / un-acs / push.m / iyes` 四个 host 已有。
5. **QUIC**：优酷是否走 QUIC、MITM 是否有旁路，未确认，抓包时一并确认。

### 4.2 爱奇艺（自研难度：中）

1. **域名层**：先补 §3.2 的 3 条（`afp`、`api.cupid`、`msga.cupid`）。fmz200 其余约 40 条**不照搬**（含 `api.iqiyi.com`、`cm.passport.iqiyi.com` 等功能域），抓包后按需精选。
2. **URL Rewrite 层**：已有 `act.vip.iqiyi.com/interact/api/show.do`（L3609）与 `iqiyipic oad_`（L3481）。候选新增（须抓包确认）：`iface2.iqiyi.com/views_pop/3.0/pop_control?` reject-dict（青少年弹窗）、`iface2.iqiyi.com/video/3.0/v_interface_proxy?`（播放页升级白金会员按钮）、`iface2.iqiyi.com/ivos/interact/video/data?`（播放页多余动效）。
3. **JS 层**（新写 `iqiyi.js`，独立文件、fail-open）：`cards.iqiyi.com` 的 `views_home/3.0/qy_home`、`waterfall/3.0/feed`（首页信息流）、`views_search/3.0/search`（搜索列表）、`views_plt/3.0/player_tabs_v2`（播放详情页）；`iface2.iqiyi.com` 的菜单/开关/tab 清理；`(kjp|t7z).cupid.iqiyi.com/mixer?`（开屏，响应改写而非整域拒——整域已在域名层拒，JS 只作备用，二选一，不叠加）。
4. **MITM 增量：无**。`*.iqiyi.com` + `*cupid.iqiyi.com` 已有；`-i.vip.iqiyi.com` 排除保留。
5. **注意**：爱奇艺贴片（播放前/中插）走哪条接口，上游未给明细，**未确认**；抓包基线必须包含一次完整播放，确认贴片请求域名后再定是否可拦（可莉称优酷「其余广告由于请求已加密」，爱奇艺贴片可能同样受限，须实测）。

### 4.3 腾讯视频（自研难度：高，排最后）

1. **域名层**：不新增。现有三条 `v.qq.com` 系 [Rule]（L1521 `appcfg`、L1530 `bsrv`、L1539 `commdata`）定性均为未确认，先抓包核实去留（见 §2.1），再谈新增。
2. **URL Rewrite 层**：已有 `vv.video.qq.com/getvmind?` reject-200（L2808），但与 fmz200 注释停用态冲突，**须真机验证**。候选（全部未确认，须抓包）：`vv.video.qq.com/(diff|get)vmind` reject-dict、`vv.video.qq.com/getvinfo` 的 `sppreviewtype` / `spsrt` 参数剥离（fmz200 注释态的 body-replace 思路，转写为 Shadowrocket 兼容形式前须先确认参数仍有效）。
3. **JS 层**：无上游现成底本，须完全自研。接口候选只有 fmz200 注释态的 `getvinfo` 与 vmind 相关 CDN 域名（`defaultts.tc` / `vmind.qqvideo.tc` / `finderpdd.video`，是否仍在用未确认）。**必须先抓包，再写 JS**；抓不到可用接口就只做到域名 + URL Rewrite 层为止，不硬编脚本。
4. **MITM 增量：视抓包结果定**。`vv.video.qq.com` 与 `splashqqlive.gtimg.com` 已有；如 `getvinfo` 响应改写需要，无新增；如涉及 `apd-vlive.apdcdn.tc.qq.com` / `apd-*.v.smtcdns.com` 等 CDN 域，须逐个评估后再加（CDN 域常与正常播放共用，勿整域 MITM）。
5. **风险**：可莉腾讯视频插件已不再维护、fmz200 该节全部停用，说明该 App 的净化在上游侧已停滞；投入产出比最低，建议三家中最后做。

### 4.4 喜马拉雅（音频，单独立项，不占视频 P1）

- 现状已有 URL Rewrite 簇（L3082、L3423–3438、L3460）与 MITM `*.xima*.*`，域名层两条不补（见 §3.3）。
- 如 Van 定覆盖：下一步是 JS 层改写 `discovery-feed/` 与 `ting/` 接口（推荐内容清理），以及核查 `collector/xl/v*` 上报是否可整段拒；与视频三家分开排期。

---

## 5. 抓包基线需求（每家 App 通用）

在写任何新 JS 之前，先在 iPhone 上用含 MITM 的 dev 模块抓一次（或由本地 agent 协助），每家 App 各做一遍：

| 场景 | 要记录的请求（域名 + 路径 + 响应体结构） |
|---|---|
| 冷启动开屏 | 开屏下发接口（优酷 `play.ups.appinfo.get`、爱奇艺 cupid `mixer`、腾讯视频未确认） |
| 首页信息流 | feed / home.query / views_home / waterfall 的响应体，标出广告卡片字段 |
| 搜索 | 搜索列表接口（优酷 soku、爱奇艺 views_search、腾讯视频未确认），标出推广字段 |
| 播放页 | 播放详情页、弹窗、升级按钮接口；**完整播放一次**，记录贴片请求域名与时机 |
| 播放器广告 | 贴片是否可拦、是否加密（可莉称优酷部分广告请求已加密，须实测） |
| 专项核查 | §3.1 两条暂缓域（`c.yes`、`das.api`）当前是否仍有流量；§2.1 三条未确认域（`appcfg.v.qq.com`、`bsrv.qq.com`、`commdata.v.qq.com`、`youku-acs.m.taobao.com`）的返回内容是广告还是功能 |

抓包产出：每家一份接口清单（域名、路径、广告字段、是否加密），作为 JS 自研的输入；抓不到的接口不写规则。

## 6. 真机验证清单（每家 App，通过后才算「已实现」）

- [ ] 模块正常加载，MITM 证书正常，无报错。
- [ ] 冷启动无开屏广告（连续 3 次冷启动）。
- [ ] 首页信息流无广告卡片，正常内容不少、不断流。
- [ ] 搜索结果无推广置顶，正常结果完整。
- [ ] 播放页无弹窗、无升级按钮遮挡；完整播放一部非会员视频，记录贴片是否出现（出现即记为已知限制，不谎称已去）。
- [ ] 播放不卡顿、不黑屏、不闪退；暂停/切集/选集正常。
- [ ] 登录、会员状态、观看历史、收藏正常（尤其爱奇艺 `-i.vip.iqiyi.com` 排除未被破坏）。
- [ ] 退出重进、清缓存重进各一次（fmz200 与可莉均提示部分 App 须清缓存或重装才生效）。
- [ ] 争议条专项：腾讯视频 `getvmind` reject-200 开/关对照各播一次；cupid 三域补回后爱奇艺播放对照一次；`c.yes` / `das.api`（如补回）开/关对照一次。
- [ ] 场景切换（在家 / 出门）各验证一次基础功能（NAS、Tailscale 不受影响）。

## 7. 须 Van 先定的事项

1. **是否覆盖这三家 App**：P1 范围决定。§3 的 4 条补回与 2 条暂缓，都以「覆盖」为前提；若不覆盖，九条维持现状，一条都不补。
2. **腾讯视频是否做**：上游支持最弱（可莉停更、fmz200 全节停用），须完全自研 + 抓包先行，投入最大、产出最不确定；建议三家中最后做，或暂不做。
3. **喜马拉雅是否纳入**：它是音频 App，不在视频三家之内；域名层不补已有等效覆盖，JS 层是否做单独立项。
4. **`stats.chinaz.com` 是否纳入隐私层**：不属视频专项；如以后做隐私/统计层再评估。
5. **抓包基线怎么做**：须他在 iPhone 上跑含 MITM 的 dev 模块走一遍 §5 场景并提供请求日志/录屏，或由本地 Mac agent 协助抓包；云端无法代抓。
6. **§2.1 四条未确认 [Rule] 的去留**：`appcfg.v.qq.com`、`bsrv.qq.com`、`commdata.v.qq.com`、`youku-acs.m.taobao.com`——抓包核实前不动；核实后如是功能域则删除，如是纯广告域则保留。

## 8. 未确认清单（本提案未解决，留后续）

- `c.yes.youku.com`、`das.api.youku.com` 在 fmz200 被注释停用的原因；当前版优酷 App 是否仍请求这两域。
- 爱奇艺贴片（播放前/中插）走哪条接口、是否加密；腾讯视频贴片同问。
- `appcfg.v.qq.com`、`bsrv.qq.com`、`commdata.v.qq.com`、`youku-acs.m.taobao.com` 四条的端点级用途。
- 腾讯视频 `getvmind` reject-200（模块 L2808）与 fmz200 停用态冲突的原因；真机播放是否受影响。
- `act.vip.iqiyi.com/interact/api/show.do`（模块 L3609）是否仍在用；fmz200 用的是 `/api/v2/show?`，两者关系未确认。
- 三家 App 当前版是否走 QUIC、MITM 是否有旁路。
- 可莉目录快照为 2026-11-15，hub 当日条目数可能已有变化；腾讯视频插件「不再维护」的完整原文未读到（快照截断）。

## 9. 来源

- fmz200/wool_scripts：GitHub 仓库页（2026-12-10 读，GPL-3.0，HEAD `3e778e67`）；`Loon/plugin/blockAds.plugin` 原文（2026-11-25，16,498 行）：爱奇艺 [Rule] L672–766、[Rewrite] L8282–8301、[Script] L14870–14943；优酷 [Rule] L6306–6440、[Rewrite] L14070–14079、[Script] L16206–16240；腾讯视频 [Rewrite] L12364–12376（全节注释态）。
- 可莉：`research/kelee.md`（2026-12-10 核查，275 条目录快照 2026-11-15）；luestr/ProxyResource 仓库页（2026-12-10 复核，HEAD `b7f70ce6`，CC BY-NC-SA 4.0 仅覆盖配置模板）。
- 模块：`Van-ADBlock.sgmodule`（4,052 行，HEAD `1c3b5ee8`）；`reference/adultramax.module:4411`（喜马拉雅 rewrite 同款）；`reference/base-ad-domains-v2-rejected.tsv`；`build.log`（DROP_REGDOMS 修剪计数：iqiyi.com 38、youku.com 31、ximalaya.com 24）。
- 九条出处：`Audit/Reports/phase1-audit-2026-12-10.md:67`；`Audit/phase4-splash-proposals.md` §4。
- 其他规则库交叉核对（仅作域名归属佐证，未复制内容）：h2y/Shadowrocket-ADBlock-Rules（issue #33 贴出的爱奇艺/优酷列表；现行版仍收录 `adse.ximalaya.com`、`xdcs-collector.ximalaya.com` 为「喜马拉雅跟踪和广告」）、Johnshall/Shadowrocket-ADBlock-Rules-Forever（2026-12-09 构建版收录 `ad.mobile.youku.com`、`c.yes.youku.com`、`das.api.youku.com`）、lingerlingsound/10007_auto（`t7z.cupid.iqiyi.com` 网页版例外备注）。
