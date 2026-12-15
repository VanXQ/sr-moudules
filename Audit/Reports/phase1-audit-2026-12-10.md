# 第一阶段审计报告：现有仓库审计与架构确认

- 日期：2026-12-10
- 任务书：`~/workspace/user/files/Shadowrocket-Agent-_E5_AE_8C_E6_95_B4_E4_BB_BB_E5_8A_A1_E4_B9_A6.md`（权威版）
- 执行人：Shadowrocket 项目开发 Agent（协调员）
- 状态：审计完成；上游调研 3/4 完成（可莉进行中）；开发分支待 Van 审批后创建

## 1. 仓库身份与远端状态（已核实）

- 目标仓库：**VanXQ/sr-moudules**（公开，main 分支；名称拼写错误是 Van 有意的，不改）
- 远端提交（`list_commits`，main）：
  - `d4a4294e21f1c02217fc4a4f2187e52c7a48a303`（2026-12-09T12:14:21Z）"Van-ADBlock: balanced ad-blocking module (3,873 lines, 11 apps + splash ads, MITM 1,155 hosts, no bank/payment domains)"
  - `1deed751522bac64b8b3878f056b7ad52e6a72e6`（2026-12-09T12:14:19Z）"Initial commit"
- 远端根目录（此前核实）：README.md、Van-ADBlock.sgmodule、scripts/；**无 LICENSE、无工作流、无 Audit/Docs 目录**
- 本地 staging：`~/workspace/shadowrocket-module/`（**不是 git 仓库**，推送走 connector 快照；同步记录文件尚未建立，首次推送前须按 snapshot-push 流程核对：本地模块与远端 main blob SHA 一致，同步基线为 d4a4294）
- 开发分支 `dev/v2-rebuild`：**尚未创建**——2026-12-10 02:26 创建调用因审批卡片超时未获批准而未执行，需 Van 在审批卡片上确认后重试；未重试。

## 2. 本地 staging 清单

| 位置 | 内容 |
|---|---|
| `Van-ADBlock.sgmodule` | 3,873 行 / 267,418 字节；SHA256 `2fc2f30f…e9fa16fb`；[Rule] 2,111 条（[Rule] 3,581 条 REJECT 命中行，含 URL Rewrite 段）、[URL Rewrite] 1,535 条、MITM 1,155 host（含 1 条 `-i.vip.iqiyi.com` 排除项） |
| `scripts/` | 9 个 .js（douyin-adblock、youtube.response 132,973 B、youtube.request 44,024 B、taobao、jd、pinduoduo、xiaohongshu、weibo_main、weibo_launch），与 sources/ 字节一致（check.py 校验） |
| `sources/` | 25 个文件：adlite.module、adultramax 未在 sources（在 reference/）、各 App 模块与脚本（见 §3） |
| `reference/` | adultramax.module（910,284 B）、AdvertisingLite.list、AWAvenue.list、BlockHttpDNS.list |
| `build.py` / `check.py` / `build.log` / `mitm-dropped.txt` / `local-agent-prompt.md` | 构建管线与自查脚本（见 §4）；mitm-dropped.txt 542 行（剔除清单） |
| `research/` | 本阶段上游调研产出：adrules.md、compat.md、video.md（kelee.md 待补） |

## 3. sources/ 溯源与许可证审计（每文件头 6 行核查）

结论：**多数文件无许可证头、无作者头，溯源靠 README 与文件名推断，不可直接当作已获授权复用的证据。**

| 文件 | 头部信息 | 溯源/许可证状态 |
|---|---|---|
| CtripAdBlock.sgmodule | icon 引 LOWERTOP/ShadowRule | 上游 LOWERTOP；无 LICENSE（见调研） |
| DiDiClean.sgmodule | `#!author=iab0x00，转自@怎么肥事、@可莉` | 经可莉转载；iab0x00 无许可证且作者明文禁止转载——只能参考思路、独立重写 |
| Xiangwan-Xiaohongshu.sgmodule | 无头 | 来源 LOWERTOP 向晚版（README）；无许可证头 |
| YouTube.Enhance.sgmodule | 无头 | Maasea；上游 2026-07-19 后无更新 |
| YouTubeAd.sgmodule | `#!author = Maasea` | Maasea |
| adlite.module | `#!author=ddgksf2013`，homepage yfamilys.com | yfamilys（blackmatrix7 体系）；blackmatrix7 为 GPL-2.0，与 GPL-3.0 路线不兼容 |
| douyin-adblock.js / .sgmodule | sgmodule 头 `#!author=dmulle12` | VanXQ/surge（dmulle12/surge 的 fork） |
| ukix-*.sgmodule / ukix-*.js | 多数无头；ukix-xiaohongshu.js 注明“引用地址 https://raw.githubusercontent.com/RuCu6/Loon/main/Scripts/xiaohongshu.js” | 上游实为 Reukix（VanXQ/ukix 已核实存在，MIT License）；ukix 各脚本的原始作者须逐文件溯源 |
| weibo_launch.js / weibo_main.js | 无头 | README 称来自 zmqcherish/proxy-script；无许可证头 |
| weiboad.module | icon 引 deezertidal/private | 无许可证头 |
| youtube.request.js / youtube.response.js | 压缩 bundle，无可读头 | Maasea 2026/7/19 构建；**未逐行审计**（见 §6） |

Fork 核实：VanXQ/ukix 已用 `get_file_contents` 核实存在（README 表明其为 Reukix 个人仓库的 fork，MIT License）。VanXQ/ProxyRules 与 VanXQ/Shadowrocket-First 用 `search_repositories` 查不到（两次均 total_count 0，疑为搜索侧问题，非不存在的证据）——待用 `get_file_contents` 逐个核实。

## 4. build.py / check.py 审计

- build.py（约 800 行）：构建管线完整可复现——DROP_REGDOMS 修剪（按注册域整行判定）、_gap_decide 缺口补齐（三份列表 + §5.4 兜底）、MITM 取并集后剔除银行/支付/微信安全域与未使用 host、script-path 统一改写为自有仓库 raw 地址、scripts/ 逐字复制。build.log 证实：v1 5,243 行 → 修剪 3,611 行 → 缺口补齐 3,873 行；缺口统计 BlockHttpDNS 54、AWAvenue 148、AdvertisingLite 54、§5.4 6，共 +262。
- check.py（8 项自查）：头部字段、段顺序/去重、script-path 指向自有仓库且文件存在、脚本与 sources 字节一致、arguments 占位符已定义、脚本名唯一、MITM 含 %APPEND% 且银行/支付/微信安全域扫描干净且每 host 至少被一条规则引用、无上游残留 script-path。逻辑健全；注意第 8 项残留名单未含 RuCu6（ukix-xiaohongshu.js 的引用源）——模块内无 RuCu6 直引，暂无问题。
- local-agent-prompt.md：给 Mac 本地 agent 的上线提示词（建仓库/推文件/装模块/逐 App 测试），任务已于 12-09 执行完毕；本文件仅作审计 инвентарь，不作为本项目的执行指令。
- 安全审计（MITM 关键词扫描）：Van-ADBlock.sgmodule 内 `password|token|secret|cookie|authorization` 命中 5 处，均为域名文本（token.rubiconproject.com、secretmedia.s3.amazonaws.com、token.safebrowsing.apple、utoken.umeng.com，均为 REJECT 规则；另 1 条 passwordrecovery.cn 的 URL Rewrite 跳转），**无真实凭据泄露**。

## 5. §12 现场配置审计（-Mac.conf，2026-12-09 20:03:20 导出，312 行）

现用底本为在家/出门混用，[General]+[Rule] 两段。残留清单核查结果：

| 候选残留 | 现状 | 处理决定 |
|---|---|---|
| metrics.icloud.com、metrics-config.icloud.com REJECT | 在 §2，位于 `DOMAIN-SUFFIX,icloud.com,DIRECT` 之前（前置精确拦截，顺序正确） | 迁入模块（隐私保护职责）；注意不要被 icloud.com DIRECT 提前放行 |
| googlevideo.com、youtubei.googleapis.com QUIC 拦截（UDP/443 REJECT-NO-DROP） | 在 §3 | **保留在配置里**（Van 已定：给模块打配合 + 视频稳定性，不视为纯广告规则迁出） |
| play.googleapis.com REJECT | 在 §4（Antigravity 遥测，Mac-only） | **保留在配置里**；模块不收（任务书：不能简单视为专用遥测域名；且模块三设备共用，遥测拦截是 Mac 专属） |
| skip-proxy 中的 e.crashlytics.com | 在 skip-proxy（绕过 TUN，任何规则都碰不到它） | 已知限制，无法迁移；保持现状 |
| §5 三份 RULE-SET（BlockHttpDNS、AWAvenue、AdvertisingLite） | 在 §5.1–5.3 | 迁入模块（已补缺口，见下）；配置中删除 |
| §5.4 显式广告域兜底（37 条） | 在 §5.4 | 28 条已在模块中有等效规则；6 条由 gap-fill 补入；**9 条未覆盖**：c.yes.youku.com、das.api.youku.com、ad.mobile.youku.com、afp.iqiyi.com、api.cupid.iqiyi.com、msga.cupid.iqiyi.com、adse.ximalaya.com、xdcs-collector.ximalaya.com、stats.chinaz.com——均为已修剪 App（优酷/爱奇艺/喜马拉雅）专属广告域，属有意跳过；若 P1 阶段覆盖这三家 App 须补回 |
| §4 广告域 REJECT（7 条） | 在 §4 | 6 条已在模块中有等效规则；**ads.google.com 无独立规则**（仅作为 mobileads.google.com 的子串出现）——小缺口，补入模块 |
| §0 Tailscale、§1 局域网/校园网/EasyTier、§2 Apple 保活、§6 国内直连、§7 海外代理、§8 直连保护、§9 GEOIP CN DIRECT + FINAL PROXY | — | **不动**（网络行为职责，模块不得碰） |

另：§4 的 crashlyticsreports-pa / firebaselogging-pa REJECT 在模块中有等效规则，可随 §4 迁移；adservice.google.com、mobileads.google.com、ogads-pa.clients6.google.com 同样已覆盖。

## 6. 安全审计发现（须在后续阶段处理）

1. **外部依赖违反 §10.1**：Map Local 有 1 条引用第三方动态 JS `https://kelee.one/Resource/JavaScript/XiaojukejiCharge/XiaojukejiCharge_remove_ads.js`（滴滴充电页）。kelee.one 对外网 curl 返回 Cloudflare 拦截，无法拉取托管。须二选一：设法取得源码托管进自有仓库，或删除该条 Map Local。
2. **youtube.response.js 未逐行审计**：132 KB 压缩 bundle，原样采用；须在模块重写阶段拆解/重写或至少做行为审计（另见视频调研：Maasea 请求脚本含第三方 Worker 数据流）。
3. **Maasea youtube.request.js 含第三方数据流**（视频调研发现）：initplayback 命中缓存时把请求（URL、请求头、bodyBytes）重定向到作者 Cloudflare Worker `https://init-stream.maasea.workers.dev/` 处理 UMP。移植时必须去掉，改为空响应回退 `v1/player` 的 no-worker 路线。
4. **无 LICENSE**：仓库无统一许可证；上游许可证混杂（MIT/GPL-2.0/GPL-3.0/Apache-2.0/无许可证）。**Van 须先定仓库统一许可证，否则不得并入任何 GPL/AGPL 代码**（兼容性调研结论）。
5. **Bilibili Workers 版不可原样采用**（视频调研）：Biliverse Workers 版把几乎全部 Bilibili API 流量（含鉴权头）重定向到第三方 `app.nanocat.cloud` / `grpc.nanocat.cloud`；只取接口清单与 MITM 主机名表作核查清单，独立重写。
6. **YouTube 音乐后台播放无解**（视频调研 + Van 实测一致）：Maasea 机制只是翻转 player 响应 Protobuf 里的 capability flag，YouTube 对音乐内容有独立服务端 gating；建议把该目标从模块验收标准中移除，不再试旧方案。

## 7. 上游调研状态（第二阶段，3/4 完成）

完整文件在 `research/`：

- `research/video.md`（271 行，29 KB）：Maasea/akiralereal/ProxyRules/Bilibili/SponsorBlock。关键结论见 §6 之 2、3、5、6；akiralereal 的价值在打包方法（本地镜像 + SHA-256 台账 + QUIC 规则 + URL Rewrite 兜底，无 Worker 依赖），值得照搬。
- `research/adrules.md`（358 行，46 KB）：15 个仓库。13/15 活跃；blackmatrix7 已归档停更、cynizy 为停滞 fork，只作溯源。许可证是最大分水岭：iab0x00/ProxyRules 与 LOWERTOP 无许可证（且 iab0x00 作者明文禁止转载，只能参考思路独立重写）；blackmatrix7 GPL-2.0 与 GPL-3.0 路线不兼容；anti-AD（MIT）最友好；其余多为 GPL-3.0。域名层与响应改写层互补；AdguardFilters/EasyList 大部分是浏览器 CSS/DOM 规则，在 Shadowrocket 中不可用。**15 个库无一覆盖 HTTPDNS**，须单独立项。推荐：域名层取 AWAvenue 纯广告档＋anti-AD 差集；开屏专项学 osuphi 筛选方法论、以 fmz200 为源逐 App 筛选；单 App 改写以 iab0x00 为范本独立重写。
- `research/compat.md`（648 行，67 KB）：§5.5 六项目定性 + §5.6 兼容性对照总表与 28 项转换检查清单。核心发现：**Shadowrocket 没有公开的官方模块语法手册**（全部模块知识来自社区实践，结论须标证据等级）；只交付 http-request/http-response 两种脚本；Body Rewrite/JQ 在 Shadowrocket 下无官方确认，仓库内一律用 JS 做 JSON 改写；18 个典型转换坑（QX 一句话 rewrite、Loon 类型前置、Loon v2 条件表达式、URL Rewrite 词序、reject 语义三家不同、binary-body-mode ≠ requires-body、漏写 %APPEND% 会覆盖主配置 MITM、DEST-PORT 误写等）；BiliUniverse 任务书 URL 404，正确组织是 Biliverse；Sub-Store 只作外部工具、不可并入（AGPL-3.0 + 自带域名安全警告）。
- `research/kelee.md`：已完成（638 行，68 KB）——见第二阶段综合报告。

## 8. 待办与依赖

- [ ] Van 在 GitHub 审批卡片上确认 `create_branch`（dev/v2-rebuild）——超时未批，需他重新确认；未获批前不重试
- [ ] 可莉调研完成（kelee.md）→ 合成功能覆盖矩阵（§17.2）
- [ ] Van 定仓库统一许可证（定之前不并入 GPL/AGPL 代码）
- [ ] §12 迁移执行：配置删除 §5 三份 RULE-SET + §5.4 + §4 广告域 REJECT；模块补 ads.google.com 规则；9 条已修剪 App 域名待 P1 决定是否补回；play.googleapis.com 与 QUIC 规则保留在配置
- [ ] 处理 kelee.one 外部依赖（托管或删除）、youtube.response.js 行为审计、去掉 Maasea Worker 重定向
- [ ] 在家.conf / 出门.conf 的三场景拆分：以 -Mac.conf 为底本拆（家里局域网段、校园网段按场景归属，另列拆解表）——模块须补上第 5 节三份列表对 11 个 App 的覆盖缺口（已补 262 条，见 §5）
- [ ] 境外 .conf：本次不建（任务书明确）
- [ ] YouTube 音乐后台播放：建议从验收标准移除（Van 待确认）
