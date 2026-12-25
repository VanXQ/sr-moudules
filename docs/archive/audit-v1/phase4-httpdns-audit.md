# Phase 4 HTTPDNS 单独立项审计

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第四阶段第 4 项（只出方案与输入文件，不改生成物）
- 审计对象：`reference/BlockHttpDNS.list`（63 条；来源 blackmatrix7，GPL-2.0，仅参考）
- 构建记录：`build.log` 记该列表 gap-fill 结果为 total=63、covered=4、added=54、skipped=5。
- 背景：research/adrules.md 已确认 **15 个调研库无一覆盖 HTTPDNS**，这些规则须手工维护（维护方法见 §4）。
- 为什么要封 HTTPDNS：HTTPDNS 让 App 直接向厂商服务器问 IP（走 HTTPS），绕过本地 DNS，从而绕过一切基于域名的拦截规则。广告 SDK 广泛用它做解析逃逸；只封域名、不封 HTTPDNS，等于留了后门。因此 HTTPDNS 封堵是域名层的配套措施：域名端点封域名、IP 端点封 IP（`no-resolve`，不触发 DNS 解析）。

## 1. 审计结论总表

| 结论 | 条数 | 说明 |
|---|---|---|
| 保留 | 57 | 继续留在模块 [Rule] 段（41 条 IP-CIDR＋16 条域名/后缀） |
| 不并入（保持跳过） | 5 | DROP_REGDOMS 跳过的 5 条，仍不进模块 |
| 待验证（保留现状） | 1 | `httpdns.calorietech.com`：归属未核实，先保留、待核实后复议 |
| 合计 | 63 | 与列表总数一致 |

注：build.log 记 covered=4（gap-fill 前已被覆盖），按当前 `reference/adultramax.module` 独立复核为 5 条候选（`dns.jd.com`、`httpdns.alicdn.com`、`httpdns.baidubce.com`、`180.76.76.200/32`、`203.107.1.0/24`，其覆盖规则均在该文件中逐字存在）。差 1 条，可能源于参考文件在 v1 构建后有更新；**须 P5 构建复跑仲裁**。该差异不影响逐条结论（5 条候选均建议保留）。

## 2. 逐条审计

### 2.1 域名 / 后缀（22 条）

| 规则 | 结论 | 理由 |
|---|---|---|

| `DOMAIN,dns.jd.com` | 保留 | 京东 DNS/HTTPDNS 端点。京东为 11 个 App 之一，拦截其 HTTPDNS 可防广告 SDK 绕过域名规则直连取 IP。 |
| `DOMAIN,dns.weibo.cn` | 保留 | 微博 DNS 端点。微博为 11 个 App 之一，同上。 |
| `DOMAIN,dns.weixin.qq.com` | 保留 | 微信 DNS 端点。微信不在 11 个 App 内，但该端点为通用 DNS 服务，非微信业务功能域；拦截仅影响微信内嵌的 HTTPDNS 解析路径，不影响微信消息收发（消息走长连接，不走 HTTPDNS）。 |
| `DOMAIN,dns.weixin.qq.com.cn` | 保留 | 微信 DNS 端点（.cn 形式），同上。 |
| `DOMAIN,httpdns-api.aliyuncs.com` | 保留 | 阿里云 HTTPDNS API 端点。阿里云 HTTPDNS 是国内最常见的第三方 HTTPDNS 服务，大量 App（含 11 个 App 内多个）用它解析广告域。 |
| `DOMAIN,httpdns-sc.aliyuncs.com` | 保留 | 阿里云 HTTPDNS（华南）端点，同上。 |
| `DOMAIN,httpdns.alicdn.com` | 保留 | 阿里 HTTPDNS 端点。另：该条在 gap-fill 前已被 adultramax 覆盖（build.log covered=4 的候选之一），结论仍为保留。 |
| `DOMAIN,httpdns.bilivideo.com` | 保留 | Bilibili HTTPDNS 端点。Bilibili 为已修剪 App，但其 HTTPDNS 端点为通用解析服务；保留可防其他 App 借用。 |
| `DOMAIN,httpdns.c.cdnhwc2.com` | 保留 | 华为云 CDN HTTPDNS 端点（cdnhwc2）。通用解析服务，保留。 |
| `DOMAIN,httpdns.calorietech.com` | 待验证 | 归属未核实：calorietech 疑似健康类 App 自有 HTTPDNS，厂商与用途无法从公开资料确认。保留现状，待核实厂商后再定保留/删除。 |
| `DOMAIN,httpdns.meituan.com` | 保留 | 美团 HTTPDNS 端点。美团为 11 个 App 之一（开屏专项），拦截其 HTTPDNS 是开屏封堵的配套。 |
| `DOMAIN,httpdns.music.163.com` | 不并入 | DROP：网易云音乐 HTTPDNS。网易系在 DROP_REGDOMS 内（163.com / netease.com），云音乐为已修剪 App；拦截其 HTTPDNS 可能影响云音乐正常播放解析，且不在 11 个 App 范围内。保持跳过。 |
| `DOMAIN,httpdns.n.netease.com` | 不并入 | DROP：网易 HTTPDNS。理由同上。 |
| `DOMAIN,httpdns.push.oppomobile.com` | 不并入 | DROP：OPPO 推送 HTTPDNS。oppomobile.com 在 DROP_REGDOMS 内；拦截推送通道的 HTTPDNS 可能影响 OPPO 手机推送到达，且 OPPO 推送不在 11 个 App 范围内。保持跳过。 |
| `DOMAIN,httpdns.volcengineapi.com` | 保留 | 火山引擎 HTTPDNS 端点。字节系通用 HTTPDNS 服务，抖音等 App 可能调用，保留。 |
| `DOMAIN,httpdns.yunxindns.com` | 保留 | 云信 DNS（网易云信 HTTPDNS）端点。通用解析服务，保留。 |
| `DOMAIN,lofter.httpdns.c.163.com` | 不并入 | DROP：LOFTER HTTPDNS。LOFTER 为已修剪 App，保持跳过。 |
| `DOMAIN,music.httpdns.c.163.com` | 不并入 | DROP：网易云音乐 HTTPDNS，保持跳过。 |
| `DOMAIN-SUFFIX,httpdns.baidu.com` | 保留 | 百度 HTTPDNS（后缀规则，覆盖其全部子域）。百度 HTTPDNS 是通用解析服务，保留。 |
| `DOMAIN-SUFFIX,httpdns.baidubce.com` | 保留 | 百度智能云 HTTPDNS（后缀规则）。另：该条在 gap-fill 前已被 adultramax 覆盖（covered=4 候选之一），结论仍为保留。 |
| `DOMAIN-SUFFIX,httpdns.pro` | 保留 | 通用 HTTPDNS 服务域名（后缀规则）。保留。 |
| `DOMAIN-SUFFIX,httpsdns.baidu.com` | 保留 | 百度 HTTPSDNS（后缀规则）。与 HTTPDNS 同类，保留。 |

### 2.2 IP-CIDR（41 条）

全部 41 条结论均为**保留**（IP 层封堵已知 HTTPDNS 解析服务器）。其中 3 条归属可公开确认，其余 38 条来源列表未附归属信息，未逐一认领厂商；统一保留理由：单点 /32（个别 /31、/24）封堵成本低、误伤面小（HTTPDNS 专用 IP 不承载通用业务），且 IP 轮换风险由 §4 的定期复核兜底。

| 规则 | 结论 | 备注 |
|---|---|---|

| `IP-CIDR,101.124.19.122/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,101.91.140.124/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,101.91.140.224/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,103.224.222.208/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,112.64.218.119/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,112.65.200.117/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,114.116.215.110/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,115.236.121.195/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,115.236.121.51/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,116.63.10.135/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,116.63.10.31/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,117.144.238.29/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,117.185.228.108/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,118.89.204.198/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,119.29.29.98/31,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。腾讯 DNSPod 段（119.29.29.29 为 DNSPod 公共 DNS）。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,120.46.169.234/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,121.36.72.124/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,122.9.13.79/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,122.9.15.129/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,122.9.7.134/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,123.151.54.50/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,180.76.76.200/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。百度 DNS/HTTPDNS 单点（180.76.76.76 为百度公共 DNS 同段）。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,182.254.116.117/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,182.254.118.119/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,202.90.108.13/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,202.90.110.46/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,203.107.1.0/24,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。阿里云 HTTPDNS 服务段（httpdns.aliyuncs.com 解析目标段）。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,2402:4e00:1200:ed00:0:9089:6dac:96b6/128,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,2402:4e00:1900:1700:0:9554:1ad9:c3a/128,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,2402:db40:5100:1011::5/128,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,240e:928:1400:10::25/128,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,39.97.128.148/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,39.97.130.51/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,42.187.182.106/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,42.187.182.123/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,42.187.184.154/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,42.81.232.18/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,47.100.123.169/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,47.101.175.206/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,59.111.239.61/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |
| `IP-CIDR,59.111.239.62/32,no-resolve` | 保留 | IP 层封堵：已知 HTTPDNS 解析服务器 IP。未逐一归属（来源列表未附归属信息）；按 blackmatrix7 2025-06-06 快照的 HTTPDNS 解析服务器 IP 收录。 单点 /32（个别为 /31、/24）轮换风险见 §4 维护方法。 |

## 3. 审计中发现的另 2 条 HTTPDNS 主机（不在列表内）

域名层重构复核时另发现 2 条 HTTPDNS 相关域名，因无法独立验证而未并入基线；转入本审计，结论均为**待验证、不并入**：

| 域名 | 现状 | 理由 |
|---|---|---|
| `httpdns.ocloud.oppomobile.com` | 不在模块中 | OPPO 云 HTTPDNS。oppomobile.com 在 DROP_REGDOMS 内；且与已跳过的 `httpdns.push.oppomobile.com` 同属 OPPO 推送/云通道，拦截可能影响推送。须核实用途后再定 |
| `httpdns.bcelive.com` | 不在模块中 | 疑似百度直播（bcelive）HTTDNS，归属与用途未核实。须核实后再定 |

## 4. 维护方法（HTTPDNS 须手工维护）

1. **上游已死，须另找活源**：BlockHttpDNS.list 的上游 blackmatrix7 已归档停更（快照 2025-06-06），列表本身不再更新。后续新增 HTTPDNS 端点须从三处发现：① 阿里云/腾讯云/百度/火山引擎/华为云的官方 HTTPDNS 文档；② 新 App 抓包出现 `httpdns` / `httpsdns` / `dns` 字样主机名；③ anti-AD 等域名列表的更新（其收录的 HTTPDNS 域名可作线索，但须先核实再并入）。
2. **每季度复核一次**（建议与模块版本发布同步）：对 16 条保留的域名/后缀做 DNS 解析，确认仍解析到 HTTPDNS 服务、未改作他用；对 41 条 IP 做归属复核（whois＋443 端口探测），确认仍属同一厂商的 HTTPDNS 服务。
3. **IP 轮换即剔除/替换**：IP-CIDR 行是快照，厂商随时可能轮换解析 IP。复核发现某 IP 已改属他用或不再响应，立即从模块删除（不得留着赌它还是 HTTPDNS）；发现新的 HTTPDNS 解析 IP，经核实后按 `IP-CIDR,<ip>/32,REJECT,no-resolve` 格式补入。
4. **新增端点先待验证**：新发现的 HTTPDNS 主机名一律先记入待验证清单，核实厂商与用途（是否为通用解析服务、有无业务功能混用）后再决定并入；OPPO/网易等 DROP 厂商的 HTTPDNS 保持跳过，除非 P1 决定覆盖相关 App。
5. **不得去掉 `no-resolve`**：全部 IP-CIDR 行均带 `no-resolve`（IP 封堵不触发 DNS 解析，避免解析环路与额外开销），维护与补入时须保留该后缀。
6. **版本记录**：每次复核在模块更新日志中记一笔（复核日期、剔除/新增条数、上游来源），避免快照无声过期。

## 5. 统计

| 项 | 数 |
|---|---|
| 审计条数 | 63（域名/后缀 22＋IP-CIDR 41） |
| 保留 | 57（域名/后缀 16＋IP-CIDR 41） |
| 不并入（保持跳过） | 5（网易 ×4、OPPO 推送 ×1） |
| 待验证 | 1（`httpdns.calorietech.com`）＋另 2 条列表外（§3） |
| 维护周期 | 每季度复核一次（见 §4） |
