'use strict';
/**
 * fail-open mock harness — CI gatekeeper entrypoint
 *
 *   node tests/failopen_harness/run.js [--only <id-prefix>] [--write-report <path>] [--quiet]
 *
 * Runs all fail-open & regression cases against scripts/*.js with zero disk mutation by default.
 * Exits 0 only when 100% of selected cases pass; exits 1 on any failure.
 */
const fs = require('fs');
const { runCase, verdict, loadScript } = require('./runner');
const { cases } = require('./cases');

const args = process.argv.slice(2);
const onlyPrefix = args.includes('--only') ? args[args.indexOf('--only') + 1] : null;
const reportPath = args.includes('--write-report') ? args[args.indexOf('--write-report') + 1] : null;
const quiet = args.includes('--quiet');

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
    if (!v.pass || !quiet) {
      const mark = v.pass ? 'PASS' : 'FAIL';
      const extra = [
        v.doneSummary,
        r.uncaught ? `uncaught: ${r.uncaught.message}` : '',
        r.notifications.length ? `notifications: ${r.notifications.length}` : '',
        r.httpCalls.length ? `httpCalls: ${r.httpCalls.length}` : '',
        r.storeWrites.length ? `storeWrites: ${r.storeWrites.length}` : '',
        `${r.elapsedMs}ms`,
      ].filter(Boolean).join(' | ');
      if (!v.pass) {
        console.error(`[${mark}] ${c.id} ${c.title} :: ${extra}`);
        for (const f of v.fails) console.error(`      !! ${f}`);
      } else if (!quiet) {
        console.log(`[${mark}] ${c.id} ${c.title} | ${extra}`);
      }
    }
  }

  const byScript = {};
  for (const r of results) {
    byScript[r.script] ||= { total: 0, pass: 0, fail: 0, fails: [] };
    byScript[r.script].total++;
    if (r.pass) byScript[r.script].pass++;
    else { byScript[r.script].fail++; byScript[r.script].fails.push(r.id); }
  }
  const totalPass = results.filter((r) => r.pass).length;
  const totalFail = results.length - totalPass;
  const totalMs = results.reduce((a, r) => a + r.elapsedMs, 0);

  if (reportPath) {
    fs.writeFileSync(reportPath, JSON.stringify({
      generatedAt: new Date().toISOString(), total: results.length, pass: totalPass,
      fail: totalFail, byScript, results,
    }, null, 2));
  }

  console.log(`FAILOPEN HARNESS: ${totalPass}/${results.length} PASS (${totalFail} FAIL) in ${totalMs} ms`);
  if (totalFail > 0) {
    for (const [s, b] of Object.entries(byScript)) {
      if (b.fail) console.error(`  ${s}: ${b.pass}/${b.total} FAIL: ${b.fails.join(', ')}`);
    }
    process.exit(1);
  }
}

main().catch((e) => { console.error('harness crashed:', e); process.exit(2); });
