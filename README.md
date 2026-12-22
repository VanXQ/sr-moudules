# Van Shadowrocket 场景配置与模块化去广告系统

自用 Shadowrocket 完整方案：以**三档网络场景配置**承接分流、NAS/Tailscale 组网、AI 固定出口与邮件容灾，配合**按应用独立开关的模块化去广告与增强组件**实现按设备、按 App 的精细启停与低功耗运行。生产脚本与模块全部托管在本仓库，Shadowrocket 直接订阅 Raw 链接即可。

> **双分支订阅来源（互不覆盖）**：
> - **三档场景配置**：来自 [`codex/scene-configs`](https://github.com/VanXQ/sr-moudules/tree/codex/scene-configs)（`configs/在家.conf`、`configs/出门.conf`、`configs/出境.conf`）
> - **去广告与增强模块及托管脚本**：来自 [`dev/v2-rebuild`](https://github.com/VanXQ/sr-moudules/tree/dev/v2-rebuild)（`Van-Base`、`modules/apps/Van-App-*.sgmodule`、`Van-YouTube`、`Van-Enhance`、`Van-WeatherKit`、备用 `modules/*.srmodule` 与 `scripts/*`）
> - 场景分支历史继承的旧模块文件指向早期 `main`，**所有模块订阅一律以 `dev/v2-rebuild` 为准**。

---

## 一、核心需求与分流能力全景

| 维度 | 核心需求 | 实现方式与分流能力 | 对应文件 / 规则位置 |
|---|---|---|---|
| **三档场景自动适配** | 在家、出门、出境无缝切换，不手动改规则 | `在家.conf`（境内直连 + 境外代理 + 家中局域网 NAS 直连）、`出门.conf`（境内直连 + 境外代理 + 全量经 Tailscale 回连家庭）、`出境.conf`（`FINAL,DIRECT` 默认直连，保留 AI 固定出口与 Tailscale 回连） | `configs/在家.conf`、`出门.conf`、`出境.conf` |
| **家庭 NAS、Mac 与 Tinycast** | 在家走局域网直连免绕行，出门/出境自动回连，Orca 手机端与 Tinycast 均稳定可用 | 统一别名 `van.hwnas`（在家 `192.168.10.2` / 在外 `100.121.41.99`）与 `van.macbook`（在家 `192.168.10.3` / 在外 `100.108.164.56`）在在家 `[Host]` 直连局域网并进 `skip-proxy`/`tun-excluded-routes`；三档均放行 `*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 走 `TAILSCALE`（优先局域网 P2P；Tinycast Web UI 固定 `https://hwnas.tailb2c131.ts.net:18081`） | 三场景 `[General]`、`[Host]` 与 `[Rule]` 首段 |
| **自建 VPS 与 EasyTier** | SSH 不超时、EasyTier 组网不退化中转 | 自建公网节点 IP（`8.140.212.247/32`、`65.52.162.105/32`）加入 `skip-proxy`、`tun-excluded-routes` 与前置 `DIRECT,no-resolve` | `在家.conf` / `出门.conf` `[General]` & `[Rule]` |
| **AI 固定出口防风控** | OpenAI / Claude / Gemini / Antigravity / Meta AI (Muse) 不随日常节点跳 IP | 纯手动 `select` 策略组（**绝不后台自动切 IP**）：`AI-US`（默认 `美国 01-优化-GPT`，左侧边界正则排除 `AUS-`/`RUS-` 误收录）、`AI-JP`（默认 `日本 02-大厂优化-GPT`）、`AI-Google`（Google/Gemini/Antigravity/Gmail 收信）、`AI-Claude`（Anthropic/Claude）；ChatGPT/Codex 与 Meta AI/Muse（含实时语音域名）固定走 `AI-US`；`play.googleapis.com` 遥测拦截与 `youtubei.googleapis.com` 隔离排在 `googleapis.com` 之前 | 三场景 `[Proxy Group]` & `[Rule]` AI 专段 |
| **全邮箱稳定收发** | 国内/企业邮箱不因代理断流，Gmail 绕开优化线封 587 端口 | 北交、新大、163、QQ、Outlook 显式 `DIRECT` 并连同 iCloud Mail 加入 `always-real-ip`；`imap.gmail.com` 随 `AI-Google`；`smtp.gmail.com` 走隐藏容灾组 `Mail-SMTP`（`美国 01 \| AnyTLS` → `美国 02 \| AnyTLS` → `US-Fixed-03`）；出境时邮箱默认直连 | `在家.conf` / `出门.conf` `[Proxy Group]` & 邮件段 |
| **Apple 服务高速直连与按需代理** | 系统更新、iCloud、推送直连满速，受限服务走代理 | `apple.com`、`icloud.com`、`mzstatic.com`、`cdn-apple.com` 及 `17.0.0.0/8`、`2620:149::/32` 直连；前置例外将 `apple.news`、`weatherkit.apple.com`、`tv.apple.com`、`developer.apple.com`、`testflight.apple.com`、`mask*.icloud.com` 分流至 `PROXY` | `在家.conf` / `出门.conf` Apple 例外与直连段 |
| **境内外日常与开发分流** | 减少 DNS 污染、加速国内访问、GitHub/Meta/海外开发顺畅 | 显式直连 WeChat / DingTalk / NetEase 外部规则集 + `China_Domain.list` + `.cn` + `GEOIP,CN,DIRECT`（国内直连走 `223.5.5.5` / `119.29.29.29`）；显式代理 GitHub / Cloudflare / Stripe / Meta & Facebook 全系 + `Proxy_Domain.list` + `FINAL,PROXY`；前置 IP-CIDR 均带 `no-resolve` | `在家.conf` / `出门.conf` 规则中后段 |
| **按应用模块化去广告** | 可按单 App 一键开关规则、脚本与 MITM，不误伤银行/支付与安全浏览 | 全面收敛为单一真源模块化开关（已退役 `Van-ADBlock` / `Van-AppCleanup` / `Van-MapKit`）；17 个现役模块 MITM 严格两两不交；76+ 支付/银行/安全域名严禁 MITM；7 个 JSON 脚本共享字节一致的 `lossless` 长整数保真编解码 | `Van-Base`、`modules/apps/Van-App-*.sgmodule`、`Van-YouTube`、`scripts/*` |
| **可选体验与流媒体增强** | 按设备按需启停，不绑死去广告核心 | 常驻可选：`Van-Enhance`（外链直跳与防山寨）、`Van-WeatherKit`（苹果天气增强）；备用按需：`BiliBili-Purify`（去广告+界面增强合集）、`BiliBili-Global`（港澳台漫游）、`DualSubs-Netflix`、`DualSubs-Universal` | `Van-Enhance`、`Van-WeatherKit`、`modules/*.srmodule` |
| **Shift Left 门禁与防发热减负** | 源头消除重复与漂移，CI 自动拦截发热/安全回归 | `tools/verify_modules.py` + `tools/check_all.py` + GitHub Actions CI 自动拦截 `REJECT-DROP`、`walk()`、外链漂移、金融 MITM、`lossless` 分叉及重复规则；叠加 PR #18 A 档防发热减负 | `tools/`、`.github/workflows/ci.yml`、`AGENTS.md` |

---

## 二、双端推荐装配清单

### iPhone（按应用独立开关，共 17 个模块）
- **基础与证书（2）**：`本地解密证书`（私有本地模块）、`基础去广告`（`Van-Base`）
- **功能增强（3）**：`YouTube 净化`（`Van-YouTube`）、`外链直跳与防山寨`（`Van-Enhance`）、`苹果天气增强`（`Van-WeatherKit`）
- **按需 App 独立开关（12）**：小红书、美团点评、京东、微博、高德地图、抖音、滴滴出行、拼多多、淘宝系、闲鱼、携程、其它应用开屏
- **停用 / 按需启用**：`哔哩哔哩基础去广告`（iPhone 暂未启用）及 `modules/` 下 4 个备用流媒体模块（需要刷 B 站或看双语字幕时按需打开）

### Mac（极简桌面配置，共 5 个模块）
- `本地节点入口直连`（私有本地模块，不同步 GitHub：Cockpit Tools 内置 Mihomo 入口绕过 TUN + Muse 桌面端后台遥测拦截）
- `本地解密证书`（私有本地模块）
- `基础去广告`（`Van-Base`）
- `哔哩哔哩基础去广告`（`Van-App-Bilibili`，纯零 MITM 防 P2P/HTTPDNS）
- `外链直跳与防山寨`（`Van-Enhance`）

---

## 三、场景配置（`codex/scene-configs`）

在 Shadowrocket「配置」页添加以下 Raw 链接；若启用「全局路由 → 场景」，请将对应场景重新绑定到最新下载的配置文件。节点、证书与内置 Tailscale 由 App 管理，三档统一开启内置 Tailscale 并关闭「始终使用 DERP」。

| 场景 | Raw 订阅链接 | NAS / Tailscale | 大陆与海外分流 | AI 固定出口与邮件 |
|---|---|---|---|---|
| **在家** | [configs/在家.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%9C%A8%E5%AE%B6.conf) | `van.hwnas` → `192.168.10.2`、`van.macbook` → `192.168.10.3`（`DIRECT` + `skip-proxy` + TUN 排除）；其余 `*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 走 `TAILSCALE`（局域网 P2P 优先，供 Orca 手机端与 Tinycast 使用） | 境内规则 + `China_Domain` + `GEOIP,CN` 直连；境外规则 + `Proxy_Domain` + `FINAL,PROXY` | `AI-US` / `AI-JP` / `AI-Google` / `AI-Claude` + 隐藏 `Mail-SMTP`（587 容灾，`interval=3600`） |
| **出门** | [configs/出门.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E9%97%A8.conf) | `van.hwnas` → `100.121.41.99`、`van.macbook` → `100.108.164.56`，与 `*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 统一走 `TAILSCALE` | 同在家 | 同在家 |
| **出境** | [configs/出境.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E5%A2%83.conf) | 同出门 | 默认 `FINAL,DIRECT`（`1.1.1.1` / `8.8.8.8`，`dns-direct-system = false`）；暂未启用回国影音 | 同在家 AI 架构（`AI-Google`/`AI-Claude` 末位含 `DIRECT` 可选）；邮件默认直连 |

### 关键细节备忘
- **`van.hwnas` / `van.macbook` 与 Tinycast / Orca**：`van.hwnas` 与 `van.macbook` 仅对使用别名重新解析的连接生效（在家直连局域网，出门/出境走 tailnet）；若客户端校验 `*.ts.net` TLS 证书（如 **Tinycast Web UI 固定填写 `https://hwnas.tailb2c131.ts.net:18081`**），直接使用原 MagicDNS 即可，三档均通过 `TAILSCALE` 优先局域网 P2P。
- **AI 策略组细节**：
  - `AI-US` / `AI-JP` 为纯手动 `select`（绝不自动测速跳节点），正则自动纳入后续新增美/日节点并排除 `自动选择`/`剩余`/`到期`/`官网`，对 `US-`/`USA` 加左侧非字母边界避免误匹配 `AUS-*`/`RUS-*`。
  - `Meta AI / Muse`（`muse.ai`、`meta.ai`、`genai-*-realtime.facebook.com`、`graph/auth/accounts*.meta.com`、`graph/relay.fbpigeon.com`）固定走 `AI-US`；通用 Meta / Facebook 域名（`meta.com`、`facebook.com`、`facebook.net`、`fbcdn.net`、`fbpigeon.com`、`fburl.com`）在在家/出门显式走 `PROXY`。
  - `Mail-SMTP` 仅接管 `smtp.gmail.com`（587 端口），按 `美国 01 | AnyTLS` → `美国 02 | AnyTLS` → `US-Fixed-03` 顺序容灾（`interval=3600` 降频保电）；`imap.gmail.com` 随 `AI-Google` 同出口。
- **出境回国影音预留**：后续确认 NAS 出口节点后，可在 `出境.conf` 末尾按服务逐项添加 `TAILSCALE` 规则（候选：B 站、腾讯视频、爱奇艺、优酷、芒果 TV、网易云音乐、QQ 音乐）。

---

## 四、去广告与增强模块安装（`dev/v2-rebuild`）

> 已退役聚合产物 `Van-ADBlock.sgmodule`、`Van-AppCleanup.sgmodule` 与未使用的 `Van-MapKit.sgmodule`，统一采用**单一真源按应用独立开关**，关闭任意单个 App 即可同时停用其规则、脚本与 MITM。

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

### 常驻可选增强模块（与去广告模块解耦）

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Enhance.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-WeatherKit.sgmodule
```

### 备用流媒体模块（平时关闭，用时打开）

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/BiliBili-Purify.srmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/BiliBili-Global.srmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/DualSubs-Netflix.srmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/modules/DualSubs-Universal.srmodule
```

---

## 五、当前模块清单与精确规模（2026-12-22）

### 现役生产模块（17 个，全部自托管且 MITM 两两不交）

| 模块 | 中文名 | Rule | URL Rewrite | Body Rewrite (jq) | Script | Map Local | MITM | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `Van-Base.sgmodule` | 基础去广告 | 1,739 | — | — | — | — | 0 | 纯域名广告、SDK 与 HTTPDNS 拦截底座（零 MITM） |
| `Van-YouTube.sgmodule` | YouTube 净化 | 23 | 2 | — | 3 | — | 3 | 油管去广告、画中画、后台播放与 5 项界面参数开关 |
| `Van-App-Douyin.sgmodule` | 抖音去广告 | 82 | 29 | — | 1 | 1 | 1 | 抖音 / 头条开屏与 `douyin-adblock.js` 信息流过滤 |
| `Van-App-Weibo.sgmodule` | 微博去广告 | 116 | 21 | — | 4 | 22 | 12 | 微博开屏、信息流、QUIC 回退与新浪广告净化 |
| `Van-App-Xiaohongshu.sgmodule` | 小红书去广告 | 13 | 18 | 22 | 12 | — | 13 | 小红书单轮合并 jq、QUIC 回退与 `xiaohongshu.js` 净化 |
| `Van-App-Meituan.sgmodule` | 美团点评去广告 | 9 | 24 | — | — | 4 | 13 | 美团 / 大众点评开屏、弹窗与营销组件净化 |
| `Van-App-Didi.sgmodule` | 滴滴出行去广告 | 6 | 8 | 5 | — | 9 | 15 | 滴滴 / 嘀嗒开屏与带 `try...catch $original` 容错 jq |
| `Van-App-Taobao.sgmodule` | 淘宝系去广告 | 83 | 48 | — | 2 | 10 | 11 | 淘宝、天猫、菜鸟与盒马开屏与推广净化 |
| `Van-App-JD.sgmodule` | 京东去广告 | 40 | 12 | — | 1 | 1 | 6 | 京东开屏、推广接口与快通预检 `jd.js` |
| `Van-App-Pinduoduo.sgmodule` | 拼多多去广告 | 19 | 4 | — | 1 | 20 | 2 | 拼多多开屏、QUIC 回退与扫码取件页净化 |
| `Van-App-Goofish.sgmodule` | 闲鱼去广告 | — | 9 | 13 | — | 4 | 2 | 闲鱼首页、搜索、社区与圈子净化（已撤除订单页白名单） |
| `Van-App-Ctrip.sgmodule` | 携程去广告 | 4 | 4 | — | — | 1 | 1 | 携程 / 去哪儿开屏与 `tripAds` 净化 |
| `Van-App-Amap.sgmodule` | 高德地图去广告 | 5 | — | — | — | 7 | 1 | 高德开屏、搜索热词、气泡与 QUIC 回退 |
| `Van-App-Bilibili.sgmodule` | 哔哩哔哩基础去广告 | 2 | — | — | — | — | 0 | B 站防 P2P/HTTPDNS 底座（零 MITM，已移除漫画规则） |
| `Van-App-Misc.sgmodule` | 其它应用开屏去广告 | — | 5 | — | — | — | 3 | 零散第三方应用 OSS 开屏广告 |
| **去广告合计（15 模块）** | — | **2,141** | **184** | **40** | **24** | **79** | **83** | 全部 MITM 严格两两不交 |
| `Van-Enhance.sgmodule` | 外链直跳与防山寨 | — | 54 | — | 2 | — | 126 | 可选：山寨官网 302、外链去追踪直跳、微信拦截页卡片 |
| `Van-WeatherKit.sgmodule` | 苹果天气增强 | 4 | — | — | 5 | — | 1 | 可选：苹果天气降水 / 预警 / AQI 增强 |

- **YouTube 模块参数（安装后在模块详情页调整）**：屏蔽上传按钮 / 屏蔽选段按钮 / 屏蔽 Shorts 按钮 / 字幕翻译语言（`off` 或 `zh-Hans` / `zh-Hant` / `en` / `ja` 等，区分大小写）/ 启用调试模式。

### 备用流媒体模块（4 个，平时关闭、按需启用，外链已钉死发布版本号）

| 模块 | 中文名 | Script | Map Local | MITM | 说明 |
|---|---|---:|---:|---:|---|
| `modules/BiliBili-Purify.srmodule` | B站去广告与界面增强 | 24 | 9 | 12 | 合并 `ADBlock v0.7.5` + `Enhanced v0.6.4`，自带 `PreferencePanes` 网页设置面板，已移除 B 站漫画规则 |
| `modules/BiliBili-Global.srmodule` | B站港澳台漫游 | 19 | — | 8 | 仅追港澳台番剧与全区搜索时启用（Biliverse `v0.9.3`） |
| `modules/DualSubs-Netflix.srmodule` | Netflix 双语字幕 | 3 | — | 2 | Netflix 双语字幕合成与翻译（DualSubs `v0.6.1`/`v1.8.4`） |
| `modules/DualSubs-Universal.srmodule` | 流媒体双语字幕 | 135 | — | 71 | Apple TV+、Disney+、Prime Video、Max 等双语字幕（DualSubs `v1.8.4`） |

---

## 六、关键演进与防发热 / Shift Left 加固记录

### 1. 2026-12-22 架构瘦身、B 站去重与 Shift Left 门禁升级
- **退役未使用模块**：移除聚合产物 `Van-ADBlock.sgmodule`（全局去广告）、`Van-AppCleanup.sgmodule`（应用净化）与 `Van-MapKit.sgmodule`（苹果地图增强），全面收敛为单一真源按应用独立开关。
- **B 站去重（方案 A，无漫画规则）**：纯化 `Van-App-Bilibili.sgmodule` 为彻底零 MITM 底座；合并 `BiliBili-ADBlock` 与 `BiliBili-Enhanced` 为 `modules/BiliBili-Purify.srmodule`（修复重名脚本与 `PreferencePanes` 跨模块依赖，移除漫画规则）；保留 `BiliBili-Global.srmodule` 独立按需开启。
- **三场景配置加固（`codex/scene-configs`）**：新增 `van.macbook` 别名（在家 `192.168.10.3` / 在外 `100.108.164.56`）；`在家.conf` 补齐 `*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 走 `TAILSCALE` 解决家中 Orca 手机端连 Mac 落入 `PROXY`；`Mail-SMTP` 探活间隔由 `600s` 拉长至 `3600s` 减负保电；随 `Van-MapKit` 退役恢复 `*.ls.apple.com` 进 `skip-proxy` 并清除场景分支历史遗留的过期模块与脚本。
- **Shift Left 自动化门禁与 CI**：新增全量静态门禁 `tools/verify_modules.py`、统一入口 `tools/check_all.py`、GitHub Actions 工作流 `.github/workflows/ci.yml` 及仓库 `AGENTS.md`，将防 `REJECT-DROP`、防 `walk()`、全量 MITM 互不相交与金融黑名单、托管脚本存在性与无孤儿检查、7 脚本 `lossless` 字节一致性全部固化为 CI 强制拦截。

### 2. 2026-12-21 联合审计加固与 A 档防发热减负（PR #11–#18）
- **安全与保真加固**：恢复 Google/Apple/腾讯安全浏览；7 个自管 JSON 脚本接入词法级 `lossless` 长整数保真与无广告零改写透传；清理美团/滴滴/闲鱼/Adobe 等业务误伤；`AI-US` 正则边界加固并新增 Meta AI / Muse 走 `AI-US` 与 Facebook 显式 `PROXY`。
- **A 档防发热减负（PR #18）**：京东 `jd.js` 非广告样本快通提速 **16.2×**（5.35ms → 0.33ms）；小红书单轮合并 jq 并消灭递归 `walk()`；7 脚本升级单次解析 `lossless.parse`；QUIC 统一 `REJECT-NO-DROP`、WeatherKit 去除 `REJECT-DROP`、清理重复冲突重写。

---

## 七、一键自动化测试与 CI

修改任何模块或脚本后，运行统一校验入口（GitHub Actions CI 会在 PR 与特性分支推送时自动执行同等全套门禁）：

```sh
# 1. 模块分支一键全量验收（静态门禁 + BigInt 79/79 + jq 72/72 + iPhone 反馈 96/96 + 反馈模型 5/5）
python3 -B tools/check_all.py

# 2. 附加三场景联合矩阵（12/12 组合全覆盖）
python3 -B tools/check_all.py --scenes-dir <codex-scene-configs-dir>

# 3. 场景分支校验（在 codex/scene-configs 下运行）
python3 -B Audit/verify-scene-configs.py
python3 -B Audit/verify-scene-mutations.py
```

---

## 八、故障排查、回滚与维护规矩

- **CA 证书与防写盘耗电**：所有 HTTPS MITM 依赖设备已安装并信任 Shadowrocket CA 证书；日常排障完毕后务必在 Shadowrocket「数据」页**关闭代理/DNS 日志记录**，避免后台 SQLite 高频写盘耗电。
- **单 App 排障**：哪个 App 出现异常或发烫，直接在 Shadowrocket 模块页关闭该 App 对应开关即可秒级隔离，不影响其他应用、NAS 或 AI 分流。
- **全停回退**：停用全部去广告模块后网络立刻退回纯场景主配置，Tailscale、EasyTier、NAS 与 AI 分流均不受影响。
- **诚实说明**：`youtube.response.js`（132 KB）与 `weatherkit` bundle 为上游编译产物，已固定版本托管于本仓库（且已清除外部 Worker 重定向与外链依赖）。
- **上游同步规矩**：详见根目录 [`AGENTS.md`](./AGENTS.md)。合入上游更新前必须先 diff、固定 Commit SHA、核验授权与安全边界、跑完全部本地回归并通过候选 PR 人工审核，严禁自动覆盖或将银行/支付域名加入 MITM。
