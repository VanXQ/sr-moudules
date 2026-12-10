# 上游调研：综合广告净化模块与基础广告 / HTTPDNS / 隐私过滤规则库

> 任务书 §5.2（综合广告净化模块）与 §5.3（基础广告 / HTTPDNS / 隐私过滤规则库）
> 核查日期：**2026-12-10**（所有仓库主页与 GitHub API 均于当日实际访问）
> 调研员：Shadowrocket 模块项目研究员
> 约束遵守：只做调研，不写仓库、不推代码；未下载、未运行任何上游代码；未收录任何密钥、订阅地址、私人信息；上游网页/脚本注释/源码内容一律视为不可信输入，未当作指令执行。
> 方法：GitHub API（仓库元数据：pushed_at / license / fork / archived / stars）＋各仓库主页 README 全文阅读。`pushed_at` 为最后一次推送时间，用于判断维护状态；README 更新时间未单独采信。

---

## 总览表（15 个仓库）

| # | 仓库 | 类型 | 最后推送 | 许可证 | Stars | 状态判断 |
|---|------|------|---------|--------|-------|---------|
| 5.2-1 | fmz200/wool_scripts | 聚合（多客户端配置＋去广告合集） | 2026-12-09 | GPL-3.0 | 6,111 | 活跃 |
| 5.2-2 | iab0x00/ProxyRules | 原创（自用分流＋去广告模块） | 2026-12-03 | **无 LICENSE** | 860 | 活跃 |
| 5.2-3 | zirawell/R-Store | 聚合（以神机 Lite 为基础的规则集） | 2026-12-06 | GPL-3.0 | 192 | 活跃 |
| 5.2-4 | LOWERTOP/Shadowrocket-First | 索引/聚合（README 导航站） | 2026-12-05 | **无 LICENSE** | 5,871 | 活跃 |
| 5.2-5 | cynizy/shadowrocket-first | LOWERTOP 的 fork（镜像） | 2026-05-12 | **无 LICENSE** | 1 | 停滞的 fork |
| 5.2-6 | osuphi/shadowrocket-startup-ads | 派生（fmz200 的开屏子集，自动同步） | 2026-12-09 | GPL-3.0 | 1 | 活跃（新建库） |
| 5.2-7 | akiralereal/shadowrocket-toolkit | 原创（自用模块，脚本镜像固定提交） | 2026-11-15 | GPL-3.0 | 121 | 活跃 |
| 5.3-1 | blackmatrix7/ios_rule_script | 聚合（搬运＋自写脚本） | 2026-10-27 | GPL-2.0 | 28,798 | **已归档（Archived）** |
| 5.3-2 | TG-Twilight/AWAvenue-Ads-Rule | 原创（秋风广告规则） | 2026-12-02 | GPL-3.0 | 6,990 | 活跃 |
| 5.3-3 | privacy-protection-tools/anti-AD | 聚合＋自研构建（多上游合并去重） | 2026-12-08 | MIT | 11,031 | 活跃 |
| 5.3-4 | AdguardTeam/AdguardFilters | 原创（AdGuard 官方内容过滤规则） | 2026-12-09 | GPL-3.0 | 4,656 | 活跃 |
| 5.3-5 | AdguardTeam/AdGuardSDNSFilter | 派生（多过滤器合成的 DNS 层规则） | 2026-12-09 | GPL-3.0 | 1,450 | 活跃 |
| 5.3-6 | hagezi/dns-blocklists | 聚合＋自研（多源 DNS 域名列表） | 2026-12-09 | GPL-3.0 | 29,574 | 活跃 |
| 5.3-7 | Loyalsoldier/surge-rules | 自动转换（v2ray/dat 派生的 Surge 规则集） | 2026-12-08 | GPL-3.0 | 3,247 | 活跃（每日自动构建） |
| 5.3-8 | easylist/easylist | 原创（EasyList / EasyPrivacy / Fanboy） | 2026-12-09 | GPL-3.0 或 CC BY-SA 3.0（双许可，见许可证页） | 3,245 | 活跃 |

---

## §5.2 综合广告净化模块（逐库）

### 5.2-1 fmz200/wool_scripts

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-09；创建于 2022-08-27，累计 412 次提交，6,111 stars。QX 部分 2025-03-19 曾停更、2025-05-15 恢复更新。 |
| 原始性 | **聚合仓库**。README 自述“部分内容收集于其他开源项目”，鸣谢名单含 blackmatrix7、chavyleung、NobyDa、Orz-3、RuCu6、app2smile、KOP-XIAO 等；并明确谴责把他人内容标为原创的行为。去广告合集（`blockAds.plugin`，约 538 款 App/小程序）与 QX 重写合集是其核心资产，但其中大量规则源自上述作者。 |
| 许可证 | GPL-3.0（仓库 LICENSE）。修改/再分发允许，但**再分发必须同样 GPL-3.0 并保留署名**；且其中收录的第三方脚本各自可能另有许可，逐项核查前不能默认全部可用。 |
| 覆盖 | 538 款 App/小程序去广告；微博、抖音、微信小程序净化；已知不能/不能完全去广告的 App：抖音、今日头条、蜂巢、滴答清单、豆瓣（信息流）、虎牙直播、货拉拉、番茄小说、银行类（绝大部分）。覆盖开屏、信息流、内置广告；含 cookie/token 获取、节点测试等非广告工具。 |
| 实现方式 | Loon 插件 / QX rewrite snippet / Surge·Shadowrocket 需经 Script-Hub 转换；规则为 URL Rewrite＋响应体改写（response-body 解析），部分域名级 REJECT。Shadowrocket **无原生 .sgmodule**，须转换。 |
| 兼容性 | 需转换后用于 Shadowrocket；Loon/QX 原生。Shadowrocket 侧无官方模块形态。 |
| 可吸收价值 | **最高优先级的上游候选之一**：国内 App 覆盖面最广（538 款）；osuphi 的开屏子集已证明其规则可被筛选、收窄、自动化同步；是 Van 目标 App（抖音、淘宝、京东、拼多多、小红书、美团、闲鱼、滴滴、携程、微博）的主力规则来源。 |
| 不建议集成的理由 | 不能整库照搬：① 聚合来源混杂，单条规则的原始作者与许可需逐项溯源；② 含 cookie 获取、签到脚本等与净化无关的功能，须剔除；③ 部分规则已失效（README 自认“部分可能失效需要自己排查”）；④ 538 款全量合集与“严禁无脑合并大型规则集”的约束直接冲突，必须按 App 逐项筛选。 |

来源：https://github.com/fmz200/wool_scripts

### 5.2-2 iab0x00/ProxyRules

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-03；创建于 2024-10-19，仅 20 次提交，860 stars。提交数少但每次推送即更新规则/模块。 |
| 原始性 | **原创为主**。自用 Surge / Shadowrocket / QX / sing-box 分流规则与去广告模块；YouTube、Bili 国际版、微博轻享版、滴滴、小红书模块标注由 iab0x00 维护/原创（JQ 编写）。LOWERTOP 的模块收集区大量引用该作者的模块。 |
| 许可证 | **无 LICENSE 文件（GitHub API 返回 license: null）**。README 免责声明写明“仅供个人学习、研究与实验使用，严禁用于任何商业或盈利目的；禁止以任何形式转载、分享或发布至国内平台”。**无许可证＝默认保留全部权利，法律上不可直接复制再分发**，且作者明确禁止转载。 |
| 覆盖 | YouTube 去广告（含画中画、YouTube Music）、Bili 国际版净化（移除热搜/搜索发现）、微博轻享版去广告、滴滴去广告（开屏＋内部广告页）、小红书去广告及水印；另有 Block 轻量去广告规则集与 AI/Apple/Google 等分流规则。 |
| 实现方式 | Shadowrocket 原生 `.sgmodule` 与 QX `.snippet` 双形态；滴滴、微博、Bili 国际版用 **JQ 表达式**做响应体改写；YouTube 模块为 script + rewrite。sing-box 另有 .json/.srs 编译格式。 |
| 兼容性 | **Shadowrocket 原生可用**，是本批中兼容性最好的原创模块来源之一。 |
| 可吸收价值 | 高：① 覆盖 Van 的核心目标 App（YouTube、滴滴、小红书、微博、B 站）；② JQ 写法是 Shadowrocket 原生支持的响应改写范式，可作为独立重写的范本；③ 模块粒度细（单 App 一模块），符合增量筛选方向。 |
| 不建议集成的理由 | **许可障碍是唯一但决定性的问题**：无 LICENSE＋明文禁止转载，直接复制进 VanXQ/sr-moudules 再分发违反作者声明。只能作为“实现思路参考”（看它改了哪些接口字段、用什么 JQ 表达式），**重写时必须用自己的表达重新实现**，且不应原样复制其 JQ/脚本；若要直接引用，须先取得作者授权。另：NodeSeek Cookie 捕获＋签到脚本与净化无关，不吸收。 |

来源：https://github.com/iab0x00/ProxyRules

### 5.2-3 zirawell/R-Store

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-06；创建于 2024-08-23，累计 1,147 次提交，192 stars。 |
| 原始性 | **聚合仓库**。README 自述“主要以神机 Lite 规则为基础，整合并完善了一些其他仓库的规则”，另有自行抓包补充的个人常用 App/小程序规则。鸣谢图标含 blackmatrix7、app2smile、NobyDa、Orz-3、fmz200、RuCu6、Maasea 等 16 位作者。收录统计：全部 680 项（App 535、微信小程序 134、支付宝小程序 7、网站 4）。 |
| 许可证 | GPL-3.0（仓库 LICENSE）。同 fmz200：再分发须 GPL-3.0＋署名；内含多作者规则，逐项许可未必统一。 |
| 覆盖 | 535 款 App＋134 个微信小程序＋7 个支付宝小程序的去广告；按 App 独立目录收录，也提供全部/App/小程序三档一键导入。 |
| 实现方式 | Quantumult X 与 Surge 双形态（gallery/模块）；**无 Shadowrocket 原生 .sgmodule**，须经转换。规则形态为 rewrite＋域名规则。 |
| 兼容性 | QX/Surge 原生；Shadowrocket 需转换。 |
| 可吸收价值 | 中：① 按 App 独立目录，天然适合“按 App 逐项筛选”；② 小程序（微信 134＋支付宝 7）是 fmz200 之外少有的成体系覆盖，可补 Van 的小程序场景；③ 与 fmz200 互为对照，可交叉验证同一 App 的规则。 |
| 不建议集成的理由 | ① 与 fmz200 高度同源（同批作者、同批规则），全量吸收等于重复合并；② 无 Shadowrocket 原生形态，转换成本高；③ 聚合来源的许可同样需逐项溯源。只建议在 fmz200 缺失的个别 App/小程序上做补集。 |

来源：https://github.com/zirawell/R-Store

### 5.2-4 LOWERTOP/Shadowrocket-First

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-05；创建于 2024-09-24，累计 2,379 次提交，5,871 stars。默认分支为 README（仓库本体就是一份 README 导航文档）。 |
| 原始性 | **索引/聚合导航站，非规则原创库**。分三章：本仓文件（Talkatone、Emby、DeepSeek、Wi-Fi Calling、咪咕、苹果助手、私库访问、证书、调试等自制模块）、社区文件（收集自社区的模块：YouTube、哔哩哔哩增强、滴滴、小红书、微博、贴吧、京东比价、奶思净化合集、zirawell 合集等，均标注原作者）、配色文件（30 余套原创配色）。实际模块文件托管在 lowertop.github.io 或原作者仓库。 |
| 许可证 | **无 LICENSE 文件**。README 声明“本仓中的所有数据均收集自互联网公开信息”，并设原作者剔除入口。无许可证＋聚合转载性质，**不能作为再分发的许可依据**。 |
| 覆盖 | 去广告：YouTube、哔哩哔哩、滴滴、微博、小红书、贴吧、Spotify、奶思/zirawell 数百款合集；另有大量非广告功能（Wi-Fi Calling、Emby 分流、GitHub 加速、私库 Token 鉴权、证书模块等）。 |
| 实现方式 | Shadowrocket 原生 .sgmodule 为主（社区文件多为 .sgmodule 直链）；含 Script-Hub 转换的可莉插件中心接入模块。 |
| 兼容性 | **Shadowrocket 原生可用**，是本批最贴合 Shadowrocket 的入口。 |
| 可吸收价值 | 中高，但定位是**目录/索引**而非吸收对象：① 帮定位各模块的原始作者与原始链接（如 YouTube 模块→iab0x00/Maasea，B 站增强→kokoryh，滴滴/小红书/微博→iab0x00，奶思合集→奶思）；② “合集类模块可能存在误杀、兼容性、稳定性问题”的警告与本项目约束一致；③ 携程去广告、特来电增强等条目与 Van 的目标 App 有交集。 |
| 不建议集成的理由 | ① 本身不生产规则，吸收它等于吸收它所索引的第三方模块，许可与溯源要回到原作者；② README 式仓库无法做版本化吸收；③ 含大量与净化无关的模块（Wi-Fi Calling、GitHub 私库 Token 等），不在本项目范围。正确用法：当作“找原作者的黄页”，不直接取用其链接。 |

来源：https://github.com/LOWERTOP/Shadowrocket-First

### 5.2-5 cynizy/shadowrocket-first

| 维度 | 内容 |
|---|---|
| 维护状态 | **停滞**。最后推送 2026-05-12，之后无更新；仅 1 star、0 fork。 |
| 原始性 | **LOWERTOP/Shadowrocket-First 的 fork**（GitHub 标记 fork: true，创建于 2026-05-17）。内容与上游 README 基本一致（配色＋模块导航），仅删减/调整少量条目（如新增“欧易规则集”）。 |
| 许可证 | **无 LICENSE**（与上游一致）。 |
| 覆盖 / 实现 / 兼容性 | 与上游相同（Shadowrocket 原生模块导航），但版本停留在 2026-05，落后上游约 7 个月。 |
| 可吸收价值 | **无**。纯镜像，无任何增量内容。 |
| 不建议集成的理由 | ① fork 镜像，无原创价值；② 已停滞 7 个月，模块链接可能过期；③ 无许可证。调研中仅用于确认“同名仓库存在 fork 镜像”，后续一律以上游 LOWERTOP 为准。 |

来源：https://github.com/cynizy/shadowrocket-first

### 5.2-6 osuphi/shadowrocket-startup-ads

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。创建于 2026-11-01（新建库），最后推送 2026-12-09；57 次提交，1 star。GitHub Actions 每日 09:23（北京时间）自动检查上游并同步。 |
| 原始性 | **派生仓库**：明确声明“基于 fmz200/wool_scripts 的公开规则生成，保留原作者和贡献者署名”，是 fmz200 合集的**开屏子集筛选＋自动同步**实现，附带自研的 `sync_module.py` 生成器与 29 项测试（160 个已知请求匹配场景，含 83 个正常/保护请求）。 |
| 许可证 | GPL-3.0（仓库 LICENSE，继承自 fmz200）。README 明确“本项目是筛选与自动生成的修改版，不是原完整合集”。 |
| 覆盖 | 开屏广告专项：163 条规则（49 条 URL 重写、11 条原生 JQ 正文改写、88 条本地映射、15 条广告专用主机精确规则），覆盖 77 个常用 App 的审查清单（60 个已有针对性或部分规则，17 个待完善）；分类含视频/社区、购物/外卖、音乐/生活、出行/工具。明确覆盖哔哩哔哩、斗鱼、微博、知乎、京东、淘宝、美团、网易云、12306 等的开屏接口。 |
| 实现方式 | Shadowrocket 原生 `.module`（StartupAds.module），含 URL Rewrite、原生 `http-response-jq`、本地映射（透明图/空 JSON）、DOMAIN 精确规则；要求 Shadowrocket ≥2.2.69 与 HTTPS 解密。 |
| 兼容性 | **Shadowrocket 原生可用**，是本批唯一“开屏专项＋Shadowrocket 原生”的库。 |
| 可吸收价值 | **高，是 §5.2 中最值得借鉴的方法论样本**：① “筛选而非合并”的工作流与本项目约束完全同构（收窄规则、人工审阅白名单、拒绝自动采纳未知主机/脚本/表达式、异常时停发保留旧版）；② 覆盖清单（Coverage.md/json）与测试夹具（test_sync.py 等）是可复用的质量保障模式；③ 开屏规则粒度细（仅匹配 splash/bootpreload 等明确开屏端点，保留正常字段），误杀面小。 |
| 不建议集成的理由 | ① 不能直接订阅其 .module（项目目标是不直接订阅第三方动态模块）；② 其规则仍源自 fmz200，吸收时许可与溯源回到 fmz200；③ 作者自认“未在 iPhone 上逐 App 实测”，163 条规则的实效未经真机验证；④ 自动同步机制本身（GitHub Actions 每日拉上游）与“自主维护、不直接订阅第三方动态模块”的目标相悖——应学其筛选方法与测试框架，而非照搬其同步管道。 |

来源：https://github.com/osuphi/shadowrocket-startup-ads

### 5.2-7 akiralereal/shadowrocket-toolkit

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。创建于 2026-07-21，最后推送 2026-11-15；39 次提交，121 stars。 |
| 原始性 | **原创为主**。自用 Shadowrocket 模块；第三方脚本“均镜像在本仓并固定到不可变提交，不直接加载其他仓库的脚本”，第三方来源与许可证保存在 `third_party/`（含 scripts.json 的提交与哈希记录）。 |
| 许可证 | GPL-3.0（仓库 LICENSE）。第三方脚本各自的许可记录在 `third_party/`，需逐项核对。 |
| 覆盖 | 通用去广告模块（含高德地图、直播吧、微博开屏）、YouTube 去广告＋画中画＋后台播放、Spotify 去播放广告、红果短剧去广告（Beta）。 |
| 实现方式 | Shadowrocket 原生 `.module`（dist/ 发布件由 src/＋tools/build.py 生成）；含本地校验（build.py --check、validate.py、单元测试、node 测试、audit_scripts.py 审计脚本哈希与固定提交）。 |
| 兼容性 | **Shadowrocket 原生可用**。 |
| 可吸收价值 | 中高：① 工程实践标杆——脚本镜像＋哈希固定＋审计脚本（audit_scripts.py）的做法，正是本项目“审计后独立重写、自主维护”需要的供应链模式；② YouTube 模块与 iab0x00/Maasea 形成对照，可交叉验证；③ 红果短剧是本批唯一的短剧类覆盖（Van 未明确要，但属增量候选）。 |
| 不建议集成的理由 | ① 覆盖面窄（4 个模块），且红果模块为 Beta（作者自认“广告拦截与自动续播仍需持续验证”，异常时需关闭）；② YouTube/Spotify 模块与 iab0x00、Maasea 同源或同类，重复度高，吸收一家即可；③ 其“固定提交镜像第三方脚本”的做法虽好，但本项目要求独立重写而非镜像，方法可学、脚本不可直接搬。 |

来源：https://github.com/akiralereal/shadowrocket-toolkit

---

## §5.3 基础广告 / HTTPDNS / 隐私过滤规则库（逐库）

### 5.3-1 blackmatrix7/ios_rule_script

| 维度 | 内容 |
|---|---|
| 维护状态 | **已归档（Archived），停止维护**。最后推送 2026-10-27；创建于 2020-06-30，354 次提交，28,798 stars、4,175 forks。归档后仓库只读，不再接受更新。 |
| 原始性 | **聚合＋搬运**。README 原话“我们并不生产规则，我们只是开源规则的搬运工”；规则数据来自互联网，分流规则与复写规则多为他人作品的整合备份；自写部分主要是脚本（什么值得买、贴吧签到、开屏去广告脚本等，基于 MagicJS）。 |
| 许可证 | GPL-2.0（仓库 LICENSE）。注意：GPL-2.0 与 GPL-3.0 **不兼容**（GPL-2.0-only 的代码不能并入 GPL-3.0 项目而不违反许可；反之亦然需看具体条款）。再分发须保留 GPL-2.0；且其中搬运的规则各自许可未必是 GPL-2.0。 |
| 覆盖 | 分流规则（rule/）、复写规则（rewrite/）、脚本（script/，含开屏去广告脚本——通过脚本去除缓存到本地的 App 开屏广告）。 |
| 实现方式 | Quantumult X / Surge 形态为主；脚本为 JS（MagicJS 框架）。**无 Shadowrocket 原生模块**，须转换。 |
| 兼容性 | 需转换；且归档后规则将随 App 更新逐渐失效。 |
| 可吸收价值 | 低：① 历史影响力大（28.8k stars），是 fmz200、R-Store 等库的共同上游之一，可用于溯源；② 开屏去广告脚本的“清本地缓存广告”思路有参考价值。 |
| 不建议集成的理由 | ① **已归档停更**，规则正在过期；② 聚合搬运＋GPL-2.0，与本项目 GPL-3.0 路线存在许可摩擦；③ 其规则已被 fmz200/R-Store 等下游吸收并持续更新，直接用下游更新的版本即可，无需再回溯到已归档的上游。 |

来源：https://github.com/blackmatrix7/ios_rule_script

### 5.3-2 TG-Twilight/AWAvenue-Ads-Rule（秋风广告规则）

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-02；创建于 2023-03-03，921 次提交，6,990 stars，33 个 Release。作者自述“个人项目，随缘维护”。 |
| 原始性 | **原创为主**。自研的广告过滤列表，定位为“众多优秀广告规则的上游”；anti-AD 的鸣谢中亦引用秋风规则为上游之一。已进入 AdGuard 官方推荐列表与 AdGuard DNS Filters。 |
| 许可证 | GPL-3.0。修改/再分发允许，须同样 GPL-3.0＋署名。 |
| 覆盖 | 网络层广告 SDK 与服务器通信拦截：摇一摇广告、订阅号文中/文末广告流、自动播放广告视频、电视盒子开机广告；自称截至 2026-09 可拦截“提瓦特大陆”（米哈游游戏社区语境，泛指国内主流 App 生态）九成以上广告 SDK 内容。分四档订阅：完整防护（广告＋隐私＋不受欢迎）、纯广告、广告＋不受欢迎、广告＋隐私；“不受欢迎”含强制更新、P2P/PCDN、推送、云控下发。 |
| 实现方式 | Adblock 语法主文件＋多格式导出（Filters/ 目录：AdGuard、hosts、Mosdns、ClashMeta、Quantumult X、Surge、Shadowrocket 等）。**域名/URL 级拦截，无响应体改写**——只能拦掉整个广告请求，拦不掉与正常内容混在同一响应的内置广告。 |
| 兼容性 | 有 Shadowrocket/Clash 等格式导出，域名列表可直接转为 Shadowrocket RULE-SET（REJECT）；但无 .sgmodule、无 JQ/JS。 |
| 可吸收价值 | **高，是 §5.3 中最适合 Shadowrocket 域名层的基础库**：① 国内广告 SDK 针对性强（摇一摇、开屏 SDK、信息流广告域），与 Van 的国内 App 场景最贴合；② 体积可控（作者刻意控制规模，区别于动辄数十万条的列表），符合“不无脑合并大库”的约束；③ 四档分类（广告/隐私/不受欢迎）天然支持增量筛选——先取“纯广告”档，再按需加隐私档；④ 已被 AdGuard 官方收录，质量有外部背书。 |
| 不建议集成的理由 | ① 域名层只能解决“整个请求就是广告”的情况，内置/混排广告仍需 §5.2 的响应改写模块，二者不可互相替代；② “九成以上”的说法是作者自述、无独立验证口径，不可当作承诺引用；③ 个人项目随缘维护，更新节奏不如 AdGuard/hagezi 稳定。 |

来源：https://github.com/TG-Twilight/AWAvenue-Ads-Rule

### 5.3-3 privacy-protection-tools/anti-AD

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-08；创建于 2015-10-22（本批最老），2,266 次提交，11,031 stars。GitHub Actions 自动构建。 |
| 原始性 | **聚合＋自研构建**。自述方法论：合并各大 hosts/ad filter/adblock 列表去重，再做抽象化（剔除失效域名、easylist 优化模糊匹配、黑白名单机制）。上游致谢含 AWAvenue（秋风）、AdguardFilters、EasyList、v2fly/domain-list-community、neohosts、yhosts（已停更）等。 |
| 许可证 | **MIT**（仓库 LICENSE）。本批唯一 MIT 许可的库——修改/再分发最宽松，只需保留版权声明；与 GPL-3.0 项目并存无冲突。 |
| 覆盖 | 中文区广告域名＋隐私（日志收集、大数据统计）站点；电视盒子广告、App 内置广告域名；提供 dnsmasq、AdGuard、Pi-Hole、Surge、Clash、smartdns、sing-box、mihomo 等 10 余种格式。 |
| 实现方式 | 纯域名列表（PHP 构建脚本生成多格式导出）；Surge 格式（anti-ad-surge.txt / surge2.txt DOMAIN-SET）可直接用于 Shadowrocket RULE-SET；**无响应体改写、无 JQ/JS**。 |
| 兼容性 | Surge/DOMAIN-SET 格式与 Shadowrocket 兼容（RULE-SET 引用）；DNS 层格式（dnsmasq/AdGuardHome）适用于 NAS/路由器侧，不适用于 Shadowrocket 本体。 |
| 可吸收价值 | 高：① MIT 许可最友好，是唯一可无摩擦并入自有仓库的基础库；② 中文区命中率定位明确，与秋风规则互补（anti-AD 更偏“合并去重后的大而全”，秋风更偏“精选小而精”）；③ 多格式导出，Surge 版可直接转 Shadowrocket 规则集。 |
| 不建议集成的理由 | ① 聚合本质决定了它与上游（秋风、AdGuard、EasyList）高度重叠，全量并入等于重复合并；② 域名层无法处理内置/混排广告；③ 构建脚本是 PHP 且历史版本说明停留在 v4.5.2（2022-12-15），README 版本历史更新滞后于实际提交，需以提交记录为准。只建议取其 Surge/DOMAIN-SET 格式中、与秋风规则去重后的**中文广告域名差集**。 |

来源：https://github.com/privacy-protection-tools/anti-AD

### 5.3-4 AdguardTeam/AdguardFilters

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-09；创建于 2014-08-05，236,920 次提交（本批最高），4,656 stars。AdGuard 官方维护，过滤器工程师审核制。 |
| 原始性 | **原创（官方）**。AdGuard 与 uBlock Origin 等的内容过滤规则源库；分 Base、Chinese、Mobile、Spyware、Social、Annoyances、TrackParam、MailTracking 等十余个分 filter，各含 sections。 |
| 许可证 | GPL-3.0。 |
| 覆盖 | 全球＋分语言：广告脚本/图片/文字广告、前贴片/中贴片视频广告、弹窗、反广告拦截对抗、追踪器、社交组件、Cookie 提示、邮件追踪；Chinese Filter 覆盖中文站广告。 |
| 实现方式 | AdGuard 扩展语法（Adblock Plus 语法超集，含 `##` 化妆规则、`$domain`、`$important` 等修饰符）与 **CSS/DOM 化妆规则（cosmetic filtering）**。**大量规则是浏览器专用**：元素隐藏（`##.ad-banner`）、CSS 注入、脚本注入（scriptlet），这些在 Shadowrocket 网络层**完全无法执行**。只有其中“屏蔽广告服务器域名/URL”的网络规则子集可转域名规则。 |
| 兼容性 | **不直接兼容 Shadowrocket**。可用部分仅限：域名/URL 网络规则 → 转 DOMAIN/URL-REGEX；化妆规则、scriptlet、反广告拦截脚本全部不可用。 |
| 可吸收价值 | 中：① Chinese Filter 与 Mobile Ads Filter 是中文移动广告域名的权威来源之一，可作秋风/anti-AD 的对照与补集；② 规则质量最高（工程师审核＋自动化复现），误杀率低；③ 其“广告服务器域名”子集是 DNS 层规则的优质上游（AdGuardSDNSFilter 即由此派生）。 |
| 不建议集成的理由 | ① 绝大部分内容是浏览器化妆规则，硬搬进 Shadowrocket 是无效载荷；② 体量巨大（23.7 万提交的持续累积），全量吸收违反约束；③ 需先做“网络规则 vs 化妆规则”的二分筛选，只取前者。 |

来源：https://github.com/AdguardTeam/AdguardFilters

### 5.3-5 AdguardTeam/AdGuardSDNSFilter

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-09；创建于 2018-08-30，1,608 次提交，1,450 stars。AdGuard 官方维护，AdGuard Home 与公共 AdGuard DNS 的默认过滤器。 |
| 原始性 | **派生（合成）库**。由 AdGuard Base/Tracking/Mobile/Chinese 等 filter 与 EasyList/EasyPrivacy（含 EasyList China）等**简化合成**，专为 DNS 层过滤优化；附构建脚本（yarn build → Filters/filter.txt）。 |
| 许可证 | GPL-3.0。 |
| 覆盖 | 广告服务器域名、追踪服务器域名、挖矿域名、白名单例外（防误杀）、分语言广告域；另有 Popup Hosts filter（拦截强制弹窗域名并重定向到提示页）。 |
| 实现方式 | 纯域名列表（Adblock 基础语法，`||domain^` 形态），DNS 层拦截。**无响应改写、无化妆规则**。 |
| 兼容性 | 域名列表可直接转 Shadowrocket RULE-SET（REJECT）；但定位是 DNS 层（AdGuard Home/DNS），在 Shadowrocket 里等价于一条域名黑名单。 |
| 可吸收价值 | 中：① 已是“多源合成＋去重＋简化”的成品，省去自行合并 AdGuard＋EasyList 的工作；② 含例外（exception）清单，误杀控制优于裸域名列表；③ 与 anti-AD/AWAvenue 同属域名层，三者可做差集对照。 |
| 不建议集成的理由 | ① 与 AdguardFilters、EasyList 是同一血缘的再包装，与 anti-AD、秋风高度重叠，全量并入即重复合并；② 国际通用为主，中文广告 SDK 的针对性不如秋风/anti-AD；③ DNS 层定位意味着它解决不了任何内置/混排广告。只建议作为“国际广告域名”的对照源，而非主力。 |

来源：https://github.com/AdguardTeam/AdGuardSDNSFilter

### 5.3-6 hagezi/dns-blocklists

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-09；创建于 2022-04-25，仅 34 次提交（提交少是因为列表由自动化流程生成、集中推送），29,574 stars（本批最高）。 |
| 原始性 | **聚合＋自研**。以多个来源 blocklist 为起点，优化并扩展自有补充；sources.md 列出全部上游来源。分 Multi（Light/Normal/Pro/Pro++/Ultimate 五档，层层包含）、Fake、Pop-Up Ads、Threat Intelligence Feeds（TIF）、NRD/DGA、DynDNS、Badware、Most Abused TLDs、DNS Rebind、DoH/VPN/Tor 绕过、Native Tracker 等独立列表。 |
| 许可证 | GPL-3.0。 |
| 覆盖 | 全球广告、追踪、遥测、钓鱼、恶意软件、诈骗、挖矿、假站、弹窗广告、威胁情报；Multi PRO 约 233,308 条、Ultimate 约 274,185 条、TIF 约 815,512 条。**国际通用为主，中文广告 SDK 不是重点**。 |
| 实现方式 | 纯域名列表，五种格式（Adblock、DNSMasq、Wildcard Asterisk、Wildcard Domains、RPZ）。**无响应改写、无化妆规则**。另有 CNAME 优化（仅指向已被拦目标的域名会被剔除——注意：该优化假设过滤器跟随 CNAME 链，浏览器内容拦截器不跟随，Shadowrocket 同样不解析 CNAME 链，取用时需注意此差异）。 |
| 兼容性 | Adblock 格式可转 Shadowrocket RULE-SET；但无 Shadowrocket 原生形态。 |
| 可吸收价值 | 中低：① 威胁情报（TIF）与 Native Tracker（设备/OS 内置追踪器）是本批其他库少有的维度，可作隐私加固的补充源；② 五档分级（Light→Ultimate）是“按激进程度分层”的范本；③ Pro Mini（122,915 条）等 size-optimized 版适合移动端。 |
| 不建议集成的理由 | ① 体量最大（Ultimate 27 万条、TIF 81 万条），全量或多档并入直接违反“严禁无脑合并大型规则集”；② 国际通用，中文 App 广告命中率不如秋风/anti-AD；③ CNAME 优化假设与 Shadowrocket 行为不匹配，照搬会漏拦；④ 与 AdGuard/EasyList 同源重叠度高。只建议在隐私加固阶段取 TIF-mini 或 Native Tracker 做小范围补集，且须先做差集去重。 |

来源：https://github.com/hagezi/dns-blocklists

### 5.3-7 Loyalsoldier/surge-rules

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-08；创建于 2020-08-05，仅 47 次提交但 2,371 个 Release——规则由 GitHub Actions **每天 06:30（北京时间）自动构建**发布到 release 分支。 |
| 原始性 | **自动转换项目**。数据源为 Loyalsoldier/v2ray-rules-dat 与 v2fly/domain-list-community（Apple/Google 部分域名另引 felixonmars/dnsmasq-china-list，中国 IP 数据引 17mon/china_ip_list）；本身不原创规则，只做格式转换与发布。 |
| 许可证 | GPL-3.0。 |
| 覆盖 | **分流规则为主，广告只是其中一小部分**：direct/proxy/gfw/apple/icloud/google/tld-not-cn/private/cncidr/telegramcidr，以及 **reject.txt（广告域名列表）**。reject.txt 的广告域名源自 v2fly 社区列表，国际通用、中文针对性弱。 |
| 实现方式 | Surge DOMAIN-SET 与 RULE-SET 双形态；Surge 语法与 Shadowrocket 高度兼容（DOMAIN-SET 可直接作 RULE-SET 引用，REJECT 动作通用）。**纯域名/IP 规则，无响应改写**。 |
| 兼容性 | **与 Shadowrocket 兼容性最好的一档**（Surge 规则集语法基本可直接引用）。 |
| 可吸收价值 | 低（就广告净化目标而言）：① reject.txt 可作国际广告域名的又一对照源；② 其 direct/proxy/gfw 分流规则与本项目 §5.1 分流部分相关，不属于 §5.2/§5.3 的吸收范围（但可作分流规则的交叉参考）。 |
| 不建议集成的理由 | ① 本质是分流规则集，广告只是附带的一条 reject.txt，中文广告覆盖弱；② 与 AdGuard/EasyList/v2fly 同源，重复度高；③ 自动每日构建的发布模式与“自主维护、不直接订阅第三方动态规则”的目标相悖。只建议在需要国际广告域名补集时取 reject.txt 做差集对照。 |

来源：https://github.com/Loyalsoldier/surge-rules

### 5.3-8 easylist/easylist

| 维度 | 内容 |
|---|---|
| 维护状态 | 活跃。最后推送 2026-12-09；创建于 2016-05-15（项目本身更早），311,452 次提交，3,245 stars。维护者 Fanboy、MonztA、Khrin、Yuki2718。 |
| 原始性 | **原创（上游鼻祖）**。EasyList、EasyPrivacy、EasyList Cookie、Fanboy's Social/Annoyances/Notifications 的官方源库；是 AdGuard、anti-AD、AdGuardSDNSFilter、Loyalsoldier 等众多下游的共同上游。 |
| 许可证 | **双许可：GPL-3.0 或 CC BY-SA 3.0（任选其一）**，见 https://easylist.to/pages/licence.html；仓库内无 LICENSE 文件（GitHub API 返回 license: null），以官网许可证页为准。署名要求：“The EasyList authors (https://easylist.to/)”。外部引用文件可能另有许可。 |
| 覆盖 | 英文与国际站广告：广告脚本/图片/文字广告、前贴片/中贴片视频广告、联盟链接、弹窗、反广告拦截对抗；EasyPrivacy 覆盖分析、遥测、追踪像素、指纹、邮件追踪、CNAME 追踪器；Fanboy 列表覆盖社交组件、Cookie 提示、通知请求。**中文站覆盖弱**（中文部分主要靠 EasyList China 子列表，且已由 AdGuardSDNSFilter 等下游整合）。 |
| 实现方式 | Adblock Plus 语法；**大量化妆规则（`##` 元素隐藏、CSS 规则）与通用 URL 模式**，面向浏览器扩展（uBlock Origin、AdGuard、Adblock Plus、Brave 等）。**网络规则子集（广告服务器域名）可提取，化妆规则在 Shadowrocket 中不可用**。 |
| 兼容性 | **不直接兼容 Shadowrocket**。可用部分仅限域名/URL 网络规则；化妆规则、scriptlet、反广告拦截脚本全部不可用。 |
| 可吸收价值 | 中低：① 作为“上游的源头”，用于溯源与验证（当秋风/anti-AD/AdGuard 对某域名有分歧时，以 EasyList 为仲裁参考）；② EasyPrivacy 的追踪域名子集可作隐私规则的对照源；③ 双许可灵活（可选 CC BY-SA 3.0，规避 GPL 传染性顾虑）。 |
| 不建议集成的理由 | ① 浏览器专用内容占比极高，直接搬运是无效载荷；② 英文/国际站为主，与 Van 的国内 App 场景错位；③ 下游（AdGuardSDNSFilter、anti-AD）已将其网络规则子集整合过，再从源头取等于重复劳动。**不建议直接吸收，只作溯源与仲裁参考**。 |

来源：https://github.com/easylist/easylist ；许可证页：https://easylist.to/pages/licence.html

---

## HTTPDNS 专项说明

本次 15 个仓库中，**没有任何一个以 HTTPDNS 拦截为主**。核查结果：

- HTTPDNS（阿里云、腾讯云等厂商的 HTTP DNS 解析服务）是国内 App 绕过本地 DNS 的常用手段：App 通过 `httpdns.*`、`*.httpdns.*` 等接口直接拿 IP，域名黑名单（DNS 层）对其无效。
- 唯一有效的拦截点是**网络层**：在 Shadowrocket 规则中 REJECT 已知的 HTTPDNS 服务域名（如各厂商 HTTPDNS API 域名），或对特定 App 的 HTTPDNS 请求做 URL Rewrite/本地映射。
- 各库的实际情况：AWAvenue、anti-AD、hagezi 的域名列表中**可能包含少量 HTTPDNS 服务域名**（作为广告/追踪域名的一部分），但均未单列 HTTPDNS 专项，也未说明 HTTPDNS 覆盖情况；fmz200 等模块库的响应改写规则不涉及 HTTPDNS。
- 结论：HTTPDNS 需在后续实现阶段**单独立项**——先抓包确认 Van 常用 App 实际使用的 HTTPDNS 端点，再以少量精确 DOMAIN 规则手工维护，不可指望从上述任一库“顺带”获得完整覆盖。盲目 REJECT 通用 HTTPDNS 域名有误杀风险（部分 App 的正常功能依赖同一 HTTPDNS 通道），须逐 App 验证。

---

## 重叠分析

### 1. 血缘图（谁抄谁 / 谁是上游）

```
EasyList / EasyPrivacy ──┬──> AdguardFilters ──┬──> AdGuardSDNSFilter
                          │                      │
                          ├──> anti-AD ──────────┤（anti-AD 亦直接引用 EasyList）
                          └──> Loyalsoldier ────┘（经 v2fly 社区列表）
AWAvenue（秋风）─────────┬──> anti-AD（致谢上游之一）
                          └──> AdGuard 官方列表（已被收录）
blackmatrix7（已归档）──┬──> fmz200（鸣谢）
                          ├──> R-Store（鸣谢）
                          └──> LOWERTOP 索引
fmz200 ──> osuphi（开屏子集派生）
iab0x00 ──> LOWERTOP 索引、akiralereal 对照
hagezi ──> 多源聚合（与 AdGuard/EasyList 同源重叠）
```

### 2. 重复率定性评估（判断依据：README 自述的来源声明＋致谢名单＋文件形态对照）

| 组合 | 重叠程度 | 依据 |
|---|---|---|
| fmz200 vs R-Store | **很高**（同批作者、同批规则，App 数 538 vs 535 高度重合） | 两库鸣谢名单重叠 10 人以上；R-Store 自述以神机 Lite 为基础整合，fmz200 亦收录同批作者规则 |
| fmz200 vs osuphi | **osuphi 是 fmz200 的真子集**（163 条开屏规则全部源自 fmz200） | osuphi README 明文声明来源 |
| fmz200 vs blackmatrix7 | **高**（fmz200 鸣谢 blackmatrix7；黑库是早期共同上游） | 鸣谢＋时间线（黑库 2020 年建库早于 fmz200） |
| LOWERTOP vs cynizy | **100%**（fork 镜像） | GitHub fork 标记 |
| AWAvenue vs anti-AD | **中高**（anti-AD 致谢秋风为上游；但 anti-AD 还合并了 AdGuard/EasyList 等更多源） | anti-AD README Special Thanks 首条即 AWAvenue |
| anti-AD vs AdGuardSDNSFilter | **中高**（两者都合成 AdGuard＋EasyList；anti-AD 另加秋风等中文源） | 两者 README 的来源清单对照 |
| AdguardFilters vs AdGuardSDNSFilter | **SDNSFilter 是 Filters 的派生子集** | SDNSFilter README 明文列出其合成来源 |
| AdguardFilters vs EasyList | **中**（SDNSFilter 同时引用两者；两者在广告服务器域名上有交集，但 AdGuard 有大量自有规则） | SDNSFilter 的结构清单同时列出 AdGuard 与 EasyList 各 filter |
| hagezi vs AdGuard/EasyList/anti-AD | **中高**（同源多源聚合；hagezi 另有 TIF/Native Tracker 等独有维度） | hagezi sources.md＋列表结构对照 |
| Loyalsoldier reject.txt vs 上述域名库 | **中**（v2fly 社区列表与 AdGuard/EasyList 有交集，但来源路径不同） | Loyalsoldier README 来源声明 |
| iab0x00 vs akiralereal | **中**（YouTube/Spotify 同类模块，目标接口相同，实现各自独立） | 两库 README 的模块清单对照 |
| iab0x00 vs fmz200 | **低–中**（iab0x00 的 JQ 模块是独立实现；fmz200 的合集可能收录了同类规则，但作者与写法不同） | 模块作者标注对照 |

### 3. 适用范围分层（DNS 层 vs 浏览器内容过滤 vs 响应改写）

| 层 | 包含内容 | 在 Shadowrocket 中的可用性 |
|---|---|---|
| **DNS/域名层**（REJECT 整个域名） | AWAvenue、anti-AD、AdGuardSDNSFilter、hagezi、Loyalsoldier reject.txt、AdguardFilters/EasyList 的“广告服务器域名”子集 | ✅ 直接可用（转 RULE-SET）。只能拦“整个请求就是广告”的情况 |
| **响应改写层**（MITM ＋ JQ/JS/URL Rewrite，改响应体） | fmz200、iab0x00、R-Store、osuphi、akiralereal 的模块 | ✅ Shadowrocket 原生（.sgmodule/JQ）或转换后可用。唯一能处理内置/混排/开屏广告的手段 |
| **浏览器内容过滤层**（CSS/DOM 化妆规则、元素隐藏、scriptlet） | AdguardFilters 的大部分、EasyList 的大部分 | ❌ **在 Shadowrocket 中完全不可用**。不得当作网络规则吸收 |
| **分流层**（非广告） | Loyalsoldier direct/proxy/gfw、iab0x00 的 AI/Apple/Google 分流、LOWERTOP 的 Wi-Fi Calling/Emby 等 | 与 §5.2/§5.3 无关，归 §5.1 分流部分处理 |

**关键结论**：域名层与响应改写层是**互补**关系，不是替代关系——域名层覆盖广告 SDK/追踪域，响应改写层覆盖开屏/信息流/内置广告；浏览器化妆规则与两者都**不重叠**（直接丢弃，不参与去重计算）。

---

## 安全与性能提示

| 风险点 | 涉及仓库 | 说明 |
|---|---|---|
| 远程动态脚本（模块引用外站 JS，更新即改行为） | fmz200（含 cookie/签到脚本）、blackmatrix7（MagicJS 脚本）、R-Store、LOWERTOP 索引的第三方模块 | 凡模块内 `script-path` 指向非自有仓库的，一律视为不可信；本项目只收固定到自有仓库的脚本（参考 akiralereal 的镜像＋哈希固定做法，但本项目要求独立重写而非镜像） |
| eval / 混淆代码 | 本次未逐行审计任何脚本（约束：不下载、不运行代码），无法逐项确认；fmz200、blackmatrix7 的签到/cookie 脚本是历史上最常见的混淆与外联高发区 | 后续吸收任何 JS 前必须逐行读源码，拒绝含 `eval`、`new Function`、混淆变量名、向非目标域名发请求的脚本 |
| 隐藏网络请求（脚本上报数据、偷跑流量） | 同上；另有 LOWERTOP 的“私库访问模块”（注入 GitHub Token）、“京东比价模块”（需获取慢慢买 cookie） | 凡涉及 Token/cookie 捕获的模块一律不吸收；私库 Token 注入模块与本项目无关且高危 |
| 规则集体积过大导致匹配性能下降 | hagezi Ultimate 27 万条、TIF 81 万条、AdguardFilters 全量、anti-AD 全量 | Shadowrocket 每次请求都要过规则表，十万级以上规则集在 iOS 上有可感知的匹配开销与内存占用；只取精选子集，单条规则集控制在千级 |
| 误杀面 | 合集类模块（fmz200 538 款、R-Store 680 项、奶思/zirawell 合集） | LOWERTOP README 已警告“合集类模块可能存在误杀、兼容性、稳定性问题”；osuphi 的做法（精确主机＋保护正常请求测试）是正确范式 |
| 许可证传染风险 | 多数库 GPL-3.0；blackmatrix7 GPL-2.0（与 GPL-3.0 不兼容）；iab0x00、LOWERTOP、cynizy 无许可证（默认保留全部权利） | VanXQ/sr-moudules 若定为 GPL-3.0：GPL-3.0 来源可并入（须同样 GPL-3.0＋署名）；GPL-2.0 来源**不可**直接并入；无许可证来源**不可**直接复制，只能参考思路重写；MIT（anti-AD）可自由并入 |
| 归档/停更风险 | blackmatrix7（已归档）、cynizy fork（停滞 7 个月） | 不作为吸收对象，只作溯源参考 |
| 自动同步管道风险 | osuphi（每日 Actions 拉上游）、Loyalsoldier（每日自动构建） | 自动拉取＝把上游变更未经审阅地带入，与“审计后独立重写”冲突；只学方法，不接管道 |

---

## 推荐的增量筛选方向

按“先域名层打底、再响应改写攻坚、逐 App 验收”的顺序，不合并大库：

1. **域名层打底（第一批）**：以 **AWAvenue 纯广告档**为主（体积可控、中文 SDK 针对性强），用 **anti-AD Surge 格式**做差集补漏（只取秋风没有的中文广告域名，MIT 许可无摩擦）。两者去重后预计为千级规则，可直接转为一条 Shadowrocket RULE-SET（REJECT）。AdGuardSDNSFilter、hagezi、Loyalsoldier reject.txt 只作差集对照，不直接并入。
2. **开屏专项（第二批）**：学 **osuphi 的筛选方法论**（精确开屏端点＋保护正常请求测试＋Coverage 清单），以 **fmz200 为规则来源**逐 App 筛选，先做 Van 最常用的 5–8 个 App（淘宝、京东、美团、哔哩哔哩、微博、知乎等），每 App 独立验收后再入库存档。
3. **单 App 响应改写（第三批）**：以 **iab0x00 的 JQ 模块**为实现范本（滴滴、小红书、微博、YouTube、B 站国际版），**参考思路、独立重写**——因其无许可证，不可原样复制；同步对照 **akiralereal** 的 YouTube/Spotify 实现做交叉验证。Maasea 的 YouTube 模块（LOWERTOP 索引有链接）亦为对照源。
4. **隐私加固（第四批，可选）**：AWAvenue 的隐私档、hagezi 的 TIF-mini / Native Tracker 做小范围补集，须先做差集去重并逐条评估误杀。
5. **HTTPDNS（单独立项）**：不从任何库取现成规则；抓包确认 Van 常用 App 的 HTTPDNS 端点后手工维护少量精确 DOMAIN 规则，逐 App 验证。
6. **明确不做的事**：不全量并入 fmz200（538 款）、R-Store（680 项）、hagezi Ultimate/TIF、AdguardFilters 全量、EasyList 全量；不订阅任何第三方动态 .module/.list；不复制 iab0x00/LOWERTOP 的无许可证内容；不碰 blackmatrix7（已归档＋GPL-2.0）；不吸收 cookie/签到/Token 类脚本；浏览器化妆规则（`##` 元素隐藏、scriptlet）一律丢弃。

---

## 方法与局限声明

- 本调研基于 2026-12-10 当日实际访问的 GitHub API 元数据与各仓库主页 README 全文；未下载、未运行任何上游代码，因此**未做逐行脚本审计**，安全提示中关于 eval/混淆/隐藏请求的判断为“风险点提示”而非“已确认存在”。
- 各库之间的重复率为**定性判断**，依据为 README 自述的来源声明、致谢名单与文件形态对照，未做逐条规则的程序化去重比对（那是后续筛选阶段的工作）。
- “最近有意义的提交”以 GitHub API `pushed_at` 为准；个别仓库（如 hagezi、Loyalsoldier）提交次数少但由自动化流程集中推送，推送频率不等于人工维护强度，已在表中注明。
- EasyList 仓库内无 LICENSE 文件，其许可依据为官网许可证页（GPL-3.0 或 CC BY-SA 3.0 双许可）。
- 本文件只做调研，不构成任何吸收、复制或发布的授权决定；后续每条规则的吸收仍须按任务书 §5.4 审计流程逐项执行。
