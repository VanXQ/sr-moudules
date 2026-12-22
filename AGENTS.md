# AGENTS.md — `VanXQ/sr-moudules`

本仓库维护自用 Shadowrocket 模块化去广告体系与三档场景路由配置。所有改动必须遵循 **Shift Left** 原则：**优先结构与单一真源消除错误 → 其次自动化门禁与 CI 拦截 → 最后文档沉淀**。

## 一、硬红线（严禁违反）

1. **严禁直推 `main`**：所有改动须从目标主工作分支切特性分支提交 PR，经验证后合并。
2. **绝不触碰用户本地脏工作区**：严禁读取修改 `/Users/van_xq/Projects/sr-moudules`。
3. **私密内容绝不入仓**：本地解密 CA 证书、Mac 私有模块（`本地节点入口直连`）、机场订阅链接、节点密码/凭据、代理日志或原始抓包文件严禁进入 Git。
4. **安全与业务边界**：
   - 支付、银行、金融、认证、iCloud 与 Tailscale 域名严禁加入 `[MITM]`（`weixin110.qq.com` 仅限 `Van-Enhance.sgmodule`）。
   - 严禁重新拦截 Google / Apple / 腾讯安全浏览域名。
   - 生产模块（`.sgmodule`）严禁外链第三方动态脚本、严禁使用 `REJECT-DROP`、严禁在 `jq` 中使用递归 `walk()`、严禁在托管脚本中引入 `eval()` / `new Function()`。
   - 备用模块（`modules/*.srmodule`）若引用外部脚本，必须钉死发布版本（`/releases/download/v.../`），严禁指向浮动分支（`main`/`master`/`beta`）。

## 二、双分支真源边界

| 分支 | 权威职责 | 核心入口 |
|---|---|---|
| `dev/v2-rebuild` | 去广告/增强模块、备用流媒体模块、托管脚本、校验门禁与 CI | `Van-Base.sgmodule`、`modules/apps/Van-App-*.sgmodule`、`Van-YouTube.sgmodule`、`Van-Enhance.sgmodule`、`Van-WeatherKit.sgmodule`、`modules/*.srmodule`、`scripts/`、`tools/` |
| `codex/scene-configs` | 三档网络场景配置与场景校验 | `configs/在家.conf`、`configs/出门.conf`、`configs/出境.conf`、`Audit/verify-scene-*.py` |

- **已退役模块严禁回流**：`Van-ADBlock.sgmodule`、`Van-AppCleanup.sgmodule`、`Van-MapKit.sgmodule`、`modules/BiliBili-ADBlock.srmodule`、`modules/BiliBili-Enhanced.srmodule`。
- **B 站架构约定**：底座 `modules/apps/Van-App-Bilibili.sgmodule` 保持**零 MITM**（仅防 P2P/HTTPDNS，不含 B 站漫画规则）；重度净化统一使用备用合集 `modules/BiliBili-Purify.srmodule`，港澳台番剧使用独立的 `modules/BiliBili-Global.srmodule`。
- 公开模块清单或核心分流能力变更时，需保持双分支 `README.md` 同步。

## 三、改前必查与改后必跑

在 `dev/v2-rebuild` 及其特性分支上修改任何模块或脚本后，提交前必须运行一键全量门禁并全绿：

```sh
# 本地快速全量门禁（静态门禁 + BigInt + jq + iPhone 反馈 + 反馈模型）
python3 -B tools/check_all.py

# 跨分支三场景联合矩阵（可选，CI 会自动拉取 codex/scene-configs 执行）
python3 -B tools/check_all.py --scenes-dir <codex-scene-configs-dir>
```

在 `codex/scene-configs` 及其特性分支上修改场景配置后，提交前必须运行：

```sh
python3 -B Audit/verify-scene-configs.py
python3 -B Audit/verify-scene-mutations.py
```

## 四、上游同步规矩

- 合入任何上游规则或脚本更新前，必须先人工 diff、固定版本/Commit SHA、核验许可证（MIT/Apache-2.0 等兼容协议，**拒绝 GPL/AGPL 代码直接进入 MIT 生产模块**），通过完整回归后以候选 PR 审核合入，严禁自动覆盖。
- 7 个自管 JSON 脚本（`douyin-adblock` / `jd` / `pinduoduo` / `taobao` / `weibo_launch` / `weibo_main` / `xiaohongshu`）内联的 `lossless` 编解码块必须保持字节一致（由 `tools/verify_modules.py` 强制校验）。
