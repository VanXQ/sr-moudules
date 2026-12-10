'use strict';
/**
 * fail-open mock harness — 入口
 *
 *   node run.js [--json] [--only <id-prefix>]
 *
 * 对 ../../scripts/ 下 9 个生产脚本跑 cases.js 中的全部用例。
 * 退出码恒为 0（FAIL 行是审计发现，不是 harness 故障）；
 * 汇总打印到 stdout，明细写入同目录 results.json。
 */
const fs = require('fs');
const path = require('path');
const { runCase, verdict, loadScript } = require('./runner');
const { cases } = require('./cases');

const args = process.argv.slice(2);
const onlyPrefix = args.includes('--only') ? args[args.indexOf('--only') + 1] : null;

async function main() {
  const codeCache = {};
  const getCode = (name) => (codeCache[name] ||= loadScript(name));

  const selected = onlyPrefix ? cases.filter((c) => c.id.startsWith(onlyPrefix)) : cases;
  const results = [];
  for (const c of selected) {
    const r = await runCase(c.script, getCode(c.script), c);
    const v = verdict(c, r);
    results.push({
      id: c.id, script: c.script, title: c.title,
      pass: v.pass, fails: v.fails, notes: v.notes,
      doneCalls: r.doneCalls.length, doneSummary: v.doneSummary,
      elapsedMs: r.elapsedMs,
      uncaught: r.uncaught ? r.uncaught.message : null,
      storeWrites: r.storeWrites.length,
      notifications: r.notifications.length,
      httpCalls: r.httpCalls.length,
      consoleLines: r.consoleLines.length,
    });
    const mark = v.pass ? 'PASS' : 'FAIL';
    const extra = [
      v.doneSummary,
      r.uncaught ? `uncaught: ${r.uncaught.message}` : '',
      r.notifications.length ? `notifications: ${r.notifications.length}` : '',
      r.httpCalls.length ? `httpCalls: ${r.httpCalls.length}` : '',
      r.storeWrites.length ? `storeWrites: ${r.storeWrites.length}` : '',
      `${r.elapsedMs}ms`,
    ].filter(Boolean).join(' | ');
    console.log(`[${mark}] ${c.id} ${c.title}\n      ${extra}`);
    for (const f of v.fails) console.log(`      !! ${f}`);
    for (const n of v.notes) console.log(`      ~~ ${n}`);
  }

  const byScript = {};
  for (const r of results) {
    byScript[r.script] ||= { total: 0, pass: 0, fail: 0, fails: [] };
    byScript[r.script].total++;
    if (r.pass) byScript[r.script].pass++;
    else { byScript[r.script].fail++; byScript[r.script].fails.push(r.id); }
  }
  const totalPass = results.filter((r) => r.pass).length;
  console.log('\n===== 汇总 =====');
  for (const [s, b] of Object.entries(byScript)) {
    console.log(`${s}: ${b.pass}/${b.total} PASS${b.fail ? `  FAIL: ${b.fails.join(', ')}` : ''}`);
  }
  console.log(`总计: ${totalPass}/${results.length} PASS, ${results.length - totalPass} FAIL`);
  console.log('说明: FAIL 行 = 脚本未满足 fail-open 要求（$done 未恰好调用一次、或抛未捕获异常、或未原样放行），是审计发现；harness 本身退出 0。');
  const totalMs = results.reduce((a, r) => a + r.elapsedMs, 0);
  console.log(`总耗时: ${totalMs} ms（单个用例 vm 超时上限 5000 ms）`);

  fs.writeFileSync(path.join(__dirname, 'results.json'), JSON.stringify({
    generatedAt: new Date().toISOString(), total: results.length, pass: totalPass,
    fail: results.length - totalPass, byScript, results,
  }, null, 2));
  console.log('明细已写入 results.json');
}

main().catch((e) => { console.error('harness crashed:', e); process.exit(2); });
