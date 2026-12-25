# 第十一阶段 · 去广告模块多源对标与稳定性全面加固报告（2026-12-14）

- 日期：2026-12-14
- 分支：`dev/v2-rebuild`
- 目的：结合 `johnshall/Shadowrocket-ADBlock-Rules-Forever` 及主流 Shadowrocket/Surge 去广告生态仓库对标，合入真机反馈修复、清零第九/十阶段遗留的高/中/低危脚本与正则缺陷，并补齐高信噪比域名层与 HTTPDNS 缺口。

## 1. 上游生态调研与对标结论

| 仓库 | 定位 | 许可证 | 规模特征 | 结论与采用策略 |
|---|---|---|---|---|
| `johnshall/Shadowrocket-ADBlock-Rules-Forever` | Shadowrocket 一体化分流 + 广告 `.conf`（`build` 分支每日构建） | CC-BY-SA-4.0 | `sr_cnip_ad.conf` 59,618 行 / 2.35 MB（59,005 域名 REJECT，多为随机短命网页广告域）；无 App 内响应改写/脚本 | **不整库并入**（协议传染 + 体积过大易触及 iOS 50MB PacketTunnel 内存上限）。仅作**分流分层参考**（`DOMAIN-SUFFIX,cn,DIRECT` + 白名单结构已用于场景配置）及**域名层交叉验证源**。 |
| `privacy-protection-tools/anti-AD` | 中文区 + 国际广告域名聚合 | **MIT** | `anti-ad-surge.txt` 101,925 条 | **唯一可无摩擦并入 MIT 仓库的域名底源**；仅筛选与其他上游交叉验证的高信噪比差集。 |
| `SukkaW/Surge`（`ruleset.skk.moe`） | 精选高信噪比广告 / 遥测 / HTTPDNS | 公开规则集（仅作交叉参考） | `reject.conf` 417 条 + `reject-drop.conf` 44 条 | 实测 `Van-ADBlock` 已覆盖其约 90%；剩余高价值条目经 `anti-AD` (MIT) 交叉确认后补齐，剔除推送/CDN 误杀项。 |
| `Cats-Team/AdRules` | 大体量中文广告域名合并库 | 无明确根目录 LICENSE（仅作交叉参考） | `adrules_domainset.txt` 226,315 条 | 与 `anti-AD` ∩ `johnshall` 做三源交集验证；在核心平台与主流广告 SDK 范围内仅检出 12 条缺口，全部经 `anti-AD` (MIT) 校验并入。 |

## 2. 本次全部落地优化

1. **合入 2026-12-11 iPhone 真机反馈修复（`ff2e1df`）**：
   - 美团：撤销 `s3plus.meituan.net` 整域拒绝，放行 `waimai-alita`、`ocean-blk-index`、`horn_ios/mergeRequest`、`loadInfo`，移除 2 个多余 MITM 主机（修复「领券」「余额」页面打不开）。
   - 抖音 / 微博 / 携程：补充 `aweme.snssdk.com/aweme/v1/screen/ad`、微博预加载 v1/v2、携程 `json/getAdsList` 开屏/广告拦截。
2. **补齐 27 条多源交叉验证广告 / 遥测 / HTTPDNS 规则**（全部经 MIT 许可 `anti-AD` 验证，同步写入 `Van-Base` 与 `Van-ADBlock`）：
   - 广告 / 遥测 SDK（22 条）：`advertising.com`、`analytics.pointdrive.linkedin.com`、`brdtest.com`、`brightdata.com`、`chartbeat.com`、`cnzz.mmstat.com`、`crazyegg.com`、`demdex.net`、`doubleverify.com`、`fullstory.com`、`hotjar.com`、`imageplus.baidu.com`、`isdspeed.qq.com`、`luminati.io`、`mixpanel.com`、`mountain.zhidao.baidu.com`、`notify6.com`、`notifysrv.com`、`snapads.com`、`tracking.intl.miui.com`、`udd1i5.zhihu.com`、`dataflow.biliapi.com`。
   - HTTPDNS 补强（5 条）：`apidns.kwd.inkuai.com`、`dns.m.sm.cn`、`hdns.ksyun.com`、`httpdns.bcelive.com`、`httpdns.browser.miui.com`。
3. **清零第九/十阶段审计遗留脚本与模块缺陷（Mock 95/95 PASS）**：
   - **H1（fail-open 加固）**：`scripts/weibo_main.js`（顶层持久化 JSON 安全回退 + 入口 `try/catch` + 原始响应未改动直接 `$done({})`）、`scripts/weibo_launch.js`（全文补齐 `try/catch`）、`scripts/youtube.request.js`（入口 `Et()` 外层 `try/catch` 兜底）。
   - **H2（拼多多性能修复）**：`scripts/pinduoduo.js` 切片拼接由平方级 $O(N \cdot K)$ 重写为单遍线性 $O(N)$，1.52 MB / 20,000 个 div 压测耗时从 **25,900 ms → 11 ms**（提速约 2,350 倍）。
   - **M3（小红书守卫）**：`scripts/xiaohongshu.js` `/v6/homefeed` 补 `Array.isArray(obj?.data)` 守卫，修复字符串 `data` 被误拆字符数组。
   - **L1（消除 `eval`）**：`scripts/weibo_main.js` 将 `eval(method)` 替换为显式 `methodHandlers` 映射表，全仓 9 个脚本 `eval(` 清零。
   - **L3 / I2 / I3 / `max-size`**：2 条明文 `http://` 302 目标升级为 `https://`；删除去重漏网死行 `wallpaper.soutushenqi`；修正 `tianqi.2345` 与 `pglstatp-toutiao` 的 `http?:` 笔误为 `https?:`；为抖音和微博 4 条脚本补齐 `max-size=2097152,timeout=5`；清理合集头 3 个无引用的携程残留参数。
4. **修复 `script-path` 分支错位**：
   - 将 `Van-ADBlock.sgmodule`、`Van-AppCleanup.sgmodule`、`Van-YouTube.sgmodule` 中的 `script-path` 由旧 `main/scripts/` 对齐至 `dev/v2-rebuild/scripts/`，避免订阅新版模块时拉取 2026-12-09 旧版脚本（旧版含 Cloudflare Worker 重定向与未清理的微博 Env）。

## 3. 验收结果

| 校验项 | 结果 |
|---|---|
| `Audit/verify-iphone-feedback.py` | **48/48 URL 样例全过**，6 段规则多重集等价，873 MITM 两两不交 |
| `Audit/phase9-proposals/failopen-harness/run.js` | **95/95 PASS，0 FAIL**（较优化前 77/95 清零全部 18 项失败） |
| `scripts/pinduoduo.js` 1.52MB 压测 | **11 ms**（< 5s 超时红线） |
| 静态安全与合规扫描 | 0 重复规则、0 `eval(`、0 `workers.dev`、0 `kelee.one`、0 银行/支付 MITM 命中、0 明文 302、0 无用参数 |

| 生产模块 | 行数 | 字节 | [Rule] | [URL Rewrite] | [Body] | [Script] | [Map Local] | MITM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Van-ADBlock.sgmodule` | 3,910 | 259,275 B | 2,253 | 1,436 | 50 | 24 | 111 | 873 |
| `Van-Base.sgmodule` | 3,073 | 179,944 B | 1,844 | 1,205 | 0 | 0 | 5 | 749 |
| `Van-AppCleanup.sgmodule` | 818 | 77,036 B | 385 | 228 | 50 | 21 | 106 | 122 |
| `Van-YouTube.sgmodule` | 47 | 3,003 B | 24 | 3 | 0 | 3 | 0 | 2 |
