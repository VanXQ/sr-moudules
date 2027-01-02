# Van Shadowrocket 场景配置与模块化去广告系统

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](./LICENSE)

自用 Shadowrocket 完整方案：以**三档网络场景配置**承接分流、NAS/Tailscale 组网、AI 固定出口与邮件容灾，配合**按应用独立开关的编译期优化去广告与增强组件**实现按设备、按 App 的精细启停与极低功耗运行。生产脚本与模块全部托管在本仓库，Shadowrocket 直接订阅 Raw 链接即可。自有代码采用 [MIT + No Capture License (`MITNC-1.1`)](./LICENSE)（Source-Available），第三方上游资源均保留各自原许可证（详见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)）。

> **双分支订阅来源（互不覆盖）**：
> - **三档场景配置**：来自 [`codex/scene-configs`](https://github.com/VanXQ/sr-moudules/tree/codex/scene-configs)（由 `src/scenes/` 单一真源编译生成 `configs/在家.conf`、`configs/出门.conf`、`configs/出境.conf`）
> - **去广告与增强模块及托管脚本**：来自 [`dev/v2-rebuild`](https://github.com/VanXQ/sr-moudules/tree/dev/v2-rebuild)（由 `src/lib/lossless.js` 与 `src/modules/apps/` 编译生成 `modules/apps/Van-App-*.sgmodule` 与 `scripts/*`，配合 `Van-Base`、`Van-YouTube`、`Van-Enhance`、`Van-Enhance-AntiFake`、`Van-Enhance-UrlClean`、`Van-WeatherKit` 与加固备用 `modules/*.srmodule`）
> - 场景分支历史继承的旧模块文件指向早期 `main`，**所有模块订阅一律以 `dev/v2-rebuild` 为准**。

---

## 一、核心需求与分流能力全景

| 维度 | 核心需求 | 实现方式与分流能力 | 对应文件 / 规则位置 |
|---|---|---|---|
| **三档场景自动适配** | 在家、出门、出境无缝切换，不手动改规则 | `在家.conf`（境内直连 + 境外代理 + 家中局域网 NAS 直连）、`出门.conf`（境内直连 + 境外代理 + 全量经 Tailscale 回连家庭）、`出境.conf`（`FINAL,DIRECT` 默认直连，保留 AI 固定出口与 Tailscale 回连）；由 `src/scenes/` 单一真源编译生成，消除 96.3% 手工重复 | `src/scenes/` → `configs/在家.conf`、`出门.conf`、`出境.conf` |
| **家庭 NAS、Mac 与内网自托管服务** | 在家走局域网直连免绕行，出门/出境自动回连，内网 Web UI 与移动端回连均稳定可用 | 公开三档场景仅保留通用 Tailscale 规则（`*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 走 `TAILSCALE`，优先局域网 P2P）与通用 RFC 1918 局域网直连；具体私有主机映射由本机 iCloud 私有模块 `Local-NAS-Host.sgmodule` 提供（公开 `[Host]` 仅留 RFC 5737 注释示例 `nas.example.lan = 192.0.2.10`） | 三场景 `[General]`、`[Host]` 与 `[Rule]` 首段 |
| **自建 VPS 与 EasyTier** | SSH 不超时、EasyTier 组网不退化中转 | 公开配置保留通用 `DST-PORT,11010,DIRECT` 保障 EasyTier 直连；自建公网节点 `/32` 直连与跳过代理项由本机私有模块维护 | `在家.conf` / `出门.conf` `[Rule]` |
| **AI 固定出口防风控** | OpenAI / Claude / Gemini / Antigravity / Meta AI (Muse) / Grok (xAI) / Cursor (Anysphere) 与 Cloudflare Turnstile 不随日常节点跳 IP | 单美区固定出口极简架构：纯手动可见 `select` 策略组 `AI-US`（默认 `美国 01-优化-GPT`，左侧边界正则排除 `AUS-`/`RUS-` 误收录，**绝不后台自动切 IP**）；`在家`/`出门` 全部 AI 服务（含 `x.ai`、`grok.com`、`grok.x.com`、`cursor.{sh,com}`、`anysphere.{co,inc}` 与 Turnstile 挑战域）直走 `AI-US`；`出境` 增加外层 `AI = select, AI-US, DIRECT`（默认 `AI-US` 防港澳/禁区/跳区风控，身处支持地区可一键切 `DIRECT`）；`play.googleapis.com` 遥测拦截与 `youtubei.googleapis.com` 隔离排在 `googleapis.com` 之前 | 三场景 `[Proxy Group]` & `[Rule]` AI 专段 |
| **全邮箱稳定收发** | 国内/企业邮箱不因代理断流，Gmail 绕开优化线封 587 端口 | 北交、新大、163、QQ、Outlook 显式 `DIRECT` 并连同 iCloud Mail 加入 `always-real-ip`；`imap.gmail.com` 随 `AI-US`；`smtp.gmail.com` 走隐藏容灾组 `Mail-SMTP`（`美国 01 \| AnyTLS` → `美国 02 \| AnyTLS` → `US-Fixed-03`）；出境时邮箱默认直连 | `在家.conf` / `出门.conf` `[Proxy Group]` & 邮件段 |
| **Apple 服务高速直连与按需代理** | 系统更新、iCloud、推送（APNs）原生直连防长连接超时，受限服务走代理 | `apple.com`、`icloud.com`、`mzstatic.com`、`cdn-apple.com` 及 `17.0.0.0/8`、`2620:149::/32` 直连；`*.push.apple.com`、`*.push-apple.com.akadns.net` 加入 `always-real-ip` / `skip-proxy` 且 `17.0.0.0/8`、`2620:149::/32` 加入 `tun-excluded-routes` 实现 Apple Push (APNs) TUN 绕过防长连接空闲超时；前置例外将 `apple.news`、`weatherkit.apple.com`、`tv.apple.com`、`developer.apple.com`、`testflight.apple.com`、`mask*.icloud.com` 分流至 `PROXY`（严禁进入 `always-real-ip`/`skip-proxy`） | 三场景 `[General]` 与 `在家.conf` / `出门.conf` Apple 例外与直连段 |
| **境内外日常与开发分流** | 减少 DNS 污染、加速国内访问、GitHub/Meta/X/海外开发顺畅 | 显式直连 WeChat / DingTalk / NetEase 外部规则集（均带 `no-resolve`）+ `China_Domain.list` + `.cn` + `GEOIP,CN,DIRECT`（外部列表均钉死验证通过的 Commit SHA，国内直连走 `223.5.5.5` / `119.29.29.29`）；显式代理 GitHub / Cloudflare / Stripe / Meta & Facebook / X & Twitter 全系（含 `twimg.com`/`pscp.tv`/`periscope.tv`/`x.com`/`twitter.com` 的 UDP/443 QUIC 退回 TCP 规则防移动端视频卡死）+ `Proxy_Domain.list` + `FINAL,PROXY`；前置 IP-CIDR 均带 `no-resolve` | `在家.conf` / `出门.conf` 规则中后段 |
| **编译期优化按应用去广告** | 可按单 App 一键开关规则、脚本与 MITM，极限降低发热与正则/JS 耗时 | 19 个现役模块 MITM 严格两两不交、0 死 MITM、0 不可达 HTTPS 规则、0 金融/安全 MITM；`tools/build_repo.py` 将 `src/modules/apps/` 自动按 `(Host, Action)` 合并为紧凑 Apple ICU 正则（238 → 92 条）；7 个 JSON 脚本共享由 `src/lib/lossless.js` 生成的线性词法无损编解码器 | `src/` → `Van-Base`、`modules/apps/Van-App-*.sgmodule`、`Van-YouTube`、`scripts/*` |
| **解耦高频主站与低频山寨的可选增强** | 常驻增强仅保留 12 域 MITM 极低负担，主站清洗与反山寨站按需独立开关 | 常驻轻量：`Van-Enhance`（Google CN 跳转 + 专用外链中转子域 + 微信拦截页卡片，仅 12 域 MITM）、`Van-WeatherKit`（苹果天气增强）；按需可选：`Van-Enhance-AntiFake`（51 个国内山寨官网 302 / 109 域 MITM）、`Van-Enhance-UrlClean`（B 站/少数派/简书/微博主站外链与追踪参数清洗 / 5 域 MITM）；备用流媒体：`BiliBili-Purify`、`BiliBili-Global`、`DualSubs-Netflix`、`DualSubs-Universal` | `Van-Enhance`、`Van-Enhance-AntiFake`、`Van-Enhance-UrlClean`、`Van-WeatherKit`、`modules/*.srmodule` |
| **Shift Left 门禁、原生基准与上游巡检** | 源头编译消除重复与漂移，CI 自动拦截发热/安全/隐私回归，手动一键审阅上游更新 | `tools/check_all.py` 串联 9 阶本地校验 + 跨分支 12 组联合矩阵 + `tools/verify_public_content.py` 全树防泄露门禁 + `tools/bench_native.py`（Apple JSC / ICU 原生基准）+ `tools/check_upstream.py` 只读上游巡检 | `tools/`、`tests/`、`.github/workflows/`、`AGENTS.md` |

---

## 二、双端推荐装配清单

### iPhone（按应用独立开关，共 18–20 个模块）
- **基础与私有映射（3）**：`本地解密证书`（私有本地模块）、`Local-NAS-Host`（私有 iCloud 模块，承接个人内网/Tailscale `[Host]` 与 VPS 直连）、`基础去广告`（`Van-Base`）
- **功能增强（3–5）**：`YouTube 净化`（`Van-YouTube`）、`外链直跳与微信直开`（`Van-Enhance`，仅 12 域 MITM）、`苹果天气增强`（`Van-WeatherKit`）；按需可选：`反山寨软件官网直达`（`Van-Enhance-AntiFake`，109 域 MITM）、`主站外链与分享参数清洗`（`Van-Enhance-UrlClean`，5 域 MITM）
- **按需 App 独立开关（12）**：小红书、美团点评、京东、微博、高德地图、抖音、滴滴出行、拼多多、淘宝系、闲鱼、携程、其它应用开屏
- **停用 / 按需启用**：`哔哩哔哩基础去广告`（iPhone 暂未启用）及 `modules/` 下 4 个备用流媒体模块（需要刷 B 站或看双语字幕时按需打开）

### Mac（极简桌面配置，共 6 个模块）
- `本地节点入口直连`（私有本地模块，不同步 GitHub：Cockpit Tools 内置 Mihomo 入口绕过 TUN + Muse 桌面端后台遥测拦截）
- `Local-NAS-Host`（私有 iCloud 模块，承接个人内网/Tailscale `[Host]` 与 VPS 直连）
- `本地解密证书`（私有本地模块）
- `基础去广告`（`Van-Base`）
- `哔哩哔哩基础去广告`（`Van-App-Bilibili`，纯零 MITM 防 P2P/HTTPDNS）
- `外链直跳与微信直开`（`Van-Enhance`——已剥离高频主站与 109 个低频山寨站，常驻仅 12 域 MITM）

---

## 三、场景配置（`codex/scene-configs`）

在 Shadowrocket「配置」页添加以下 Raw 链接；若启用「全局路由 → 场景」，请将对应场景重新绑定到最新下载的配置文件。节点、证书与内置 Tailscale 由 App 管理，三档统一开启内置 Tailscale 并关闭「始终使用 DERP」。

| 场景 | Raw 订阅链接 | NAS / Tailscale | 大陆与海外分流 | AI 固定出口与邮件 |
|---|---|---|---|---|
| **在家** | [configs/在家.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%9C%A8%E5%AE%B6.conf) | 通用 RFC 1918 局域网直连（`DIRECT` + `skip-proxy` + TUN 排除）；`*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 走 `TAILSCALE`；私有主机映射由本机私有模块 `Local-NAS-Host.sgmodule` 提供 | 境内规则 + 钉死 Commit SHA 的 `China_Domain` + `GEOIP,CN` 直连；境外规则 + `Proxy_Domain` + `FINAL,PROXY` | 单美区可见组 `AI-US`（默认 `美国 01-优化-GPT`，全 AI 域与 `imap.gmail.com` 统一走 `AI-US`）+ 隐藏 `Mail-SMTP`（`interval=3600`） |
| **出门** | [configs/出门.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E9%97%A8.conf) | 通用 Tailscale 规则优先回连家庭内网，配合本机私有模块 `Local-NAS-Host.sgmodule` 解析设备别名 | 同在家 | 同在家 |
| **出境** | [configs/出境.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E5%A2%83.conf) | 同出门 | 默认 `FINAL,DIRECT`（`1.1.1.1` / `8.8.8.8`，`dns-direct-system = false`） | `AI-US` + `AI`（`AI-US` / `DIRECT`，默认 `AI-US`，支持地区可一键切 `DIRECT`）；邮件默认直连 |

---

## 四、去广告与增强模块安装（`dev/v2-rebuild`）

### 核心去广告底座与按应用开关

```text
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
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Bilibili.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/apps/Van-App-Misc.sgmodule
```

### 常驻与按需功能增强模块（与去广告模块解耦）

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Enhance.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Enhance-AntiFake.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Enhance-UrlClean.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-WeatherKit.sgmodule
```

### 备用流媒体模块（平时关闭，用时打开，已全面加固）

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/BiliBili-Purify.srmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/BiliBili-Global.srmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/DualSubs-Netflix.srmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/DualSubs-Universal.srmodule
```

---

## 五、当前模块清单与精确规模（2026-12-30）

### 现役生产模块（19 个，全部自托管、MITM 两两不交、0 死 MITM、0 不可达 HTTPS 规则）

| 模块 | 中文名 | Rule | URL Rewrite | Body Rewrite (jq) | Script | Map Local | MITM | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `Van-Base.sgmodule` | 基础去广告 | 1,719 | — | — | — | — | 0 | 纯域名/IP 广告、SDK 与 HTTPDNS 拦截底座（零 MITM、零 UA/URL-REGEX、0 子集冗余） |
| `Van-YouTube.sgmodule` | YouTube 净化 | 23 | 1 | — | 3 | — | 3 | 油管去广告/PiP/后台播放；`ad_break`/`adsmeasurement` 收窄合一至 `youtubei.googleapis.com`；请求脚本零 Body 缓冲 |
| `Van-App-Douyin.sgmodule` | 抖音去广告 | 82 | 2 | — | 1 | — | 1 | 抖音/头条广告拦截与双门禁精准预检 `douyin-adblock.js`（清洁包 0.09 ms） |
| `Van-App-Weibo.sgmodule` | 微博去广告 | 116 | 9 | — | 2 | 6 | 12 | 微博开屏、零双序列化 `weibo_main.js`、QUIC 回退与编译合并正则 |
| `Van-App-Xiaohongshu.sgmodule` | 小红书去广告 | 13 | 4 | 16 | 1 | — | 13 | 6 组高频重叠接口迁入单轮无损 JSC（快 ~46×）；16 条 `jq` 全量 `try...catch` 容错 |
| `Van-App-Meituan.sgmodule` | 美团点评去广告 | 9 | 14 | — | — | 1 | 13 | 美团/大众点评开屏、弹窗与编译合并规则 |
| `Van-App-Didi.sgmodule` | 滴滴出行去广告 | 6 | 7 | 5 | — | 5 | 13 | 滴滴/嘀嗒净化（已移除 `poi.map.xiaojukeji.com` 等 2 个死 MITM） |
| `Van-App-Taobao.sgmodule` | 淘宝系去广告 | 83 | 14 | — | 1 | 1 | 11 | 淘宝/天猫/菜鸟/盒马净化（平衡主机正则自动合并 22→14，10 条 Map Local 合一） |
| `Van-App-JD.sgmodule` | 京东去广告 | 40 | 7 | — | 1 | 1 | 6 | 京东开屏、推广接口与 24.7× 快通预检 + 查表 Base64 `jd.js` |
| `Van-App-Pinduoduo.sgmodule` | 拼多多去广告 | 21 | 2 | — | 1 | 2 | 2 | 拼多多开屏、裸 IP HTTPDNS、QUIC 回退与 19→1 编译合并 Map Local |
| `Van-App-Goofish.sgmodule` | 闲鱼去广告 | — | 2 | 13 | — | 1 | 2 | 闲鱼首页、搜索、社区与圈子净化（零跨模块 MITM 耦合） |
| `Van-App-Ctrip.sgmodule` | 携程去广告 | 4 | 2 | — | — | 1 | 1 | 携程/去哪儿开屏与 `tripAds` 净化 |
| `Van-App-Amap.sgmodule` | 高德地图去广告 | 5 | — | — | — | 1 | 1 | 高德开屏、热词与 7→1 编译合并 Map Local + QUIC 回退 |
| `Van-App-Bilibili.sgmodule` | 哔哩哔哩基础去广告 | 2 | — | — | — | — | 0 | B 站防 P2P/HTTPDNS 底座（零 MITM，无漫画规则） |
| `Van-App-Misc.sgmodule` | 其它应用开屏去广告 | — | 3 | — | — | — | 3 | 零散第三方应用 OSS 开屏广告（已清 2 条死规则） |
| **去广告合计（15 模块）** | — | **2,123** | **67** | **34** | **10** | **19** | **81** | 编译期按平衡主机+动作自动合并，Apple ICU 扫描全面提速 |
| `Van-Enhance.sgmodule` | 外链直跳与微信直开 | — | 3 | — | 2 | — | 12 | 常驻轻量：Google CN 跳转、专用外链中转子域与微信拦截页直开卡片（零高频主站/低频山寨 MITM） |
| `Van-Enhance-AntiFake.sgmodule` | 反山寨软件官网直达 | — | 51 | — | — | — | 109 | 按需可选：51 个国内山寨软件代理站 302 跳转正版官网（默认关闭以省去 109 域常驻 MITM 与 27% ICU 扫描） |
| `Van-Enhance-UrlClean.sgmodule` | 主站外链与分享参数清洗 | — | — | — | 1 | — | 5 | 按需可选：B 站分享去追踪参数与少数派/简书/微博主站直跳（Mac 可关闭免高频主站 MITM） |
| `Van-WeatherKit.sgmodule` | 苹果天气增强 | 4 | — | — | 5 | — | 1 | 常驻可选：苹果天气 v2/v3 降水 / 预警 / AQI 增强（镜像 `NSRingo/WeatherKit v4.1.0`） |

### 备用流媒体模块（4 个，平时关闭、按需启用，已全面补齐超时/内存上限与去 Surge 专有语法）

| 模块 | 中文名 | Script | Map Local | MITM | 说明 |
|---|---|---:|---:|---:|---|
| `modules/BiliBili-Purify.srmodule` | B站去广告与界面增强 | 24 | 9 | 12 | 合并 `ADBlock v0.7.5` + `Enhanced v0.6.4`；PreferencePanes 样式/脚本已镜像入仓 |
| `modules/BiliBili-Global.srmodule` | B站港澳台漫游 | 19 | — | 8 | 仅追港澳台番剧时启用（已清除 Surge 专有指令与重名脚本） |
| `modules/DualSubs-Netflix.srmodule` | Netflix 双语字幕 | 3 | — | 2 | Netflix 双语字幕合成与翻译（已补 `max-size`/`timeout`） |
| `modules/DualSubs-Universal.srmodule` | 流媒体双语字幕 | 132 | — | 69 | Apple TV+ / Disney+ / Prime Video / Max 等（已移除广域 `s3.amazonaws.com` 与 Surge 专有段，全部脚本名唯一且带上限） |

---

## 六、关键演进与极限性能重构记录

### 2026-12-25 架构与性能极限重构（基于 Apple JSC / Apple ICU / Apple jq 原生实测）
- **热路径脚本革命性减负**：
  - `youtube.request.js` 移除 43.5 KB 死 Protobuf 运行时重写为 ~2 KB 纯 Header/缓存脚本，移除 `requires-body=1`/`binary-body-mode=1`（消除每次 `log_event` 最高 512 KB 请求体缓冲）；
  - 小红书 6 个高频重叠接口从高开销 `jq` 统一迁入单轮无损 `xiaohongshu.js`（消除 `jq + JSC` 双解析，400 条首页实测从 `~32.4 ms` 降至 `~0.7 ms`），剩余 16 条 `jq` 全量补齐 `try...catch $original` 与 `fromjson` 容错（476/476 模糊测试 0 崩溃）；
  - 新一代单一真源 `src/lib/lossless.js`（精准未引号数值快路径 + 单遍 `charCodeAt` 线性扫描 + `lossless.create()` 实例隔离）；
  - `weibo_main.js` 消灭双次全包 `stringify` 与无条件日志/存储读写；`douyin-adblock.js` 修复 `"is_ads":false` 误触发解析；`jd.js` 修正 `quickMarkers`（非广告快通提速 **24.7×**）与 `Int8Array` 查表 Base64（**4.46×**）。
- **编译期按 Host+Action 自动合并正则与 MITM 收敛**：
  - 引入 `tools/build_repo.py` 从人类可读的 `src/modules/apps/` 编译生成 `modules/apps/`（13 模块 238 → 115 规则，549/549 数学等价验证通过，Apple ICU 全量扫描延迟大幅下降）；
  - 清除 40 条无 MITM/被 Rule 遮蔽的死 HTTPS 规则、2 个滴滴死 MITM、修复小红书开屏脚本遮蔽与微信复制按钮 HTML 引号截断 Bug；
  - 将 `Van-Enhance` 拆出 `Van-Enhance-UrlClean.sgmodule`，Mac 端免除 `www.bilibili.com` 等 5 个高频主站全量 TLS 解密；全面加固 4 个备用 `.srmodule`。
- **Shift Left 9+1 阶门禁与目录治理**：
  - 现役测试统一收敛至 `tests/`，74 个历史 Phase 1–11 报告归档至 `docs/archive/audit-v1/`；
  - `tools/check_all.py` 集成编译零漂移、死 MITM/死 HTTPS/跨阶段遮蔽静态门禁、正则等价证明、92 项 BigInt、22 项 Enhance DOM 安全测试、536 项 `jq` 功能+模糊测试、98 项零副作用 Fail-open 与跨分支联合矩阵，并新增 `tools/bench_native.py` 原生基准。

---

## 七、一键自动化测试、原生基准与 CI

```sh
# 1. 重新编译单一真源（修改 src/ 后执行）
python3 -B tools/build_repo.py --build

# 2. 公开内容防个人路径/内网信息回流检查
python3 -B tools/verify_public_content.py

# 3. 模块分支一键全量验收（9 阶门禁全覆盖）
python3 -B tools/check_all.py

# 4. 附加三场景联合矩阵（10/10 全覆盖）
python3 -B tools/check_all.py --scenes-dir <codex-scene-configs-dir>

# 5. macOS 原生引擎基准（Apple JSC + Apple NSRegularExpression/ICU）
python3 -B tools/bench_native.py

# 6. 上游依赖版本/Commit 漂移只读巡检（也可在 GitHub Actions 手动触发 Upstream Dependency Drift Check）
python3 -B tools/check_upstream.py --self-test
python3 -B tools/check_upstream.py

# 7. 场景分支校验（在 codex/scene-configs 下运行）
python3 -B tools/build_scenes.py --check
python3 -B Audit/verify-scene-configs.py
python3 -B Audit/verify-scene-mutations.py
python3 -B tools/verify_public_content.py
```

---

## 八、故障排查、回滚与维护规矩

- **CA 证书与防写盘耗电**：所有 HTTPS MITM 依赖设备已安装并信任 Shadowrocket CA 证书；日常排障完毕后务必在 Shadowrocket「数据」页**关闭代理/DNS 日志记录**，避免后台 SQLite 高频写盘耗电。
- **单 App 排障**：哪个 App 出现异常或发烫，直接在 Shadowrocket 模块页关闭该 App 对应开关即可秒级隔离，不影响其他应用、NAS 或 AI 分流。
- **全停回退**：停用全部去广告模块后网络立刻退回纯场景主配置，Tailscale、EasyTier、NAS 与 AI 分流均不受影响。
- **诚实说明**：`youtube.response.js`（132 KB）与 `weatherkit` bundle 为上游编译产物，已固定版本托管于本仓库（且已清除外部 Worker 重定向与外链依赖）。
- **上游同步规矩**：详见根目录 [`AGENTS.md`](./AGENTS.md)。
