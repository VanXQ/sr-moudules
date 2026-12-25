# 第五阶段 · 阶段总报告（App 专项）

- 生成日期：2026-12-10（Asia/Singapore）
- 阶段：第五阶段（主流 App 开屏、内置、信息流和营销行为净化）——提案与审计
- 分支：`dev/v2-rebuild`（上一 commit `06ce1ff3`；本次推送后 commit SHA 见 §9）
- 权威依据：项目执行任务书 §5 / §6.2 / §7 / §8 / §10 / §11 / §15 / §18
- 基线（本阶段开始，已核实）：`Van-ADBlock.sgmodule` SHA256 `e8e704730d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56`（4,052 行 / 275,073 字节，第四阶段终态）
- 本阶段结束：**模块零改动**（SHA256 不变，见 §3）。本阶段只产提案、审计与候选脚本，未并入模块——按 Van 2026-12-10 11:44 口径（未定项先放提案），且构建管线因安全提示未执行（见 §7.1）。
- 真机验证：**尚待真机验证**。本报告所有“通过”均为静态/模拟验证，不得误读为真机验收。

## 0. 结论先行

- 四位 worker 全部完成，交付 6 个新文件（§8），生产文件零改动（`Van-ADBlock.sgmodule`、`scripts/`、`sources/` 的 mtime 均未变，worker 汇报与整合核验一致）。
- **滴滴**：独立重写收尾为完整候选脚本 `Audit/phase5-proposals/didiAds.js`（自研、MIT、fail-open、IIFE＋`return $done(...)`），Node harness **78/78 通过（整合者独立重跑，exit 0）**。核对发现并修正了 phase 4 草案的 2 处问题：① 严重 bug——草案 `keep()` 按元素整体比对字符串，`bottom_items` 元素是对象时会清空全部 bottom_items（沙箱复核得 `[]`）；② `$done({})` 后不返回，畸形 JSON 时后续 `obj.data` 抛 TypeError。4 项待定均有推荐（§6.1）。
- **微博**：W-1 推荐**放弃 Rule 提案**（`ad/preload` 已被模块第 3,251 行覆盖，净新增只有 `push/active` 与 `client/addlog_batch`；前者是推送注册/激活，拦截最可能导致推送收不到；维持现有 URL Rewrite `- reject-dict`）。W-2 推荐改写为 `DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT`（后缀升序块内排序号 255，远在 `uve.weibo.com,DIRECT` 的 1008 之前，顺序由排序本身保证；显式增补的 DOMAIN 形式会落在其后、到货即死）。微博脚本只读审计：无外发/窃取行为，发现 4 项问题（留待重写时修）。
- **携程**：来源 `CtripAdBlock.sgmodule`（LOWERTOP，无许可证，19 行）审计完成：5 条中 2 条缺失（TCP 网关主机）、1 条 jq 已是死规则（同接口被 4 条 URL Rewrite＋1 条 Map Local 整端点拦截）、其余已存在。来源里**没有独立开屏端点**（开屏即同一广告接口里类型值 5 的条目）；最大风险是 TCP 网关快通道可能绕过 MITM，须抓包确认。推荐自研抓包验证优先（R-1～R-5），无需另行审计。
- **小红书**：RuCu6 引用定性为**静态出处标注＋自包含本地哨兵字符串，不是功能性远程依赖**（全文无 fetch/`$httpClient`/eval/import/require；哨兵只由本脚本写、只由本脚本读；模块内 "rucu6" 命中为 0）。推荐维持原状记 unverified；自有重写列为后续专项（约 400–500 行，须先建 17 个端点的真实响应基线）。jq 转 JS 范围评估完成：35 条逐条列出，15 条与现有 JS 端点重叠、20 条为 jq 独有端点；转写约新增 350–550 行，F5 `payment_marketing` 建议默认不转。
- **构建期清理**：4 组逐组核实精确行号，统一方案为全部归一到 `reject-200`，净减 5 行、无覆盖损失；但只出规格 `Audit/phase5-cleanup-spec.md`，未应用（构建未执行，见 §7.1）。另纠正 phase 4 文档两处：京东两行是近重复而非“完全重复”（`https:` vs `https?:`），其标注行号已过期（2263/2683 → 实测 2443/2863）。
- 需 Van 定的事项：phase 4 的 12 项仍待定（本阶段对其中多项给出推荐，见 §6）；新增 RuCu6 最终定性、jq 转 JS 立项、F5 去留、携程 R-1～R-5 抓包授权等（§6.5）。

## 1. 四位 worker 工作汇总

### 1.1 Worker 1 — 滴滴独立重写收尾（`Audit/phase5-didi-proposal.md`、`Audit/phase5-proposals/didiAds.js`、`Audit/phase5-proposals/didiAds.test.js`）

- 核对：提案 JS 与模块内 5 条 jq（第 3861–3865 行，与 `DiDiClean.sgmodule` 逐字一致）逐字段比对——我的页 5 卡删除、钱包卡只留「优惠券」、首页底部导航、场景列表、元图横幅、行程中组件全部一致；两处有意分歧即待定①②。
- 修正 phase 4 草案 2 处问题（均经沙箱复核证实）：① `keep()` 对象比对 bug（见 §0）；② `$done({})` 后不返回。候选脚本改为按 `.title` 比对、IIFE＋`return $done(...)`（仓库既有写法），另加非对象 JSON 守卫。
- 测试：`node didiAds.test.js` **78/78 通过，exit 0**（整合者独立重跑一致）。覆盖 5 主端点＋`/common/v5` 的广告响应／无广告透传／缺失字段，通用 fail-open（空体、畸形 JSON ×2、非对象 JSON 数字／字符串／null／数组），Script pattern 校验（覆盖 5 端点含 `:443` 与查询串变体，不路由 v5，不匹配无关端点／me2／其他主机）；每次运行断言 `$done` 恰好调用一次。
- 勘误（与 phase 4 文档出入）：kelee.one Map Local 行已不在模块中（grep 0 命中）；Map Local 滴滴相关现为 17 条非 18 条；模块现 4,052 行非 3,873 行；`hd.xiaojukeji.com/d` 只有 URL Rewrite 第 3,069 行，无 Map Local 行。U-1～U-6 缺失状态复核无误（`getMulti`/`xpget`/`fast`/`slow`/`dynamic/conf` 全文 0 命中；货运网关仅有 Map Local 的 `multiDisplayV` 一条）。
- 4 项推荐（§6.1）：① carmate 去掉留 3 项；② bottom_items 并集 3 项；③ `/common/v5` 代码保留、路由暂缓；④ U-3～U-6 不整接口拦截（U-3 按 `api=` 参数精确拦截，U-4/U-5/U-6 改 JS 字段级过滤）；U-1/U-2 可随 JS 一并实施、无须先抓包。

### 1.2 Worker 2 — 微博 W-1/W-2 分析＋携程审计（`Audit/phase5-weibo-proposal.md`、`Audit/phase5-ctrip-audit.md`）

- W-2 顺序约束（整合者复核一致）：`DOMAIN-SUFFIX,uve.weibo.com,DIRECT` 在模块第 **1,419 行**（邻行 1,418 `app.tubemaxapp.com,PROXY`、1,420 `huodong.weibo.cn,REJECT`）。关键发现：[Rule] 段是多源分块拼接（不是全局有序表），而 v2 域名层输入的 A 节是类型分块——1,091 条 DOMAIN-SUFFIX（升序）在前、381 条 DOMAIN（升序）在后，`uve.weibo.com,DIRECT` 在后缀块序号 1008/1091；若构建按文件顺序输出，DOMAIN 形式的 W-2 将落在 DIRECT 行之后、到货即死。构建管线未读（本阶段禁区），无法确认有无置顶例外机制，故不得假定位置稳定。推荐改写为 SUFFIX 形式（排序号 255，顺序由排序本身保证），另要求构建后断言两行行号顺序。W-2 生效后第 4,017 行 Map Local 与 MITM 中的该主机条目将不可达，属无害冗余。
- W-1 推荐 (c)（整合者复核一致）：`ad/preload` 已被模块第 3,251 行覆盖（`\d` 含 `/2/`），W-1 净新增只有 `push/active` 与 `client/addlog_batch`，模块内对后两者零覆盖。`push/active` 是推送注册/激活（APNs 令牌登记），拦截最可能导致微博推送通知收不到——不能以已拦的 `gw5/gw6.push.mcp.weibo.cn`（第 1,552–1,553 行，另一条推送通道）论证风险不存在。`client/addlog_batch` 是日志批量上报，拦它无广告价值，且 REJECT-DROP 的静默丢弃易致客户端重试/超时等待；对启动期请求，立即返回空字典优于静默丢弃，phase 4“Rule 层更彻底”的说法不成立。(b) 按字面执行等于重复建设；(a) 收益为零新增广告拦截、风险为用户可见功能损失。如 Van 坚持要拦遥测或推送注册，须各自单独立项、抓包先行。
- 微博脚本只读审计（整合者抽查一致）：`weibo_main.js:714` 确有 `eval(method)`；`weibo_launch.js:21` 确为 `return JSON.stringify(data) + 'OK';`（非法 JSON，客户端目前容忍）。两脚本与 `sources/` 副本逐字节一致；主流程只读 `$request.url`/`$response.body`，无 Cookie/Token/请求头访问，无 `new Function`。发现 4 项问题（下次重写时修，本阶段不改文件）：① `eval(method)`——输入仅为三张硬编码表的固定字符串，低风险但应改为函数表映射；② 单行压缩的 Env 工具类含未调用的联网能力（`$httpClient`/`$task.fetch`/`getScript`/向 BoxJs 本地 API POST 的 `runScript`），主流程只用了 `getdata`/`done`，建议精简；③ 两脚本主流程 `JSON.parse` 均无 try/catch，解析失败时 `$done` 不执行、只依赖运行时回落，非显式 fail-open；④ `weibo_launch.js` 返回非法 JSON（见上），另该脚本把 `show_push_splash_ad` 置 false，与 W-1 的 push 联动疑问呼应。
- 携程审计（整合者抽查一致）：来源 19 行，Rule 3、Body Rewrite 1、MITM 1。贡献映射 5/5 已定：① 广告埋点主机——模块第 2,159 行已存在且更宽（DOMAIN-SUFFIX）；②③ 两条 TCP 网关主机——缺失，模块内零命中；④ tripAds jq——模块第 3,867 行已存在，占位符与头部 `#!arguments` 的三开关对应，但**实际不可达（死规则）**：第 2,997/3,533/2,737/2,996 行 URL Rewrite 与第 4,042 行 Map Local 对同一接口整端点拦截，jq 永远看不到真实响应（整合者复核：上述 5 行均存在，第 3,867 行 jq 文本一致）；⑤ MITM 主站域名——已存在。模块另有非来源的携程行（Rule 2,093/2,095/2,280、URL Rewrite 2,995、Map Local 4,043）。
- 携程开屏缺口在验证层而非规则层：① 整端点拦截是否误伤座位数组里的正常业务内容（须捕获真实响应判定）；② TCP 网关风险最大——来源自述“去广告不生效时改为 REJECT 强制回退 HTTPS”，即网关走 TCP 快通道绕过 MITM，若携程用它下发开屏，现有规则全部看不见，须抓包确认应用是否使用该通道；③ 素材缓存干扰，验证须覆盖清缓存冷启动。推荐自研抓包验证优先（R-1～R-5），无需另行审计。决策点：响应纯广告则保留整端点拦截、删除已死的 jq 与 Map Local；混合内容则删整端点拦截、改由重写版精细 jq 过滤；网关仅在证实承载广告时才讨论处置。另：模块第 3,867 行 jq 与该无许可证来源逐字一致，长期保留须重写或取得授权（Sources.json 已有相同记录）；若走整端点拦截路线，该行随死规则删除、风险同步消除。

### 1.3 Worker 3 — 小红书 RuCu6 定性＋jq 转 JS 范围评估（`Audit/phase5-xiaohongshu-rucu6.md`，420 行）

- 定性（整合者复核一致）：全仓库 "rucu6" 命中仅 3 处，全部在 `sources/ukix-xiaohongshu.js` 与 `scripts/xiaohongshu.js` 内（两文件 SHA256 相同，`8ebc2e29…`，414 行）：第 2 行头注释出处标注（`引用地址 https://raw.githubusercontent.com/RuCu6/Loon/main/Scripts/xiaohongshu.js`）、第 246 行读哨兵（`if (videoFeedUnlock?.gayhub === "rucu6")`，`/v4/note/videofeed` 分支）、第 388 行写哨兵（`videoFeedUnlock = { gayhub: "rucu6" };` 后写回 `$persistentStore`，`/v10/note/video/save` 分支）。全文 grep `fetch(`/`$httpClient`/eval/import/require 均为阴性——脚本不发起任何网络请求、不加载远程代码，只用 `$request`/`$response`/`$done`/`$persistentStore`。哨兵是只由本脚本写、只由本脚本读的闭环本地标记（`gayhub` 为 "github" 的故意错拼），RuCu6/Loon 404 对运行时零影响。模块本体 `Van-ADBlock.sgmodule` 内 "rucu6" 命中为 0，12 条脚本行全部指向自有仓库。唯一实际风险在许可证层面：直接上游 ukix 为 MIT，但原始出处 RuCu6/Loon 2026-12-10 核查 404、许可证无法验证，公开分发合规状态存疑（与任务书“无许可证、来源不明不得直接进入公开生产仓库”对照）。
- 三种处理推荐：(a) 维持原状（引用记 unverified）——**推荐**：零改动、零断裂；风险仅是未证实也未证伪的许可证存疑，而运行安全已证阴性；直接上游 MIT 且头注释如实署名，保留引用是诚实做法。(b) 删掉引用——不推荐：删头注释不断运行、但断溯源链且更不合规（去署名分发他人代码）；删哨兵字符串则分读写两侧：只改一侧会让 `/v4/note/videofeed` 的“禁止保存视频”解锁收集永久静默失效，两侧同步改仍有旧值迁移窗口；且两者都不解决许可证问题，是假动作。(c) 自有代码重写——长期正确方向，但列为后续专项：约 400–500 行重写（若合并 jq 转换约 700–900 行），最大成本是先建 17 个端点的真实响应基线（当前脚本 `test_status: 未实测`，无真机基线可做差分对比），且须定哨兵迁移策略。建议与 jq 转 JS 的抓包工作合并立项、一次抓包两次复用，实施本身须 Van 另行拍板。报告附了 (a) 的每轮静态复核清单与 (c) 的验收清单。
- jq 转 JS 范围评估：**35 条**，模块 `[Body Rewrite]` 第 3869–3903 行，与 `sources/Xiangwan-Xiaohongshu.sgmodule` 的 35 条逐行字节一致；模块 jq 总计 57 条。报告逐条列出端点＋变换（A 信息流 11 条、B 搜索 6 条、C 详情/组件 6 条、D 配置/开屏 3 条、E 直播带货 4 条、F 其他 5 条）。重叠分析：15 条与现有 12 条 JS 行端点重叠（多为补充判定，如 `pgy` track_id、`note_attributes`、`order_cooperate`）；**20 条是 jq 独有端点**（localfeed、dualfeed、直播系列、search/trending、payment_marketing 等），转换后是新激活能力而非等价迁移。依据：任务书 §8.1 虽把原生 JQ 排在 JS 之前，但同节要求结合客户端机制；`research/compat.md` §5.6.3 定论 Shadowrocket 下 Body Rewrite/jq 无官方确认、仓库内一律用 JS，因此 35 条目前应视为大概率静默失效，转 JS 后行为会变，必须逐端点真机验证；且须并入现有脚本（§8.2 禁止两个脚本重复解析同一响应），JS 守卫须放宽 host（`live-go/live-mall/live-room/search`，MITM 已覆盖，无需新增）。工作量：新增约 350–550 行 JS（文件将近 800–900 行），纯转写约 1–1.5 个专注工作段（不含抓包与真机验证）；复杂条目为 D3 侧边栏白名单（`reduce` 分隔符状态机）、C3 `walk` 递归、F4 字符串内 JSON 往返。最高价值：localfeed A4–A5（JS 未覆盖的 feed 面）、homefeed/videofeed 补充判定、搜索 B1。最高风险：F5 `payment_marketing`（第 3,903 行，支付相关接口，任务书默认禁改写，建议默认不转）、D3、C3、F4、B2–B3。抓包验证分 P0/P1/P2 三档列明，P0 为 F5、D3、C3、F4、localfeed。

### 1.4 Worker 4 — 构建期清理 4 组规格（`Audit/phase5-cleanup-spec.md`，211 行）

- 核实对象为 `Van-ADBlock.sgmodule`（4,052 行，HEAD 06ce1ff3），4 组全部位于 `[URL Rewrite]` 段（起于第 2,302 行）。每组现状行均已原样引用＋行号写入规格（整合者已通读全文复核）。
- 京东：**近重复（非提案所称“完全重复”）**——第 2,443 行 `^https:\/\/...`（仅 https）vs 第 2,863 行 `^https?:\/\/...`（http/https），动作同为 reject-200；统一保留 2,863 行文本，删 2,443 行。提案标注的行号 2263/2683 已过期，实测为 2443/2863。
- 拼多多：同一端点动作不一致属实——第 2,544 行 `- reject-200` vs 第 3,603 行 `- reject`（正则等价，`\/` vs `/` 写法差异）；统一保留 2,544 行，删 3,603 行。
- 滴滴：两端点各一组动作不一致属实——get 端点第 2,359 行（无 `^`，reject-200）vs 第 2,870 行（有 `^`，reject）；mget 端点第 2,358 行（无 `^`，reject-200）vs 第 2,869 行（有 `^`，reject）；统一每端点一行，取带 `^` 的 pattern＋reject-200。附注：mget 在 `[Map Local]` 另有第 3,941/3,942 两行返回 `{}` 200 JSON，本次不动，但须真机确认与 URL Rewrite 同命中时的生效顺序。
- 闲鱼：近重复属实——第 2,673 行 vs 第 3,455 行（`(g-)?` 超集），MITM hostname 段已含 `g-acs.m.goofish.com`，扩展有实际意义；统一保留 3,455 行，删 2,673 行。附注：第 3,813 行窄端点（`mtop.taobao.idlecommerce.splash.ads - reject-dict`）不在本次清理内，但可能已被宽泛行遮蔽，建议验证时顺带确认。
- 统一口径：全部归一到 `reject-200`（200 空响应），与淘宝/闲鱼开屏既有口径一致；语义依据：开屏配置接口期望 200+JSON，404 易触发 App 重试/延迟/错误分支，200 空体则被当作「无开屏内容」正常继续。净效果：URL Rewrite 段减少 5 行（京东 1、拼多多 1、滴滴 2、闲鱼 1），无新增端点、无覆盖损失。行为不变论证与风险：拼多多、滴滴的 `- reject` 行均排在 `- reject-200` 行之后，按 Shadowrocket「首条匹配胜出」常规语义，当前生效的已是 reject-200，统一后预期行为不变；但该前提本身须真机验证——若实现为末条胜出，统一会改变行为。规格末尾「落点说明」已用功能性语言描述清理位置（URL Rewrite 装配完成后的显式去重/归一化步骤，合并 adlite＋adultramax 之后、写出之前），未写 `build.py` 的具体代码修改。

## 2. 本阶段实际改动

### 2.1 模块与生产文件：零改动

- `Van-ADBlock.sgmodule` 未动（SHA256 与基线一致，见 §3）；`scripts/`、`sources/`、`build.py`、`check.py` 均未动。
- 未动 main 分支、未 force push、未自动合并、未创建 PR（PR 在第十阶段）。
- 未向 Van 发消息。

### 2.2 新增文件（6 个，均为 Audit/ 提案与审计）

| 文件 | 内容 |
|---|---|
| `Audit/phase5-didi-proposal.md`（220 行） | 滴滴重写提案全文：核对表、4 项分析＋推荐、U-1/U-2 评估、实施步骤、抓包清单 |
| `Audit/phase5-proposals/didiAds.js`（111 行） | 滴滴候选脚本（自研 MIT、fail-open、IIFE＋`return $done(...)`；文件头注明 PROPOSAL、未并入模块） |
| `Audit/phase5-proposals/didiAds.test.js`（388 行） | Node 测试 harness（无依赖、mock＋vm 沙箱），78/78 通过 |
| `Audit/phase5-weibo-proposal.md`（22,672 字节） | W-1/W-2 分析＋推荐、微博脚本只读审计、抓包验证清单 11 项 |
| `Audit/phase5-ctrip-audit.md`（15,813 字节） | CtripAdBlock 来源审计、贡献映射、开屏缺口、R-1～R-5 抓包验证清单 |
| `Audit/phase5-xiaohongshu-rucu6.md`（420 行） | RuCu6 引用定性（逐行证据）、三种处理分析＋推荐、jq 转 JS 范围评估、Van 待定 6 项 |
| `Audit/phase5-cleanup-spec.md`（211 行） | 构建期清理 4 组精确规格（现状行＋行号、统一后的一行、理由与风险、落点说明） |

### 2.3 台账更新

- `Audit/coverage-matrix.json`：更新 4 个条目（滴滴、微博、小红书、基础/开屏广告）的 notes；条目总数 52 不变，状态计数不变（无状态迁移：implemented 13、partial 10、not_supported_yet 22、abandoned_license 4、abandoned_security 2、failed 1）。
- `Audit/Sources.json`：无新增条目（本阶段使用的来源 fmz200、DiDiClean、ukix、LOWERTOP、RuCu6 均已在 phase 3/4 登记；无新上游引入）。
- `THIRD_PARTY_NOTICES.md`：无改动。

## 3. 计数变化（重建前后，`Van-ADBlock.sgmodule`）

| 段 | 阶段开始 | 阶段结束 | 变化 |
|---|---|---|---|
| 总行数 | 4,052 | 4,052 | 0 |
| 文件大小 | 275,073 B | 275,073 B | 0 |
| SHA256 | `e8e70473…64a56` | `e8e70473…64a56` | 0 |
| [Rule] | 2,291 | 2,291 | 0 |
| [URL Rewrite] | 1,535 | 1,535 | 0（清理规格净 -5 行，待构建应用） |
| [Body Rewrite] | 57 | 57 | 0 |
| [Script] | 24 | 24 | 0（滴滴候选脚本未登记） |
| [Map Local] | 111 | 111 | 0 |
| MITM host | 1,154 | 1,154 | 0 |

## 4. 测试结果

### 4.1 滴滴候选脚本 Node harness

- `node Audit/phase5-proposals/didiAds.test.js`：**通过 78/78，失败 0，exit 0**（worker 运行＋整合者独立重跑，两次一致）。
- 覆盖：5 主端点＋`/common/v5` 的广告响应／无广告透传／缺失字段；通用 fail-open（空体、畸形 JSON ×2、非对象 JSON 数字／字符串／null／数组）；Script pattern 校验（覆盖 5 端点含 `:443` 与查询串变体，不路由 v5，不匹配无关端点／me2／其他主机）；每次运行断言 `$done` 恰好调用一次。

### 4.2 其余均为静态分析（无模拟 harness、无真机）

- W-1/W-2、RuCu6、携程、清理 4 组：均为文件比对与语义分析，无模拟测试、无真机验证。
- `check.py` 本阶段未跑（模块未改；构建管线未执行，见 §7.1）。上次通过状态仍为 phase 4 的 8/8 全过。

### 4.3 真机验证：尚待真机验证

- 未做真机验证：滴滴 JS 生效后 5 条 jq 的删除（先立后破）、U-1/U-2 上线后验证、W-2 改写后顺序、清理 4 组的「首条匹配胜出」前提、携程 TCP 网关是否承载广告、jq 转 JS 后的 35 条端点行为，均须真机/抓包验证。不得将本报告的静态通过误读为真机验收。

## 5. 暂缓项及原因（只作 `Audit/` 提案留存，未并入模块）

| # | 事项 | 提案文件 | 暂缓原因 |
|---|---|---|---|
| 1 | 滴滴独立重写（JS `scripts/didi/didiAds.js`＋U-1～U-6） | `Audit/phase5-didi-proposal.md`、`Audit/phase5-proposals/didiAds.js` | Van 的 4 个设计问题未定（§6.1）；U-3～U-6 须抓包验证；5 条 jq 须“先立后破”（JS 验证生效后再删） |
| 2 | 微博 W-1/W-2 | `Audit/phase5-weibo-proposal.md` | W-1 推荐放弃 Rule 提案（见 §6.2）；W-2 建议改写为 SUFFIX 形式，待 Van 定 |
| 3 | 携程开屏（R-1～R-5 抓包验证） | `Audit/phase5-ctrip-audit.md` | 须抓包：真实响应结构、TCP 网关是否承载广告、清缓存冷启动对照 |
| 4 | 小红书 RuCu6 三种处理 | `Audit/phase5-xiaohongshu-rucu6.md` | 推荐维持 unverified；重写列为后续专项，须 Van 定 |
| 5 | 小红书 jq 转 JS（35 条） | `Audit/phase5-xiaohongshu-rucu6.md` | 范围评估完成；是否立项、分批范围、F5 去留须 Van 定；转写后须逐端点真机验证 |
| 6 | 构建期清理 4 组（URL Rewrite 净 -5 行） | `Audit/phase5-cleanup-spec.md` | 规格已完成；构建管线因安全提示未执行（§7.1），待确认后应用 |
| 7 | §5.4 的 9 条已修剪 App 专属域（优酷 ×3、爱奇艺 ×3、喜马拉雅 ×2、`stats.chinaz.com`） | `Audit/phase4-splash-proposals.md` §4（phase 4 遗留） | P1 决定：取决于是否覆盖这三家 App；本次不悄悄加回 |
| 8 | 隐私 16 条待验证、HTTPDNS 待验证项 | phase 4 遗留 | 归属或用途无法从公开资料确认，须厂商文档或抓包核实；不猜、不删，保持现状 |
| 9 | 滴滴小桔充电页去广告 | phase 4 遗留（worker 2） | kelee.one 脚本拿不到也不可转载，该页净化只能日后独立重写；是否立项由 Van 定 |

## 6. 需 Van 定的事项清单

### 6.1 滴滴 4 项（本阶段推荐已出）

1. **首页顶部导航是否保留 `carmate`**（车主服务入口）：推荐**去掉，留 3 项**（Van 为乘客身份，无车主侧需求；改一行即可恢复）。
2. **钱包卡 bottom_items 保留清单**：推荐**并集 3 项**（省钱套餐＋天天神券＋出行里程，少删多留；日后收紧改一行）。
3. **`/common/v5` 小程序过滤是否纳入**：推荐**代码保留、路由暂缓**——Script pattern 暂不扩展，待抓包确认宿主域名＋Van 确认用滴滴小程序后再定；若 host 是微信域，MITM 范围须另行评估。
4. **U-3～U-6（货运网关与首页快/慢配、动态配置）是否采纳**：推荐**全部不采纳整接口拦截**：U-3 抓包枚举 `api=` 参数后按参数精确拦截；U-4/U-5/U-6 抓包后改 JS 字段级过滤；与 JS 实施解耦。
5. **U-1/U-2**：推荐**可随 JS 一并实施，无须先抓包**（纯活动接口，返回 `{}` 即「无活动」，不碰打车核心链路；同族 `mget` 已在模块内长期整接口拦截且无异常报告；失败模式温和可逆）。实施后须验证首页与活动入口无异常弹窗，有异常立即回退。

### 6.2 微博 W-1/W-2（本阶段推荐已出）

1. **W-1**：推荐**放弃 Rule 提案**，维持现有 URL Rewrite `- reject-dict`（理由见 §1.2）。如 Van 坚持要拦遥测或推送注册，须各自单独立项、抓包先行。
2. **W-2**：推荐**改写为 `DOMAIN-SUFFIX,bootpreload.uve.weibo.com,REJECT`**（而非 phase 4 的 DOMAIN 形式），并要求构建后断言两行行号顺序。W-2 生效后第 4,017 行 Map Local 与 MITM 中的该主机条目将不可达，属无害冗余。

### 6.3 携程（抓包授权）

1. **R-1～R-5 抓包验证是否授权**（冷启动请求枚举、真实响应结构判定、网关连接检查、清缓存对照、必要时自有表述重写 jq）。
2. **决策点（抓包后）**：响应纯广告则保留整端点拦截、删除已死的 jq 与 Map Local；混合内容则删整端点拦截、改由重写版精细 jq 过滤；网关仅在证实承载广告时才讨论处置。

### 6.4 小红书 RuCu6 与 jq 转 JS（本阶段推荐已出）

1. **RuCu6 最终定性**：推荐**维持原状（引用记 unverified）**；自有重写列为后续专项（约 400–500 行，须先建 17 个端点的真实响应基线＋定哨兵迁移策略），是否立项由 Van 定。
2. **jq 转 JS 是否立项及分批范围**：范围评估已完成（35 条，约新增 350–550 行）；是否立项、分几批、是否与 RuCu6 重写合并立项（一次抓包两次复用），由 Van 定。
3. **F5 `payment_marketing`（第 3,903 行）去留**：支付相关接口，任务书默认禁改写，建议默认不转；是否转由 Van 定。
4. **抓包采样授权与方式**：P0/P1/P2 三档已列明（P0 为 F5、D3、C3、F4、localfeed）。
5. **向晚无许可证头下转 JS 按“需求重述、自有实现”口径执行是否认可**。

### 6.5 Phase 4 的 12 项（仍待定，本阶段未改其中未决部分）

ads.google.com 是否继续拦、Apple 遥测 2 条保留、e.crashlytics 定性、play.googleapis.com 定性与 iOS 保留、§5.4 九条是否补回、隐私误伤 4 条删除的回滚可能、滴滴小桔充电页是否立项、真机验证、youtube.response.js 逐行审计——仍按 phase 4 报告 §6 待定（其中滴滴 4 项、微博 W-1/W-2 的推荐见上）。

### 6.6 构建与仓库

1. **构建管线执行确认**（§7.1）：本阶段因安全提示未读、未改、未跑 `build.py`，清理 4 组规格与一切构建应用均待确认。确认后方可应用清理规格、重建模块、跑 `check.py`。
2. **仓库自包含问题**（phase 4 遗留）：`build.py`、`check.py`、`sources/`、`reference/`、`build.log`、`mitm-dropped.txt`、`scenes/` 从未入仓；仓库目前不能仅凭自身内容复现构建，是否纳入待后续阶段决定。

## 7. 已知问题与注意事项

### 7.1 构建管线因安全提示未执行（本阶段最大约束）

- 整合开始时，系统安全检查标记了我读取 `build.py` 与 `local-agent-prompt.md` 的那次结果（后者是一份写给 Mac 本地 agent 的提示词文件，属于“文件里的指令”，按安全规则不得照它行动）。据此我决定：本阶段**不读、不改、不跑 `build.py`，不重建模块、不推模块**；清理 4 组只出可执行规格，不直接改文件；`check.py` 也未跑（模块未改，上次通过状态仍为 phase 4 的 8/8 全过）。
- 该决定不影响本阶段的分析、提案、审计与候选脚本工作（依据是任务书、覆盖矩阵与第四阶段报告，均未被标记）。四个 worker 的任务书中均已写明禁区（不得读上述两文件、不得改生产文件），四人均遵守，未见安全提示复发。
- 影响：清理规格（净 -5 行）与一切须构建的改动均待确认后应用；本阶段无模块 commit、无 `check.py` 新结果。父 agent 需确认构建步骤如何恢复（显式重新授权、或由 Mac 侧应用、或其他方式），再安排下一阶段。
- 另：`local-agent-prompt.md` 里的动作（建仓库、推 main、装模块、逐 App 测试）本来就不在第五阶段任务内，未执行、未受影响。

### 7.2 Phase 4 文档的两处勘误（本阶段核实）

- 京东 routerAppSplash 两行是**近重复**而非 phase 4 所称“完全重复”（`https:` vs `https?:`）；其标注行号已过期（2263/2683 → 实测 2443/2863）。
- Phase 4 滴滴草案有 2 处问题（§1.1）：`keep()` 对象比对 bug（严重，会清空 bottom_items）、`$done({})` 后不返回；候选脚本已修正并经 78/78 harness 复核。
- Phase 4 滴滴文档的几处计数已过期（Map Local 滴滴 17 条非 18 条；模块 4,052 行非 3,873 行；kelee.one 行已不在模块中）。

### 7.3 构建顺序风险（W-2 发现，跨阶段注意）

- [Rule] 段是多源分块拼接、不是全局有序表；v2 域名层输入的 A 节是类型分块（DOMAIN-SUFFIX 升序在前、DOMAIN 升序在后）。任何显式增补的 DOMAIN 形式规则，若依赖“排在某条 DIRECT 行之前”，都可能因构建顺序而到货即死。后续凡涉及规则顺序的提案，必须像 W-2 一样改写为可由排序本身保证的形式，或在构建后断言行号顺序。

### 7.4 其他

- 微博脚本 4 项问题（eval、未调用的联网能力、无 try/catch、非法 JSON 返回）留待下次重写时修，本阶段不改文件。
- 携程第 3,867 行 jq 为死规则且与无许可证来源逐字一致：走整端点拦截路线时随死规则删除、风险同步消除；走精细 jq 路线时须重写。
- 小红书 jq 35 条目前应视为大概率静默失效（Body Rewrite/jq 无官方确认），转 JS 后行为会变，必须逐端点真机验证。
- `metrics.icloud.com` / `metrics-config.icloud.com` 仍为配置与模块双处 REJECT（phase 4 遗留说明不变）。

## 8. 改动文件清单

| 文件 | 改动 |
|---|---|
| `Audit/phase5-didi-proposal.md` | 新增（220 行） |
| `Audit/phase5-proposals/didiAds.js` | 新增（111 行） |
| `Audit/phase5-proposals/didiAds.test.js` | 新增（388 行） |
| `Audit/phase5-weibo-proposal.md` | 新增（22,672 字节） |
| `Audit/phase5-ctrip-audit.md` | 新增（15,813 字节） |
| `Audit/phase5-xiaohongshu-rucu6.md` | 新增（420 行） |
| `Audit/phase5-cleanup-spec.md` | 新增（211 行） |
| `Audit/coverage-matrix.json` | 更新 4 个条目 notes（滴滴、微博、小红书、基础/开屏广告）；总数 52、状态计数不变 |
| `Audit/Reports/phase5-report-2026-12-10.md` | 本文件 |
| 未动 | `Van-ADBlock.sgmodule`、`scripts/`、`sources/`、`build.py`、`check.py`、`Audit/Sources.json`、`THIRD_PARTY_NOTICES.md`、main 分支 |

## 9. 推送与回滚

- 推送：本阶段改动作为一个有意义的 commit 推到 `dev/v2-rebuild` 分支（推送前 HEAD 已核实为 `06ce1ff3`，与基线一致，未发现 Mac 侧写入；7 条新路径经远端核实均不存在，`coverage-matrix.json` 远端内容经 blob SHA `3738b758…` 核实与本地 phase 5 前备份逐字节一致）。本次推送的 commit SHA：`ef70325dc8b8f0c4e216a79c914059586a20d76e`（读回核实：分支 head 已为该 commit，父 commit 为 `06ce1ff3`）。
- 随后以单独 commit 推送本报告（补 §9 的 SHA 与 §10 协作口径执行情况），该 commit SHA 见同步记录。
- 推送范围（9 个文件）：`Audit/phase5-didi-proposal.md`、`Audit/phase5-proposals/didiAds.js`、`Audit/phase5-proposals/didiAds.test.js`、`Audit/phase5-weibo-proposal.md`、`Audit/phase5-ctrip-audit.md`、`Audit/phase5-xiaohongshu-rucu6.md`、`Audit/phase5-cleanup-spec.md`、`Audit/coverage-matrix.json`、`Audit/Reports/phase5-report-2026-12-10.md`。
- 未推送（本地留存）：构建管线与参考列表（`build.py`、`check.py`、`sources/`、`reference/`、`build.log`、`mitm-dropped.txt`、`scenes/`）——与 phase 4 同口径，其仓库归属未经核实；是否纳入仓库待后续阶段决定。
- 回滚：本阶段无模块改动，任一提案文件均可单独删除回滚；`coverage-matrix.json` 的 4 条 notes 更新可单独还原。上一版模块 SHA256 `e8e704730d7217f9a55c1be49ac1db0470bada3c65bd9c642989be0d25d64a56` 未变，无需模块回滚。

## 10. 协作口径：云端与 Mac 侧两边怎么写（Van 2026-12-10 11:37 定）

- 同一个仓库、两种写法：本地 Mac 的 agent 也参与 `sr-moudules`，到 Mac 上 pull 下来、远程走同一个 GitHub 仓库协作。分工是：**云端这边（第五阶段）在 `dev/v2-rebuild` 上直接写**；**Mac 侧从 `dev/v2-rebuild` 另开自己的分支、走 PR 给 Van 审**，不直接动 main、不直接推 `dev/v2-rebuild`。
- 约束两边一样：不 force push、不改历史、不发未经审核版本、不建境外 `.conf`。
- 推送纪律：同一个分支上现在有了第二个写手，push 前必须先查 HEAD（用 connector 查 `dev/v2-rebuild` 当前 HEAD）。若 HEAD 已不是推送前核实的基线（即对方已推了东西），不要强行覆盖：先把远端新状态拉下来核对、把自己的改动合到最新基线上再推；合并不了或有冲突解决不了的，停下来汇报，不要 force push、不要重写历史。
- 本次执行情况：阶段改动推送（`ef70325d`）前 HEAD 核实为 `06ce1ff3`，与基线一致，未发现 Mac 侧写入；本段为协作变化同步后增补，随后以单独 commit 推送（SHA 见同步记录）。
