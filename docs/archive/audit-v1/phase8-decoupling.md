# 第八阶段 · 模块解耦设计（phase8-decoupling.md）

- 生成日期：2026-12-10（Asia/Singapore）
- 权威依据：项目执行任务书 §7（低耦合）、§8（性能）、§13（推荐架构）、§19（第八阶段）
- 执行依据：Van 2026-12-10 12:03 定版决定——“模块先保持一个合集，到第八阶段解耦时再拆”
- 基线：`Van-ADBlock.sgmodule` phase7 终态（SHA256 `dd3494c46782d013c3ebc2b84103ce3758028268209595fa83930cb3e2839a66`，4,047 行 / 274,691 字节）
- 本阶段结束：4 个文件（见 §2）；合集 SHA256 `a84fa422b78370a2535531045427a50b148a28770e066c823fe099f952dac5bf`（3,887 行 / 258,395 字节）

## 0. 决定

实施 **方案 B——3 个模块**（§1 对比），不实施最激进的按 App 全拆（方案 A，11 个模块）。方案 A 作为机械后续选项保留：归属表已冻结为构建产物，改一行配置即可产出，不在本阶段硬推。

拆分只做结构变化与去重，不改行为：拆分后三模块的并集与合集逐段多重集一致、MITM 集合一致（build.py 内断言，check.py 第 9 项复核）；check.py 在新结构上全过；build.py 一次构建稳定产出全部 4 个文件。

第四至七阶段的待定项（G1/G2、Bilibili P0、§5.4 九条、滴滴/微博/携程/小红书待定项、双语字幕、URL 清理 Tier 2、S1 工具与 Actions）仍只作提案，**未借拆分并入**。

## 1. 拆分粒度：三个选项与取舍

| 选项 | 形态 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| A | 11 个模块：Base + 10 个 App 各一 | 粒度最细；单 App 开关最灵活；故障隔离最彻底 | 模块数多，安装/维护负担大；跨模块顺序依赖最多（47 组 URL Rewrite 首-match 依赖、61 对 Map Local×URL Rewrite 顺序对、Script×Body 小红书 9+17 行顺序依赖全部变成跨模块依赖）；MITM 共享 host 为 0 但 Rule 掩码关系（45 条 URL Rewrite + 62 个 MITM host 被 Rule REJECT 掩盖）变成跨模块隐性依赖 | 暂缓。归属表已冻结，机械上随时可做；待 Van 在真机上试用 3 模块形态后再定 |
| **B（实施）** | **3 个模块：Base + AppCleanup（10 个 App）+ YouTube** | 模块数少，安装简单；全部跨 App 顺序依赖留在 AppCleanup 内部（与合集内完全一致）；YouTube 独立（冻结的后台播放逻辑与 5 个 arguments 自成一体，与其余 App 零耦合）；Base 与 AppCleanup 之间无顺序依赖（见 §3） | 单 App 无法单独开关（须接受整包 AppCleanup）；AppCleanup 仍是 821 行的大文件 | **实施**。任务书 §7.2“按层聚合、按 App 内聚”的折中形态，也是 §13 推荐架构 |
| C | 2 个模块：Base + 全部 App（含 YouTube） | 最简单 | YouTube 的 arguments 与冻结脚本混入 App 包；YouTube 后台播放冻结逻辑与 App 净化耦合 | 不取。YouTube 有独立的冻结约束与参数面，值得单独成模块 |

判定理由（任务书 §13）：Base 是通用层（广告域名/平台/HTTPDNS/隐私），AppCleanup 是应用层（10 个 App 的专项净化），YouTube 是独立应用层（有冻结逻辑与独立参数面）。三层之间：Base → AppCleanup → YouTube 的加载顺序与合集内 adlite 在前、ultra 在后的顺序一致（§3）；层间无交叉引用（MITM 共享 host 为 0，Rule/URL Rewrite 跨层重复组为 0，见 §3 核对结果）。

## 2. 模块清单（实测数，build.py 输出）

| 模块 | 文件 | 行数 | 大小 | [Rule] | [URL Rewrite] | [Header Rewrite] | [Body Rewrite] | [Script] | [Map Local] | MITM |
|---|---|---|---|---|---|---|---|---|---|---|
| 合集（兼容件） | `Van-ADBlock.sgmodule` | 3,887 | 258,395 B | 2,227 | 1,441 | 1 | 50 | 24 | 111 | 875（含 1 排除项） |
| 基础 | `Van-Base.sgmodule` | 3,047 | 179,092 B | 1,817 | 1,208 | 1 | — | — | 5 | 749（含 1 排除项） |
| App 净化 | `Van-AppCleanup.sgmodule` | 821 | 76,938 B | 386 | 230 | — | 50 | 21 | 106 | 124 |
| YouTube | `Van-YouTube.sgmodule` | 47 | 2,973 B | 24 | 3 | — | — | 3 | — | 2 |

- 合集头不变（`#!name=Van 去广告`，8 个 arguments 全留；其中携程 3 个开关已无任何引用——见 phase8-dedup.md §4，仅作无害的 UI 开关保留）。
- Base 头：`#!name=Van 基础去广告`，无 arguments。
- App 净化头：`#!name=Van App 净化`，无 arguments（携程 3 个开关随死代码行删除而不再声明）。
- YouTube 头：`#!name=Van YouTube`，5 个 YouTube arguments（屏蔽上传按钮/屏蔽选段按钮/屏蔽Shorts按钮/字幕翻译语言/启用调试模式）。
- Bilibili 的 8 行（[Rule] 2、[URL Rewrite] 6，全是 `manga.bilibili.com`，adultramax 残留）留在 AppCleanup 内，不单独成模块；是否删除另案定（见 phase8-report §6）。
- 57 条 302 重定向（含 54 条盗版软件站域名指向官网）全部留在 Base，未删除；是否保留待 Van 定（见 phase8-report §6）。

## 3. 归属方法（实现在 build.py Phase 8 段）

- [Rule]：按行内全部域名 token 的注册域归属（APPS 注册域表，源自 phase8 审计的 analyze.py）。
- [URL Rewrite]：按 pattern 部分的 host token 归属（alternation 展开），fallback 为 pattern 部分全行 token；空格分隔的 302 行只取目标 URL 之前的部分（目标 URL 的域名不参与归属）。
- [Body Rewrite]/[Script]：按 `# ---- App ----` 块名归属。
- [Map Local]：按 pattern host 的注册域归属。
- 无 App token 的行归 Base；多 App 行归 Base 并告警（本次 0 条）。

归属纠正（相对 phase8 审计的 attribution.json 全行 token 表，复核见 phase8-dedup.md §6）：
- 26 条 URL Rewrite 行：host 含 alternation 分组（如 `api.(pinduoduo|yangkeduo).com`、`weibo.c(n|om)`），全行 token 法因括号断不开而误判为 Base；host 法正确归入所属 App（拼多多 1、小红书 7、微博 5、抖音 7、淘宝 6）。
- 3 条 302 行（`translate.google.cn`、` (www.)?(g|google).cn`、`(ditu|maps).google.cn`）：全行 token 法因目标 URL 含 `google.com` 而误判为 YouTube；host 法正确归入 Base。
- 另 2 条 302 行（`(www.)?taobao.com`、`(www.)?jd.com`）：host 即淘宝/京东，归入 AppCleanup。
- 纠正后 YouTube 的 [URL Rewrite] 为 3 条（`*.googleapis.com` 的 adsmeasurement/log_event/ad_break），均为油管广告接口，正确。

## 4. 加载顺序与等价性

启用顺序：**Base → AppCleanup → YouTube**（README 与各模块 desc 中均已注明）。顺序依据：
- 合集内 adlite 行在前、ultra 行在后；Base 主要承载 adlite 侧，AppCleanup 主要承载 ultra 侧，顺序一致。
- 47 组 [URL Rewrite] 首-match 依赖（`reject-200` 在前、`reject` 在后）全部在同一模块内（Base 内部或 AppCleanup 内部），跨模块同 pattern 组为 0（build.py 实测：cross-module groups kept whole: 0）。
- 27 条 [Rule] 子→父顺序依赖全部在同一模块内。
- Map Local×URL Rewrite 的 61 对同端点配对全部在同一模块内（AppCleanup），顺序关系与合集内一致。
- 小红书 Script×Body 的 9+17 行顺序依赖全部在 AppCleanup 内。
- [Rule] REJECT 对 45 条 URL Rewrite host 与 62 个 MITM host 的掩盖关系：拆分后仍然成立（掩盖方与被掩盖方在同一模块内，或掩盖方在先加载的 Base 内）。

等价性（build.py 内断言，失败即构建失败；check.py 第 9 项独立复核）：
- 逐段多重集：三模块并集 == 合集（[Rule] 2,227、[URL Rewrite] 1,441、[Header Rewrite] 1、[Body Rewrite] 50、[Script] 24、[Map Local] 111）。
- MITM 集合：三模块并集 == 合集（875，含 1 排除项）；三模块 MITM 两两不交。
- 顺序保持：合集各段的行是 phase7 合集各段行的子序列（仅删除，无重排、无新增）——diff 核对见 phase8-report §7。

## 5. 故障隔离

- 只装 Base：通用广告域名/平台拦截生效；10 个 App 的专项净化与油管增强不生效；MITM 仅 749 个 host。
- 只装 AppCleanup：App 专项净化生效，但通用广告域名层缺失——大量广告域名不再被 [Rule] 拦截（App 专项只覆盖本 App 的业务接口）；MITM 仅 124 个 host。
- 只装 YouTube：仅油管 24 条 Rule + 3 条 URL Rewrite + 3 条 Script 生效。
- 任一模块损坏/停用不影响其余模块加载（Shadowrocket 按模块列表顺序独立求值；无跨模块引用：script-path 全部指向仓库 `scripts/`，不指向其它模块）。
- 回滚：合集 `Van-ADBlock.sgmodule` 保留，去重后，与拆分前行为一致（仅删除零行为变化的行，见 phase8-dedup.md）；Van 当前装的 1c3b5ee8 可直接回退到合集新版，无需换模块。

## 6. 未拆分的与后续选项

- 方案 A（11 模块）机械上随时可做：归属表已冻结为构建产物（`_rule_mod`/`_urlrw_mod`/`_map_mod`/`_body_mod`/`_script_mod`），改装配表即可产出；待 Van 试用 3 模块形态后决定。
- `Van-ADBlock.sgmodule` 作为合集兼容件保留，不删除；何时下线合集、只留拆分模块，待 Van 定。
- build.py、check.py、sources/、reference/ 未进仓库（仓库自包含问题仍待 phase 10 决定，见 phase 4 报告）；本次推送文件见 phase8-report §8。
