# 第四阶段 · 配置迁移核查报告

- 核查日期：2026-12-10
- 核查对象（仅此两份）：`workspace/shadowrocket-config/scenes/在家.conf`（284 行）、`workspace/shadowrocket-config/scenes/出门.conf`（285 行）
- 对照底本（只读，未动）：`workspace/user/files/-Mac.conf`（312 行，2026-12-09 20:03 导出）
- 设计依据：`workspace/shadowrocket-config/scenes/设计说明.md`
- 权威依据：项目执行任务书 §12、§2.2、§2.3（只读，未改任务书）
- 核查方法：逐行通读三份文件 + 脚本归一化比对（去注释/空行后逐有效行集合差分 + 顺序校验）+ 底本全部 51 条 REJECT 相关行逐项域名残留扫描 + 广告关键字全文件扫描

## 核查结论（先说结果）

**迁移完整，结论：通过。** 12-09 的 §12 迁移在两份场景文件里均已正确执行完毕：

- §5 三份 RULE-SET 与 §5.4 显式广告域名兜底已整节删净；
- §4 开头 6 条广告域 REJECT 已删净；
- 两文件里剩余的 REJECT 类规则只有任务书允许保留的三类（Apple 遥测 2 条、Antigravity 遥测 1 条、YouTube QUIC 退 TCP 2 条 REJECT-NO-DROP），无任何其他 REJECT 广告规则残留；
- 归一化逐规则差分证明：除“设计说明第 3、4 节已记录的场景差异 + 上述广告规则迁移”之外，两文件与底本的网络行为（分流、DNS、Tailscale、EasyTier、局域网、校园网、NAS、FINAL）**没有任何改动**，公共有效行顺序完全一致；
- **本次核查未发现任何遗漏的广告规则残留，因此未对两个场景文件做任何删除或修改。**

---

## 1. 逐项核对表

### 1.1 §5 三份 RULE-SET（底本第 148/151/154 行）

| RULE-SET | 底本行 | 在家.conf | 出门.conf |
|---|---|---|---|
| BlockHttpDNS（blackmatrix7） | 148 | 已删，无残留 | 已删，无残留 |
| AWAvenue（TG-Twilight） | 151 | 已删，无残留 | 已删，无残留 |
| AdvertisingLite（blackmatrix7） | 154 | 已删，无残留 | 已删，无残留 |

三份 URL 在两文件正文与注释中均无任何出现（仅 §5 占位注释里以名称提及“已整节删掉”，属删除说明，非规则）。

### 1.2 §5.4 显式广告域名兜底

- **条数纠正（设计说明笔误，非迁移缺陷）：**设计说明第 1、2 节称 §5.4 为“38 条”，实测底本第 157–193 行共 **37 条**（逐行数过）。37 条已全部核对，**无一残留**。
- 37 条域名：doubleclick.net、googlesyndication.com、google-analytics.com、ads.flurry.com、adlog.flurry.com、applovin.com、unityads.com、chartboost.com、ironsrc.com、inmobi.com、inmobi.cn、pangle.com、criteo.com、taboola.com、smartadserver.com、adsmogo.org、adview.cn、adwo.com、mobads.baidu.com、mobads-logs.baidu.com、eclick.baidu.com、nsclick.baidu.com、union.baidu.com、c.yes.youku.com、das.api.youku.com、ad.mobile.youku.com、afp.iqiyi.com、api.cupid.iqiyi.com、msga.cupid.iqiyi.com、ad.sina.com.cn、sax.sina.com.cn、adimg.mobile.sina.cn、pglstatp-toutiao.com、stats.chinaz.com、im-x.jd.com、adse.ximalaya.com、xdcs-collector.ximalaya.com。
- §5 整节在两文件里以占位注释替代（在家.conf 第 162–165 行，出门.conf 第 163–166 行），无有效规则行。

### 1.3 §4 开头 6 条广告域 REJECT（底本第 89–94 行）

| 域名 | 在家.conf | 出门.conf |
|---|---|---|
| adservice.google.com | 已删 | 已删 |
| ads.google.com | 已删 | 已删 |
| mobileads.google.com | 已删 | 已删 |
| ogads-pa.clients6.google.com | 已删 | 已删 |
| crashlyticsreports-pa.googleapis.com | 已删 | 已删 |
| firebaselogging-pa.googleapis.com | 已删 | 已删 |

两文件 §4 节首都带注释“原第 4 节开头的 6 条广告域 REJECT 已删，去广告归模块；本节只留路由规则”（在家.conf 第 110 行，出门.conf 第 111 行），与实际一致。

### 1.4 两文件剩余 REJECT 类规则全清单（穷举，无其他）

底本共有 51 条含 REJECT 的有效行；逐项扫描后，两文件里剩余的 REJECT 相关有效行只有以下 5 条（两文件相同，仅行号差 1）：

| 规则 | 在家.conf | 出门.conf | 定性 |
|---|---|---|---|
| `DOMAIN,metrics.icloud.com,REJECT` | 第 89 行 | 第 90 行 | 允许保留：Apple 遥测 |
| `DOMAIN,metrics-config.icloud.com,REJECT` | 第 90 行 | 第 91 行 | 允许保留：Apple 遥测 |
| `DOMAIN,play.googleapis.com,REJECT` | 第 112 行 | 第 113 行 | 允许保留：Antigravity 遥测（Mac 专属） |
| `AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP` | 第 106 行 | 第 107 行 | 允许保留：第 3 节 QUIC 退 TCP |
| `AND,((DOMAIN-SUFFIX,youtubei.googleapis.com),(PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP` | 第 107 行 | 第 108 行 | 允许保留：第 3 节 QUIC 退 TCP |

- 除上表 5 条外，两文件无任何其他 REJECT / REJECT-NO-DROP 有效行。
- 路由类 DIRECT 的 RULE-SET（AppleID、FindMy、WeChat、DingTalk、NetEase）全部保留，与底本一致——这些是路由，不是广告。
- 两文件均无 `[URL Rewrite]` / `[Script]` / `[MITM]` / `[Host]` 段，无 script-path / url-rewrite 等关键字，无旧模块引用。
- 广告关键字全文件扫描（doubleclick、flurry、applovin、unityads、chartboost、ironsrc、inmobi、pangle、criteo、taboola、smartadserver、adsmogo、adview、adwo、mobads、googlesyndication、google-analytics、AdvertisingLite、AWAvenue、BlockHttpDNS、adservice、ads.google、mobileads、ogads-pa、crashlyticsreports、firebaselogging）：唯一命中是两文件 §5 占位注释里“本节原内容（BlockHttpDNS / AWAvenue / AdvertisingLite …）已整节删掉”一句删除说明，正文无残留。

### 1.5 §12 历史审计线索逐项复核

| §12 候选残留 | 核查结果 |
|---|---|
| metrics.icloud.com / metrics-config.icloud.com | 保留，属任务书明确认可的三类之一（Apple 遥测），两文件各 1 条，位置在 `icloud.com,DIRECT` 之前，前置精确拦截逻辑与底本一致 |
| googlevideo.com / youtubei.googleapis.com 的 QUIC 拦截 | 保留，属任务书明确认可的三类之一（第 3 节 REJECT-NO-DROP，给油管去广告模块打配合 + 视频稳定性）。§12 要求“分析真实用途后决定是否迁出”——本次核查的定性依据是任务书与设计说明第 2 节的已拍板决定（留着，不是去广告本身，是配合规则），不再重议 |
| play.googleapis.com | 保留，属任务书明确认可的三类之一（Antigravity 遥测）。§12 提示“不能简单视为专用遥测域名”——已记录，见未解决项第 2 条；iPhone/iPad 上是否保留仍待 Van 定（设计说明第 6 节问题 7），本次不改 |
| skip-proxy 中的 e.crashlytics.com | **仍在**，见未解决项第 1 条（未删，理由见该条） |
| 广告规则集 / HTTPDNS 拦截 / 隐私追踪过滤 / App 专项广告规则 / 广告专用 DNS / URL Rewrite / 广告 Script / 广告 MITM / 广告 Host / 旧模块引用 | 全部无残留 |

---

## 2. 语义差异检查（归一化逐规则差分）

方法：三份文件去注释、去空行、去场景文件新增的 `[Proxy]` / `[Proxy Group]` 占位段后，逐有效行集合差分，并校验公共行的相对顺序。

- 有效行数：底本 256 行；在家.conf 208 行；出门.conf 210 行。
- 在家.conf：相对底本删 50 行、加 2 行（256 − 50 + 2 = 208，账目相符）；公共行 206 行，相对顺序完全一致。
- 出门.conf：相对底本删 48 行、加 2 行（256 − 48 + 2 = 210，账目相符）；公共行 208 行，相对顺序完全一致。
- 在家 vs 出门：仅 3 处差异（见 2.2），其余 206 行有效行完全相同。

### 2.1 底本 → 在家.conf 的全部差异（穷举）

| 差异 | 内容 | 依据 |
|---|---|---|
| skip-proxy 改 1 行 | 仅删 `198.51.100.0/25, 198.51.100.128/25`（校园网段，RFC 5737 示例占位） | 设计说明第 4 节：在家去掉校园网 |
| tun-excluded-routes 改 1 行 | 仅删 `198.51.100.0/25,198.51.100.128/25`（校园网段，RFC 5737 示例占位） | 同上 |
| §1 删 2 行 | `IP-CIDR,198.51.100.0/25,DIRECT,no-resolve`、`IP-CIDR,198.51.100.128/25,DIRECT,no-resolve` | 同上 |
| §4 删 6 行 | 6 条广告域 REJECT（见 1.3） | §12 迁移 |
| §5 删 40 行 | 3 条 RULE-SET + 37 条 §5.4 域名 | §12 迁移 |
| 其余 | 无 | — |

### 2.2 底本 → 出门.conf 的全部差异（穷举）

| 差异 | 内容 | 依据 |
|---|---|---|
| skip-proxy 改 1 行 | 仅删 `192.0.2.0/25, 192.0.2.128/25`（光猫 + 家里局域网，RFC 5737 示例占位） | 设计说明第 4 节：出门去掉家里网段 |
| tun-excluded-routes 改 1 行 | 仅删 `192.0.2.0/25,192.0.2.128/25` | 同上 |
| §4 删 6 行 | 6 条广告域 REJECT（见 1.3） | §12 迁移 |
| §5 删 40 行 | 3 条 RULE-SET + 37 条 §5.4 域名 | §12 迁移 |
| 其余 | 无（校园网两条 IP-CIDR 规则保留） | 设计说明第 4 节：出门保留校园网 |

### 2.3 其余网络行为逐项确认无改动

- DNS：`dns-server = 223.5.5.5, 119.29.29.29`、`fallback-dns-server = system`、`always-real-ip = *.tailscale.com, *.tailscale.io, acme-v02.api.letsencrypt.org`，三份文件一字不差。
- IPv6 与日志：`ipv6 = true`、`loglevel = warning`，三份一致。
- Tailscale：第 0 节全部规则（tailscale.com DIRECT、ts.net / 100.64.0.0/10 / FD7A:115C:A1E0::/48 → TAILSCALE、STUN 3478/41641 DIRECT、tailscale.io PROXY）三份一致；被注释掉的 `# IP-CIDR,192.0.2.128/25,TAILSCALE,no-resolve`（RFC 5737 示例占位）在底本（第 26 行）与在家.conf（第 49 行）保留注释，在出门.conf 已去掉——与设计说明第 4 节“在家（保持注释），出门/出境去掉”一致。
- EasyTier / Azure 端点：`203.0.113.10/32`、`203.0.113.20/32`（RFC 5737 示例占位）的 skip-proxy、tun-excluded-routes、§1 DIRECT 规则，三份一致。
- 局域网：第 1 节通用私网规则（127/172.16/192.168.0.0/16/10.0.0.0/8、IPv6 ULA）三份一致；`campus.example.edu,DIRECT`（示例占位）三份一致（共用，可议，见设计说明第 6 节问题 8）。
- NAS：无任何 NAS 专属规则改动；家里 NAS 在家走局域网直连、出门走 tailnet 的分流逻辑与底本一致（仅由上述已记录的场景差异实现）。
- 分流：第 2 节 Apple、第 4 节 AI/开发/个人专属 PROXY、第 6 节国内域名 DIRECT（含国内运营商 IPv6 四段）、第 7 节海外服务 PROXY、第 8 节 BT Tracker + Apple 17/8、第 9 节 `GEOIP,CN,DIRECT` + `FINAL,PROXY`，三份文件逐行一致。
- 段结构：第 0–9 节顺序与底本一致；两场景文件新增的 `[Proxy]` / `[Proxy Group]` 段仅含占位注释，无任何节点或策略组定义（TAILSCALE 沿用 App 内已有定义，未在文件里重定义）。
- 无重复有效行：两文件去注释后均无重复行。
- 行为等价备注（已验证，非改动）：在家.conf 删掉校园网显式规则后，校园网目的地仍由第 9 节 `GEOIP,CN,DIRECT` 兜底直连，结果不变；出门.conf 删掉家里网段的 TUN 排除后，`192.0.2.128/25`（RFC 5737 示例占位）仍由第 1 节 `192.168.0.0/16,DIRECT` 接管直连（设计说明第 4 节已知边界情况：出门在外若当地局域网恰好同网段，走 MagicDNS 上 NAS）。

**语义差异结论：除已记录的场景差异（2.1、2.2 两表）与广告规则迁移（1.1–1.3）之外，两文件相对底本无任何其他网络行为改动。**

---

## 3. 本次核查所做的改动

**无。** 未发现遗漏的广告规则残留，未删除、未修改两个场景文件的任何内容。

---

## 4. 未解决项（拿不准的列出来，不猜）

### 4.1 skip-proxy 里的 `e.crashlytics.com` 仍在两文件第 19 行（未删）

- 现状：底本 skip-proxy 第 7 行即有 `e.crashlytics.com`，两场景文件原样继承（在家.conf 第 19 行、出门.conf 第 19 行）。§12 将其列为历史审计候选残留。
- 性质：skip-proxy 是“直连绕过代理”，不是 REJECT 拦截；e.crashlytics.com 是 Crashlytics（崩溃上报/遥测）端点，不是广告域名；其同类上报域名 `crashlyticsreports-pa.googleapis.com` 的 REJECT 规则已按 §4 删掉（见 1.3），两者现处理不一致——一个被删（不再拦截）、一个被绕过代理（直连）。
- 未删理由：① 任务书核查清单第 5 条授权删除的只是“遗漏的广告规则残留”，此条不是广告规则；② 删掉它会改变路由行为（该域名将改走 FINAL,PROXY），属于 §12 明令“未经明确必要性，不得修改”的分流/路由范畴；③ 它是底本原有行为，不是 12-09 迁移引入的，是否保留、是否由模块接手遥测拦截，应由 Van 定。
- 建议：请 Van 定夺——保留直连、改走代理、或交模块拦截；定夺前保持现状。

### 4.2 `play.googleapis.com` REJECT 的定性与 iOS 保留问题（未决，沿用既有决定）

- 本次按任务书核查清单第 3 条将其列为允许保留（Antigravity 遥测，Mac 专属），两文件各保留 1 条。
- 但 §12 明确提示“不能简单视为专用遥测域名”，且设计说明第 6 节问题 7 仍待 Van 定：底本注释“仅电脑端”，但底本三设备通用，iPhone/iPad 上是否保留未定。本次不改，留待 Van 拍板。

### 4.3 失效注释（§12 检查项，仅记录，未改——注释改动不在本次授权的编辑范围内）

以下注释与文件实际内容不符或前提已不存在，属文字问题，**不影响任何网络行为**，本次未动，列出供后续顺手清理：

1. **出门.conf 第 20–21 行（事实性误导，最值得修）：**tun-excluded-routes 上方的注释仍写“Mac 在家直连本机所在的 192.0.2.128/25 子网……同时显式排除 192.0.2.0/25（上游光猫）及 EasyTier / Azure DERP 双云公网端点”（此处已脱敏为 RFC 5737 示例网段），但出门.conf 第 22 行的 tun-excluded-routes 里已不含 `192.0.2.0/25` 与 `192.0.2.128/25`。读者会误以为家里网段仍被排除。同一注释在在家.conf 里是准确的（第 20–21 行，两个网段都在）。
2. **两文件 §0 节标题（在家.conf 第 38 行，出门.conf 第 38 行）：**“优先于所有直连与广告拦截”——文件内已无任何广告拦截规则，“广告拦截”四字已失效。
3. **两文件 §6 节标题（在家.conf 第 167 行，出门.conf 第 168 行）：**“必须位于去广告之后”——去广告已整节移除，位置约束的前提已不存在（§4 节标题的同类括号“置于去广告之前，防止误杀”在迁移时已同步删掉，§6 的留了下来，前后不一致）。

### 4.4 设计说明笔误（文档问题，非配置缺陷）

- 设计说明第 1 节与第 2 节称 §5.4 为“38 条显式广告域名”，实测底本为 **37 条**（第 157–193 行）。37 条已全部核对删净，迁移本身无缺失；建议顺手把设计说明里的两处“38 条”改成“37 条”。

### 4.5 本次核查未覆盖的事项（按任务书边界，本次不做）

- 模块（Van-ADBlock）是否完全覆盖原第 5 节三份列表的范围：另有并行任务核对，结论以它为准；核对通过前不往配置里加回广告规则（设计说明第 2 节）。
- 出境.conf：本次未碰、未核查。
- TAILSCALE 策略组在 App 内的实际定义、HOME-EXIT、导入方式、场景切换机制：设计说明第 6、7 节待核实事项，本次未动。

---

## 5. 禁区确认

- **出境.conf 未碰：**md5 `f6cb412f6571d390dae569760190265c`，与核查开始时一致。
- **-Mac.conf 未动：**md5 `266fc490c1cefa1af3955ed9b8f0de9d`，与核查开始时一致。
- **~/workspace/shadowrocket-module/ 下既有文件未动：**本次仅在 `Audit/Reports/` 下新增本报告文件，未修改该目录下任何既有文件。
- **仓库未碰。**
- **任务书未改。**
- 两个场景文件本身本次也未做任何修改（md5 与核查开始时一致：在家.conf `2832c41bada13dccf98a440a5a9d2e67`，出门.conf `57109f26d5bdba4e30c650c87b322bcb`）。

---

## 附录：核查命令摘要（可复现）

- 底本 REJECT 行总数：`grep -c REJECT` = 51（含 2 条 REJECT-NO-DROP、3 条 RULE-SET、37 条 §5.4、6 条 §4 广告域、3 条允许保留的 REJECT）。
- 逐项残留扫描：提取底本 51 条 REJECT 行中的全部域名/URL（51 个唯一值），逐个 `grep -F` 两场景文件；仅 5 个允许保留的域名命中（见 1.4 表）。
- 归一化差分：去注释/空行、剔除场景文件 `[Proxy]`/`[Proxy Group]` 占位段后集合差分 + 公共行顺序校验（脚本见核查过程记录，/tmp 临时脚本，未留存）。
- 广告关键字扫描与 URL Rewrite / Script / MITM / Host 段检查：见 1.4。
