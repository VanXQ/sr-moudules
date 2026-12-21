# Van Shadowrocket 场景配置与模块化去广告系统

自用 Shadowrocket 完整方案：以**三档网络场景配置**承接分流、NAS/Tailscale 组网、AI 固定出口与邮件容灾，配合**模块化去广告与增强组件**实现按设备、按 App 的精细开关与低功耗运行。脚本与模块全部托管在本仓库，Shadowrocket 直接订阅 Raw 链接即可。

> **双分支订阅来源（互不覆盖）**：
> - **三档场景配置**：来自 [`codex/scene-configs`](https://github.com/VanXQ/sr-moudules/tree/codex/scene-configs)（`configs/在家.conf`、`configs/出门.conf`、`configs/出境.conf`）
> - **去广告与增强模块及托管脚本**：来自 [`dev/v2-rebuild`](https://github.com/VanXQ/sr-moudules/tree/dev/v2-rebuild)（`Van-Base`、`modules/apps/*`、`Van-YouTube`、`Van-Enhance`、`Van-WeatherKit`、`Van-MapKit` 与 `scripts/*`）
> - 场景分支历史继承的旧模块文件指向早期 `main`，**所有模块订阅一律以 `dev/v2-rebuild` 为准**。

---

## 一、核心需求与分流能力全景

| 维度 | 核心需求 | 实现方式与分流能力 | 对应文件 / 规则位置 |
|---|---|---|---|
| **三档场景自动适配** | 在家、出门、出境无缝切换，不手动改规则 | `在家.conf`（境内直连 + 境外代理 + 家中局域网 NAS 直连）、`出门.conf`（境内直连 + 境外代理 + 全量经 Tailscale 回连家庭）、`出境.conf`（`FINAL,DIRECT` 默认直连，保留 AI 固定出口与 Tailscale 回连） | `configs/在家.conf`、`出门.conf`、`出境.conf` |
| **家庭 NAS 与 Tinycast** | 在家走 2.5G 局域网免绕行，出门/出境自动回连，Tinycast HTTPS 证书稳定 | 统一别名 `van.hwnas` 在家 `[Host]` 直连 `192.168.10.2`（进 `skip-proxy` 与 `tun-excluded-routes`，不唤醒 Tailscale）；出门/出境解析 `100.121.41.99` 走 `TAILSCALE`。原 MagicDNS `hwnas.tailb2c131.ts.net` 及双栈 IP 三档统一走 `TAILSCALE` 优先局域网 P2P（Tinycast Web UI 固定 `https://hwnas.tailb2c131.ts.net:18081`） | 三场景 `[General]`、`[Host]` 与 `[Rule]` 首段 |
| **自建 VPS 与 EasyTier** | SSH 不超时、EasyTier 组网不退化中转 | 自建公网节点 IP（`8.140.212.247/32`、`65.52.162.105/32`）加入 `skip-proxy`、`tun-excluded-routes` 与前置 `DIRECT,no-resolve` | `在家.conf` / `出门.conf` `[General]` & `[Rule]` |
| **AI 固定出口防风控** | OpenAI / Claude / Gemini / Antigravity / Meta AI (Muse) 不随日常节点跳 IP | 纯手动 `select` 策略组（**绝不后台自动切 IP**）：`AI-US`（默认 `美国 01-优化-GPT`，左侧边界正则排除 `AUS-`/`RUS-` 误收录）、`AI-JP`（默认 `日本 02-大厂优化-GPT`）、`AI-Google`（Google/Gemini/Antigravity/Gmail 收信）、`AI-Claude`（Anthropic/Claude）；ChatGPT/Codex 与 Meta AI/Muse（含实时语音域名）固定走 `AI-US`；`play.googleapis.com` 遥测拦截与 `youtubei.googleapis.com` 隔离排在 `googleapis.com` 之前 | 三场景 `[Proxy Group]` & `[Rule]` AI 专段 |
| **全邮箱稳定收发** | 国内/企业邮箱不因代理断流，Gmail 绕开优化线封 587 端口 | 北交、新大、163、QQ、Outlook 显式 `DIRECT` 并连同 iCloud Mail 加入 `always-real-ip`；`imap.gmail.com` 随 `AI-Google`；`smtp.gmail.com` 走隐藏容灾组 `Mail-SMTP`（`美国 01 \| AnyTLS` → `美国 02 \| AnyTLS` → `US-Fixed-03`）；出境时邮箱默认直连 | `在家.conf` / `出门.conf` `[Proxy Group]` & 邮件段 |
| **Apple 服务高速直连与按需代理** | 系统更新、iCloud、推送直连满速，受限服务走代理 | `apple.com`、`icloud.com`、`mzstatic.com`、`cdn-apple.com` 及 `17.0.0.0/8`、`2620:149::/32` 直连；前置例外将 `apple.news`、`weatherkit.apple.com`、`tv.apple.com`、`developer.apple.com`、`testflight.apple.com`、`mask*.icloud.com` 分流至 `PROXY` | `在家.conf` / `出门.conf` Apple 例外与直连段 |
| **境内外日常与开发分流** | 减少 DNS 污染、加速国内访问、GitHub/Meta/海外开发顺畅 | 显式直连 WeChat / DingTalk / NetEase 外部规则集 + `China_Domain.list` + `.cn` + `GEOIP,CN,DIRECT`（国内直连走 `223.5.5.5` / `119.29.29.29`）；显式代理 GitHub / Cloudflare / Stripe / Meta & Facebook 全系 + `Proxy_Domain.list` + `FINAL,PROXY`；前置 IP-CIDR 均带 `no-resolve` | `在家.conf` / `出门.conf` 规则中后段 |
| **模块化精细去广告** | 可按单 App 一键开关规则、脚本与 MITM，不误伤银行/支付与安全浏览 | 三种等价装机形态由 `tools/build_modules.py` 单一真源同步生成；76+ 支付/银行/安全域名严禁 MITM；恢复 Google/Apple/腾讯安全浏览；7 个 JSON 脚本全部具备 BigInt 长整数保真与无广告零改写透传 | `Van-Base`、`modules/apps/Van-App-*.sgmodule`、`Van-YouTube`、`scripts/*` |
| **可选体验增强** | 按设备按需启停，不绑死去广告核心 | `Van-Enhance`（外链去追踪直跳、山寨官网重定向、微信拦截页手动直开卡片）、`Van-WeatherKit`（解锁下一小时降水/预警/AQI）、`Van-MapKit`（国际版苹果地图，出境可按需停用） | `Van-Enhance`、`Van-WeatherKit`、`Van-MapKit` |
| **双端差异化与防发热减负** | iPhone 压低内存/CPU 与后台重连耗电；Mac 保持极简并兼容 Cockpit Tools | 京东 `jd.js` 非广告接口 0.3ms 快通；小红书多轮 jq 合并并消除递归 `walk()`；7 脚本升级单次解析 `lossless.parse`；QUIC 统一 `REJECT-NO-DROP`、WeatherKit 去除静默丢包 `REJECT-DROP`、清理跨阶段冲突与 9 个 App 重复重写 | PR #18（`dev/v2-rebuild@080e509`） |

---

## 二、双端推荐装配清单

### iPhone（推荐形态三：按应用独立开关，共 17 个模块）
- **基础与证书（2）**：`本地解密证书`（私有本地模块）、`基础去广告`（`Van-Base`）
- **功能增强（3）**：`YouTube 净化`（`Van-YouTube`）、`外链直跳与防山寨`（`Van-Enhance`）、`苹果天气增强`（`Van-WeatherKit`）
- **按需 App 独立开关（12）**：小红书、美团点评、京东、微博、高德地图、抖音、滴滴出行、拼多多、淘宝系、闲鱼、携程、其它应用开屏
- **关闭 / 不装**：`全局去广告`（已由独立开关替代，切勿混开）、`苹果地图增强`、`哔哩哔哩基础去广告`、`本地节点入口直连`（仅 Mac）及 `modules/` 下 5 个备用模块

### Mac（极简桌面配置，共 5 个模块）
- `本地节点入口直连`（私有本地模块，不同步 GitHub：Cockpit Tools 内置 Mihomo 入口绕过 TUN + Muse 桌面端后台遥测拦截）
- `本地解密证书`（私有本地模块）
- `基础去广告`（`Van-Base`）
- `哔哩哔哩基础去广告`（`Van-App-Bilibili`）
- `外链直跳与防山寨`（`Van-Enhance`）

---

## 三、场景配置（`codex/scene-configs`）

在 Shadowrocket「配置」页添加以下 Raw 链接；若启用「全局路由 → 场景」，请将对应场景重新绑定到最新下载的配置文件。节点、证书与内置 Tailscale 由 App 管理，三档统一开启内置 Tailscale 并关闭「始终使用 DERP」。

| 场景 | Raw 订阅链接 | NAS / Tailscale | 大陆与海外分流 | AI 固定出口与邮件 |
|---|---|---|---|---|
| **在家** | [configs/在家.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%9C%A8%E5%AE%B6.conf) | `van.hwnas` → `192.168.10.2`（`DIRECT` + `skip-proxy` + TUN 排除）；原 MagicDNS 与双栈 `/32` `/128` 走 `TAILSCALE`（局域网 P2P 优先） | 境内规则 + `China_Domain` + `GEOIP,CN` 直连；境外规则 + `Proxy_Domain` + `FINAL,PROXY` | `AI-US` / `AI-JP` / `AI-Google` / `AI-Claude` + 隐藏 `Mail-SMTP`（587 容灾） |
| **出门** | [configs/出门.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E9%97%A8.conf) | `van.hwnas` → `100.121.41.99`，与 `*.ts.net`、`100.64.0.0/10`、`FD7A:115C:A1E0::/48` 统一走 `TAILSCALE` | 同在家 | 同在家 |
| **出境** | [configs/出境.conf](https://raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/%E5%87%BA%E5%A2%83.conf) | 同出门 | 默认 `FINAL,DIRECT`（`1.1.1.1` / `8.8.8.8`，`dns-direct-system = false`）；暂未启用回国影音 | 同在家 AI 架构（`AI-Google`/`AI-Claude` 末位含 `DIRECT` 可选）；邮件默认直连 |

### 关键细节备忘
- **`van.hwnas` 与 Tinycast**：`van.hwnas` 仅对使用该别名重新解析的连接生效（在家走局域网，出门/出境走 tailnet）；**Tinycast Web UI 固定填写 `https://hwnas.tailb2c131.ts.net:18081`** 以匹配域名 TLS 证书（在家实测走局域网 P2P 直连）。
- **AI 策略组细节**：
  - `AI-US` / `AI-JP` 为纯手动 `select`（绝不自动测速跳节点），正则自动纳入后续新增美/日节点并排除 `自动选择`/`剩余`/`到期`/`官网`，对 `US-`/`USA` 加左侧非字母边界避免误匹配 `AUS-*`/`RUS-*`。
  - `Meta AI / Muse`（`muse.ai`、`meta.ai`、`genai-*-realtime.facebook.com`、`graph/auth/accounts*.meta.com`、`graph/relay.fbpigeon.com`）固定走 `AI-US`；通用 Meta / Facebook 域名（`meta.com`、`facebook.com`、`facebook.net`、`fbcdn.net`、`fbpigeon.com`、`fburl.com`）在在家/出门显式走 `PROXY`。
  - `Mail-SMTP` 仅接管 `smtp.gmail.com`（587 端口），按 `美国 01 | AnyTLS` → `美国 02 | AnyTLS` → `US-Fixed-03` 顺序容灾；`imap.gmail.com` 随 `AI-Google` 同出口。
- **出境回国影音预留**：后续确认 NAS 出口节点后，可在 `出境.conf` 末尾按服务逐项添加 `TAILSCALE` 规则（候选：B 站、腾讯视频、爱奇艺、优酷、芒果 TV、网易云音乐、QQ 音乐）。

---

## 四、去广告与增强模块安装（`dev/v2-rebuild`）

以下 **三种去广告装机形态三选一（不要混用）**，均由 `tools/build_modules.py` 从单一真源（`Van-Base` + `modules/apps/*` + `Van-YouTube`）自动汇总并校验零漂移：

### 形态三：按应用独立开关（推荐）
在 Shadowrocket 模块页关闭任意单个 App 即可同时停用其规则、脚本与 MITM：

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

### 形态二：三件套拆分（按顺序添加）

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Base.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-AppCleanup.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-YouTube.sgmodule
```

### 形态一：单条合集

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-ADBlock.sgmodule
```

### 可选增强模块（按需勾选，与去广告模块解耦）

```text
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Enhance.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-WeatherKit.sgmodule
https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-MapKit.sgmodule
```

> 切换形态时，请先停用原形态的全部去广告模块再启用新形态，避免规则与脚本重复触发。

---

## 五、当前模块清单与精确规模（2026-12-21 `dev/v2-rebuild@080e509`）

| 模块 | Rule | URL Rewrite | Body Rewrite (jq) | Script | Map Local | MITM | 说明 |
|---|---:|---:|---:|---:|---:|---:|---|
| `Van-Base.sgmodule` | 1,739 | — | — | — | — | 0 | 纯域名广告、SDK 与 HTTPDNS 拦截底座（零 MITM） |
| `Van-YouTube.sgmodule` | 23 | 2 | — | 3 | — | 3 | 油管去广告、画中画、后台播放与 5 项界面参数开关 |
| `Van-App-Douyin.sgmodule` | 82 | 29 | — | 1 | 1 | 1 | 抖音 / 头条开屏与 `douyin-adblock.js` 信息流过滤 |
| `Van-App-Weibo.sgmodule` | 116 | 21 | — | 4 | 22 | 12 | 微博开屏、信息流、QUIC 回退与新浪广告净化 |
| `Van-App-Xiaohongshu.sgmodule` | 13 | 18 | 22 | 12 | — | 13 | 小红书单轮合并 jq、QUIC 回退与 `xiaohongshu.js` 净化 |
| `Van-App-Meituan.sgmodule` | 9 | 24 | — | — | 4 | 13 | 美团 / 大众点评开屏、弹窗与营销组件净化 |
| `Van-App-Didi.sgmodule` | 6 | 8 | 5 | — | 9 | 15 | 滴滴 / 嘀嗒开屏与带 `try...catch $original` 容错 jq |
| `Van-App-Taobao.sgmodule` | 83 | 48 | — | 2 | 10 | 11 | 淘宝、天猫、菜鸟与盒马开屏与推广净化 |
| `Van-App-JD.sgmodule` | 40 | 12 | — | 1 | 1 | 6 | 京东开屏、推广接口与快通预检 `jd.js` |
| `Van-App-Pinduoduo.sgmodule` | 19 | 4 | — | 1 | 20 | 2 | 拼多多开屏、QUIC 回退与扫码取件页净化 |
| `Van-App-Goofish.sgmodule` | — | 9 | 13 | — | 4 | 2 | 闲鱼首页、搜索、社区与圈子净化（已撤除订单页白名单） |
| `Van-App-Ctrip.sgmodule` | 4 | 4 | — | — | 1 | 1 | 携程 / 去哪儿开屏与 `tripAds` 净化 |
| `Van-App-Amap.sgmodule` | 5 | — | — | — | 7 | 1 | 高德开屏、搜索热词、气泡与 QUIC 回退 |
| `Van-App-Bilibili.sgmodule` | 2 | 6 | — | — | — | 1 | B 站防 P2P/HTTPDNS 与 B 站漫画开屏 |
| `Van-App-Misc.sgmodule` | — | 5 | — | — | — | 3 | 零散第三方应用 OSS 开屏广告 |
| **合计（`Van-ADBlock`）** | **2,141** | **190** | **40** | **24** | **79** | **84** | 与「Base + 13 个 App + YouTube」及「三件套」100% 等价 |
| `Van-Enhance.sgmodule` | — | 54 | — | 2 | — | 126 | 可选：山寨官网 302、外链去追踪直跳、微信拦截页卡片 |
| `Van-WeatherKit.sgmodule` | 4 | — | — | 5 | — | 1 | 可选：苹果天气降水 / 预警 / AQI 增强 |
| `Van-MapKit.sgmodule` | 7 | 4 | — | — | 1 (+1 Header) | 3 | 可选：国际版苹果地图与 TomTom 数据源 |

- **YouTube 模块参数（安装后在模块详情页调整）**：屏蔽上传按钮 / 屏蔽选段按钮 / 屏蔽 Shorts 按钮 / 字幕翻译语言（`off` 或 `zh-Hans` / `zh-Hant` / `en` / `ja` 等，区分大小写）/ 启用调试模式。
- **备用模块**：`modules/` 下另保留 5 个默认停用的上游备用模块（B 站去广告/界面增强/港澳台漫游、Netflix 与流媒体双语字幕）。

---

## 六、2026-12-21 联合审计加固与 A 档防发热减负记录

### 1. 安全、保真与业务防误伤加固（PR #11 / #12 / #13 / #14）
- **安全浏览恢复**：移除对 Google（`safebrowsing.googleapis.com`）、Apple（`safebrowsing.apple`、`safebrowsing.g.applimg.com`）与腾讯安全浏览（`safebrowsing.urlsec.qq.com`）的默认拦截。
- **7 脚本长整数保真**：全部 7 个自管 JSON 脚本接入词法级 `lossless` 编解码与无广告零改写透传，避免 19 位雪花 ID 精度丢失。
- **业务误伤清理**：收窄美团 `openscreen`/`appstatus` 参数边界；滴滴 5 条 jq 全部包裹类型检查与 `try ... catch $original` 并保留安全中心/钱包；撤除闲鱼 `trade.full.info` 3 组件白名单；移除 Adobe 5 条激活域名及 `wxlogin`/`qiyukf`/`yunxinfw` 误拦；清除 Base 残留的 4 条不明出口规则。
- **按应用模块化**：`Van-AppCleanup` 拆分为 13 个 MITM 互不相交的独立 App 开关，由 `tools/build_modules.py` 自动构建并校验三形态等价。
- **场景升级**：`AI-US` 正则增加左侧非字母边界；新增 Meta AI / Muse 固定走 `AI-US` 与 Facebook 显式 `PROXY`；补齐 5 类场景破坏性变异回归测试。

### 2. 三方联合性能与防发热优化（PR #18，A 档）
- **京东零开销快通 + 边界修正**：`scripts/jd.js` 在 `unpack()` 前增加零漏报预检，701 KB 非广告 `wareBusiness` 样本解析耗时由 **5.35 ms 降至 0.33 ms（提速 16.2×）**；`functionId=start` 补齐 `(?:&|$)` 边界避免误吞 `startup`。
- **小红书单轮 jq + 消灭递归 `walk()`**：合并 `homefeed`（3→1）、`videofeed`（4→1）、`localfeed`（2→1）、`note/widgets`（3→1 并移除全树 `walk()`）、`search/trending`（2→1）；`xiaohongshu.js` 改为路径预检、`changed` 标记替代双倍 `stringify` 对比（430 KB 无广告流提速 **45.5%**），实况图持久化写入移出内层循环。
- **全 7 脚本 `lossless.parse` 提速**：无 16 位以上整数时直走原生 `JSON.parse`，含大整数时用 O(1) 裸数字键检测替代二次全量 `JSON.parse(raw)`。
- **QUIC 快速回退与后台止损**：小红书、拼多多 QUIC 统一改为 `REJECT-NO-DROP`；`Van-WeatherKit` 三条遥测由静默丢包 `REJECT-DROP` 改为 `REJECT`；移除 `Van-YouTube` 与脚本冲突的 `log_event` `reject-img`，清理 9 个 App 模块中重复冲突的 URL Rewrite / Map Local。

---

## 七、同步构建与自动化测试

修改 `Van-Base.sgmodule`、`modules/apps/Van-App-*.sgmodule` 或 `Van-YouTube.sgmodule` 后必须重新汇总并跑完全套校验：

```sh
# 1. 重建并校验三形态零漂移与 MITM 互不相交
python3 -B tools/build_modules.py --build
python3 -B tools/build_modules.py --check

# 2. 模块与脚本回归（BigInt 79/79 · jq 64/64 · iPhone 反馈 96/96 · 三场景联合矩阵 72/72）
node Audit/verify-scripts-bigint.js
python3 -B Audit/verify-jq.py
python3 -B Audit/verify-iphone-feedback.py
python3 -B Audit/verify-feedback-model.py
python3 -B Audit/verify-joint-matrix.py --modules-dir . --scenes-dir <scene-configs-dir>

# 3. 场景分支校验（在 codex/scene-configs 下运行）
python3 -B Audit/verify-scene-configs.py
python3 -B Audit/verify-scene-mutations.py
```

---

## 八、故障排查、回滚与维护规矩

- **CA 证书要求**：所有 HTTPS MITM 依赖设备已安装并信任 Shadowrocket CA 证书（iOS：设置 → 通用 → 关于本机 → 证书信任设置）。支付、银行、金融与微信安全等 76+ 域名严格排除在 MITM 外。
- **单 App 排障**：使用形态三时，哪个 App 出现异常或发烫，直接在 Shadowrocket 模块页关闭该 App 对应开关即可秒级隔离，不影响其他应用、NAS 或 AI 分流。
- **全停回退**：停用全部去广告模块后网络立刻退回纯场景主配置，Tailscale、EasyTier、NAS 与 AI 分流均不受影响。
- **诚实说明**：`youtube.response.js`（132 KB）与 `weatherkit` bundle 为上游编译产物，已固定版本托管于本仓库（且已清除外部 Worker 重定向与外链依赖）。
- **上游同步规矩**：合入上游更新前必须先 diff、固定 Commit SHA、核验授权与安全边界、跑完全部本地回归并通过候选 PR 人工审核，严禁自动覆盖或将银行/支付域名加入 MITM。
