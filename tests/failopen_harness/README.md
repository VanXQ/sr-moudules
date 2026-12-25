# fail-open mock harness（第九阶段 · 容错审计）

对 `../../scripts/` 下 9 个生产脚本做 mock 测试：用 Node `vm` 桩出 Shadowrocket
全局量，跑任务书 §15.2 覆盖维度的用例，验证每条路径上 `$done` 是否恰好调用
一次、出错时是否原样放行、有无意外出站调用。

## 运行

```sh
node run.js              # 全部 95 个用例，退出码恒为 0
node run.js --only wbm-  # 只跑某一脚本/某一用例前缀
```

汇总打印到 stdout，明细写入 `results.json`。
**退出码恒为 0**：FAIL 行是审计发现（脚本未满足 fail-open 要求），不是 harness
故障；harness 自身崩溃时才退出 2。

## 文件

- `runner.js` — vm 沙箱 + `$done`/出站调用/异常/耗时的记录与判定。
- `cases.js` — 95 个用例（9 脚本 × 正常/含广告/空体/畸形 JSON/缺字段/
  类型错误/超大体/未知 URL/损坏的持久化存储/损坏的 `$argument` 等）。
- `run.js` — 入口：逐用例执行、打印逐项结果与汇总、写 `results.json`。
- `results.json` — 最近一次运行的机器可读明细（由 `run.js` 生成）。

## mock 保真度（与真实 Shadowrocket 的差异，如实记录）

- 沙箱**不定义** `$task` / `$loon` / `$prefs` / `$notify` / `module` /
  `require`，与 Shadowrocket 一致；这决定了两支 Maasea 脚本走 Surge 分支。
  （曾误把 `$task` 定义进沙箱，导致 YouTube 脚本全走 QuanX 分支而误报
  `$prefs is not defined`；已修正，见 `runner.js` 注释。）
- `$httpClient` 提供桩实现：记录调用并立即回调错误，不产生真实网络。
  `$task.fetch` 未定义——脚本若引用它会抛 `ReferenceError`，被记录为未捕获异常。
- `$response.body` / `$request.body` 按 Surge 适配器语义承载二进制
  （YouTube 两脚本的 `bodyBytes` 经适配器映射到 `body`）。
- `$persistentStore` 为内存 Map，可按用例预置（含损坏值）。
- `vm` 超时 5000 ms：与模块行 `timeout=5` 的语义对齐；超时即判该用例 FAIL。
- 每个用例跑后等待 30 ms，捕获迟到的 `$done`（9 个脚本热路径均为同步，
  实际未观察到迟到调用）。
- **未覆盖**：真实 protobuf 响应体（无合法 player/browse 样本，只用空体、
  未知字段体、随机损坏体 exercised 解析与路由层）；真机行为（JSC 与 V8
  的异常文案、耗时存在差异，结论以“是否调用 `$done` / 是否放行”为准，
  不以毫秒数断言真机表现）；`$done` 之后 Shadowrocket 的真实放行语义。

## 本次运行结果（2026-12-10，node v24.22.1）

76/95 PASS，19 FAIL。FAIL 明细见 `../phase9-failopen.md`。
