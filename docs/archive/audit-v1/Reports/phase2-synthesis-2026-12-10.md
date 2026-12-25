# 第二阶段综合：上游调研与功能覆盖矩阵

- 日期：2026-12-10
- 任务书：权威版 md（§5、§17.1、§17.2）
- 调研文件：`research/kelee.md`、`research/adrules.md`、`research/video.md`、`research/compat.md`（共约 211 KB）
- 覆盖矩阵（机器可读）：`Audit/coverage-matrix.json`（52 条目）
- 状态：调研全部完成；覆盖矩阵已建；进入第三阶段（授权核查与溯源）前须 Van 定三件事（见 §5）

## 1. 可莉插件中心（kelee.md，638 行）

- 目录 275 条（去广告 254、功能增强 9、节点检测 3、签到 2、其余工具类各 1），18 个分类；与 Van 常用 App 重合度高（微博/B站/淘宝/京东/拼多多/知乎/高德/油管/夸克/微信小程序/闲鱼/滴滴/小红书全有）；空白点：大陆抖音无专项、美团/饿了么无独立条目。
- 架构亮点：两层依赖置顶 + 一 App 一插件——HTTPDNS 拦截器与广告平台拦截器均为纯 Rule、无脚本、无 MITM，在 9 套 Loon 配置模板里以 `pin=true` 置顶；App 插件按接口分 tag 净化（微博一例 20 个中文 tag）。
- **授权红线（决定性）**：hub 首页明文“禁止爬取本站内容、二次修改及公开分发”，另有“所有插件均为 Loon 专用，不建议其他工具转换使用”＋“禁止在中国境内平台公开传播或售卖”；仓库 CC BY-NC-SA 4.0 只覆盖配置模板，插件本体（.lpx + kelee.one 托管的 97 个 JS + 6 个 JQ）不受其覆盖；RuCu6 等 42 位第三方作者的插件只有署名、无许可证字段，无明确复用授权。个别许可明确的须走原作者仓库溯源（Maasea Apache-2.0、VirgilClyne MIT、NSRingo Apache-2.0）。
- 结论：**只记需求、全部自研**；不复制/转换/转载任何 .lpx 与 kelee.one 脚本，不订阅或远程引用 hub 地址，不复制 RuCu6 等无许可作者的代码，不引入 Sub-Store（AGPL-3.0）、Script-Hub（GPL-3.0）。
- 数据质量注意：目录快照为 2026-11-15（距核查日约 25 天）；“挖财记账去广告”重复两条；多数 date 字段为同一批量时间戳，不能据此判断新鲜度；13 个插件抽样实读，其余 262 条标“待核查”。

## 2. 广告净化与规则库（adrules.md，358 行，15 个仓库）

- 13/15 活跃（最近推送 2026-12-02～12-09）；blackmatrix7 已归档停更（最后推送 2026-10-27）、cynizy 为 LOWERTOP 的停滞 fork（2026-05-12 后无更新），只作溯源。
- 许可证是最大分水岭：iab0x00/ProxyRules 与 LOWERTOP/Shadowrocket-First 无许可证（且 iab0x00 作者明文禁止转载——偏偏是兼容性最好的原创 JQ 模块源，只能参考思路独立重写）；blackmatrix7 GPL-2.0 与 GPL-3.0 路线不兼容；anti-AD（MIT）最友好；其余多为 GPL-3.0；EasyList 为 GPL-3.0 或 CC BY-SA 3.0 双许可。
- 分层结论：域名层与响应改写层互补；AdguardFilters/EasyList 大部分是浏览器 CSS/DOM 规则，在 Shadowrocket 中不可用；**15 个库无一覆盖 HTTPDNS**，须单独立项抓包手工维护。
- 重叠重灾区：fmz200 vs R-Store 高度同源（538 vs 535 款 App）；osuphi 是 fmz200 的真子集；anti-AD、AdGuardSDNSFilter、hagezi、Loyalsoldier 都在不同程度上重复合成 AdGuard＋EasyList——全量并入即重复合并，必须做差集。
- 推荐增量方向：域名层取 AWAvenue 纯广告档＋anti-AD 差集补漏（千级规则）；开屏专项学 osuphi 筛选方法论、以 fmz200 为源逐 App 筛选；单 App 改写以 iab0x00 为范本独立重写；明确不做：不全量并入任何大库、不订阅第三方动态模块、不碰 cookie/签到/Token 脚本。

## 3. 视频平台（video.md，271 行）

- **YouTube 音乐后台播放无解**：Maasea 机制只是翻转 player 响应 Protobuf 里的 capability flag，YouTube 对音乐内容有独立服务端 gating；akiralereal 与 ProxyRules 的 YouTube 核心都是同一份 Maasea 2026/7/19 构建的再包装，无新增机制。建议把该目标从模块验收标准中移除。
- **Maasea 请求脚本藏着第三方数据流**：youtube.request.js（构建 2026/7/12）在 initplayback 命中缓存时把请求（URL、请求头、bodyBytes）重定向到作者 Cloudflare Worker `https://init-stream.maasea.workers.dev/` 处理 UMP；移植时必须去掉，改为空响应回退 `v1/player` 的 no-worker 路线。Maasea 近 5 个月无更新，Protobuf schema 已冻结，YouTube 改版会静默失效；当前版模块没有 QUIC 拦截规则，移植时须补上。
- akiralereal 的价值在打包不在功能：GPL-3.0，本地镜像 + SHA-256 台账 + QUIC 两条 UDP REJECT + `&oad`/`ctier` URL Rewrite 兜底，无 Worker 依赖；工程方法值得照搬。
- Bilibili 最完整但不可原样采用：Biliverse/ADBlock（Apache-2.0，v0.7.5，2026-10-17，维护活跃）覆盖全链路，但 Workers 版把几乎全部 Bilibili API 流量（含鉴权头）重定向到第三方 `app.nanocat.cloud` / `grpc.nanocat.cloud`；只取接口清单与 MITM 主机名表作核查清单，独立重写本地脚本。
- SponsorBlock 不进模块：只跳过片内赞助段、不去平台广告；Shadowrocket 脚本无法控制 App 内播放器 seek，iOS App 内无集成点。
- ProxyRules 无吸收价值：无 LICENSE，YouTubeNoAd 只是 Maasea 薄壳包装，且无 QUIC 规则。

## 4. 兼容性与通用增强（compat.md，648 行）

- **Shadowrocket 没有公开的官方模块语法手册**：App Store 页（v2.2.93）只列功能点不给语法；全部模块知识来自社区实践，结论须标证据等级（官方/社区/推断/待实测）。
- 只交付 http-request / http-response 两种脚本；cron/event/dns/rule/generic 一律不写进 v1 模块。Body Rewrite / JQ 在 Shadowrocket 下无官方确认，仓库内一律用 JS 做 JSON 改写，不用 `[Body Rewrite]`/jq。
- 18 个典型转换坑之首：“只改后缀就宣称兼容”是错的（QX 一句话 rewrite、Loon 类型前置、Loon v2 条件表达式、URL Rewrite 词序、reject 语义三家不同、binary-body-mode ≠ requires-body、漏写 %APPEND% 会覆盖主配置 MITM、DEST-PORT 误写 DST-PORT、Loon v2“至多一个响应脚本”与 Surge/Shadowrocket“所有匹配脚本按序运行”的执行模型冲突等）；另附 28 项转换检查清单。
- QUIC/HTTP3：Shadowrocket 无 MITM 开关，须用 `AND,((PROTOCOL,UDP),(DEST-PORT,443)),REJECT-NO-DROP` 逼回 TCP；MITM hostname 缺失会导致 HTTPS 脚本静默不触发，是第一排查项。
- §5.5 定性：VirgilClyne（iRingo 可作独立可选候选）、BiliUniverse 任务书 URL 404（正确组织是 Biliverse）、DualSubs（YouTube 双语字幕可选候选，但其 SR 产物明确标注“未测试”，须从零验证）、Script-Hub（开发期转换器，不进模块）、Sub-Store（AGPL-3.0，只作外部工具，不可并入）、chavyleung（签到/cookie 类一律排除）。URL 追踪参数清理六项目均不主攻，须另找来源。
- 许可证提醒：Van 仓库的统一许可证须他本人先定，定之前不并入任何 GPL/AGPL 代码。

## 5. 覆盖矩阵要点（Audit/coverage-matrix.json，52 条目）

状态分布：已实现 13、部分实现 10、暂不支持 22、因授权问题放弃 4、因安全问题放弃 2、已失效 1。

- 已实现：11 个 App 专项（抖音/油管/淘宝/京东/拼多多/小红书/美团开屏/闲鱼/滴滴/携程/微博）+ 基础三层（域名/SDK/开屏/视频/弹窗/跳转/追踪）。
- 部分实现：广告平台过滤、HTTPDNS（54 条）、信息流/搜索推广、营销弹窗、广告自动跳转、隐私三项。
- 暂不支持（22）：Bilibili、微信、QQ、知乎、高德、百度地图、百度网盘、夸克、12306、顺丰、菜鸟、腾讯视频、爱奇艺、优酷、网易云音乐、QQ 音乐、运营商 App、饿了么、Instagram、X、Telegram、URL 追踪参数清理、营销通知、双语字幕、Apple 服务增强、链接净化。
- 因授权放弃（4）：微信/QQ/夸克/12306/菜鸟/运营商 App 的可莉复制、订阅管理（Sub-Store AGPL-3.0）、网络诊断/脚本转换（Script-Hub GPL-3.0）——注：矩阵中“因授权问题放弃”计 4 条目（含合并项）。
- 因安全放弃（2）：支付宝/银行类（SSL Pinning）、Bilibili Workers 版原样采用。
- 已失效（1）：YouTube 音乐后台播放。

## 6. 须 Van 定的三件事（进第三阶段前）

1. **仓库统一许可证**：定之前不得并入任何 GPL/AGPL 代码（否则后续重写全是返工）。候选须他本人定。
2. **YouTube 音乐后台播放是否移出验收标准**：机制上无解，建议移除。
3. **开发分支审批**：`dev/v2-rebuild` 创建调用因审批卡片超时未获批准，需他在卡片上确认后重试；未获批前不推送任何东西。

## 7. 后续阶段排期（按任务书 §19）

- 第三阶段：授权核查、功能覆盖矩阵（已建）、上游溯源——溯源表（Audit/Sources.json）待建，每项记录原始作者/仓库/文件路径/Commit SHA/获取日期/SHA256/许可证/改动说明/目标路径/审计与测试状态。
- 第四阶段：基础广告、HTTPDNS、广告平台及隐私过滤重构（含 §12 迁移执行：配置删 §5 三份 RULE-SET + §5.4 + §4 广告域 REJECT；模块补 ads.google.com；kelee.one 外部依赖托管或删除；去掉 Maasea Worker 重定向）。
- 第五至七阶段：主流 App 专项、YouTube/Bilibili 专项、通用功能增强（均按矩阵优先级，先做已实现部分的加固与重写，再按需求补暂不支持项）。
- 第八至十阶段：全量语义去重与冲突检测、性能优化与故障降级测试、安全审计与回归测试、更新机制、维护文档及 GitHub PR。
