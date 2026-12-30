# AGENTS.md — `VanXQ/sr-moudules`

本仓库维护自用 Shadowrocket 模块化去广告体系与三档场景路由配置。所有改动必须遵循 **Shift Left** 原则：**优先单一真源与编译生成消除错误 → 其次自动化门禁与 CI 拦截 → 最后文档沉淀**。

## 一、硬红线（严禁违反）

1. **严禁直推 `main`**：所有改动须从目标主工作分支切特性分支提交 PR，经验证后合并。
2. **绝不触碰未授权的本地脏工作区**：改动前须确认处于干净的特性分支或隔离 worktree，严禁直接覆盖未提交的本地修改。
3. **私密内容绝不入仓**：本地解密 CA 证书、Mac 私有模块（`本地节点入口直连`）、机场订阅链接、节点密码/凭据、本机绝对路径、真实内网/NAS/Tailscale 拓扑地址、代理日志或原始抓包文件严禁进入 Git。
4. **安全与业务边界**：
   - 支付、银行、金融、认证、iCloud、Tailscale 与广域云存储（`s3.amazonaws.com`）域名严禁加入 `[MITM]`（`weixin110.qq.com` 仅限 `Van-Enhance.sgmodule`）。
   - 严禁重新拦截 Google / Apple / 腾讯安全浏览域名与 PKI 证书吊销端点（如 `crl.microsoft.com`）。
   - 生产模块（`.sgmodule`）严禁外链第三方动态脚本、严禁使用 `REJECT-DROP`、严禁在 `jq` 中使用递归 `walk()`、所有 `jq` 必须包裹 `try (...) catch $original`、严禁死 MITM 与无 MITM 覆盖的死 HTTPS 规则、严禁在托管脚本中引入 `eval()` / `new Function()`。
   - 备用模块（`modules/*.srmodule`）必须钉死发布版本（`/releases/download/v.../`）或使用本仓自托管镜像、补齐 `timeout` 与 `max-size`、禁止 Surge 专有指令（`engine=webview`、`ability=http-client-policy`、`force-http-engine-hosts`）与重名脚本。

## 二、双分支单一真源边界

| 分支 | 权威职责 | 人类编辑真源 | 自动生成/验收产物 |
|---|---|---|---|
| `dev/v2-rebuild` | 去广告/增强模块、备用流媒体模块、托管脚本、校验门禁与原生基准 | `src/lib/lossless.js`、`src/modules/apps/Van-App-*.sgmodule`、`Van-{Base,YouTube,Enhance,Enhance-AntiFake,Enhance-UrlClean,WeatherKit}.sgmodule`、`scripts/` | `python3 -B tools/build_repo.py --build` 生成 `modules/apps/Van-App-*.sgmodule` 并同步 7 脚本 `lossless` 块 |
| `codex/scene-configs` | 三档网络场景配置与场景校验 | `src/scenes/base.tmpl` + `src/scenes/{home,away,abroad}.overlay` | `python3 -B tools/build_scenes.py --build` 生成 `configs/{在家,出门,出境}.conf` |

- **严禁手改生成物**：修改按应用规则请编辑 `src/modules/apps/Van-App-*.sgmodule`，修改无损编解码请编辑 `src/lib/lossless.js`，然后运行 `python3 -B tools/build_repo.py --build`（CI 强制 `--check` 零漂移）。
- **已退役模块严禁回流**：`Van-ADBlock.sgmodule`、`Van-AppCleanup.sgmodule`、`Van-MapKit.sgmodule`、`modules/BiliBili-ADBlock.srmodule`、`modules/BiliBili-Enhanced.srmodule`。
- **B 站架构约定**：底座 `modules/apps/Van-App-Bilibili.sgmodule` 保持**零 MITM**（仅防 P2P/HTTPDNS，不含 B 站漫画规则）；重度净化统一使用备用合集 `modules/BiliBili-Purify.srmodule`（含本仓镜像的 PreferencePanes 静态资产），港澳台番剧使用独立的 `modules/BiliBili-Global.srmodule`。
- 公开模块清单或核心分流能力变更时，需保持双分支 `README.md` 同步。

## 三、改前必查与改后必跑

在 `dev/v2-rebuild` 及其特性分支上修改任何模块或脚本后，提交前必须运行一键全量门禁并全绿：

```sh
# 1. 从 src/ 重新编译模块并同步 lossless 编解码块
python3 -B tools/build_repo.py --build

# 2. 公开内容防个人路径/内网信息回流静态门禁（不回显敏感片段）
python3 -B tools/verify_public_content.py

# 3. 本地全量 11 阶门禁（编译零漂移 + 静态门禁 + 第三方完整性锁与防篡改自测 + 正则等价 + BigInt + Enhance 单测 + jq 模糊测试 + Fail-open + iPhone 反馈 + 反馈模型）
python3 -B tools/check_all.py

# 4. 跨分支三场景联合矩阵（CI 会自动拉取 codex/scene-configs 执行）
python3 -B tools/check_all.py --scenes-dir <codex-scene-configs-dir>

# 5. macOS 原生引擎性能回归基准（Apple JSC + Apple NSRegularExpression/ICU）
python3 -B tools/bench_native.py

# 6. 上游依赖版本/Commit 漂移只读巡检（绝不自动改代码）
python3 -B tools/check_upstream.py --self-test
python3 -B tools/check_upstream.py
```

在 `codex/scene-configs` 及其特性分支上修改场景配置后，提交前必须运行：

```sh
python3 -B tools/build_scenes.py --build
python3 -B tools/build_scenes.py --check
python3 -B Audit/verify-scene-configs.py
python3 -B Audit/verify-scene-mutations.py
python3 -B tools/verify_public_content.py
```

## 四、上游同步规矩

- 合入任何上游规则或脚本更新前，必须先人工 diff、固定版本/Commit SHA、核验许可证（MIT/Apache-2.0 等兼容协议，**拒绝 GPL/AGPL 代码直接进入自有生产模块**），通过完整回归后以候选 PR 审核合入，严禁自动覆盖。
- 7 个自管 JSON 脚本（`douyin-adblock` / `jd` / `pinduoduo` / `taobao` / `weibo_launch` / `weibo_main` / `xiaohongshu`）的 `lossless` 块由 `src/lib/lossless.js` 单一真源生成，严禁手工分叉。
