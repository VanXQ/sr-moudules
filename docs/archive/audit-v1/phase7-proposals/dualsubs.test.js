// dualsubs.js 候选脚本测试 harness（Node，无依赖）
// 用法：node dualsubs.test.js
// 以 mock 的 $request / $response / $argument / $httpClient / $done 在 vm 沙箱中
// 执行 dualsubs.js，覆盖：正常合并、tlang 已存在透传、targetLang=off 透传、
// 无字幕、空响应、畸形 JSON、大响应、非 json3、翻译请求失败/529/超时、
// showOriginal=false、长度不一致时按 tStartMs 对齐；并校验每次运行 $done
// 恰好被调用一次（可靠结束），且透传时不带 body。
// 约定：
//   - 「透传」指脚本以 $done({}) 返回，即原始响应一字不改；
//   - 「合并」指 $done({ body }) 的解析结果符合原文+换行+译文的预期；
//   - 本 harness 只做静态/模拟验证，不代表真机验证（见 phase7-dualsubs.md）。
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SCRIPT_PATH = path.join(__dirname, 'dualsubs.js');
const src = fs.readFileSync(SCRIPT_PATH, 'utf8');

let passed = 0;
let failed = 0;
const failures = [];

function check(name, cond, extra) {
  if (cond) {
    passed++;
  } else {
    failed++;
    failures.push(`${name}${extra ? ` — ${extra}` : ''}`);
    console.log(`FAIL: ${name}${extra ? ` — ${extra}` : ''}`);
  }
}

function deepEqual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

// json3 样本：两条事件，原文英文；翻译轨：同样两条事件，中文译文。
const ORIG_BODY = JSON.stringify({
  events: [
    { tStartMs: 1000, dStartMs: 2000, segs: [{ utf8: 'Hello world' }] },
    { tStartMs: 3500, dStartMs: 1500, segs: [{ utf8: 'How are you?' }] },
    { tStartMs: 6000, dStartMs: 1000, wWinId: 1 },
  ],
});
const TRANS_BODY = JSON.stringify({
  events: [
    { tStartMs: 1000, dStartMs: 2000, segs: [{ utf8: '你好，世界' }] },
    { tStartMs: 3500, dStartMs: 1500, segs: [{ utf8: '你好吗？' }] },
  ],
});
// 长度不一致的翻译轨：第二条事件时间偏移 400ms（容差 1000ms 内应匹配），
// 并多一条原文没有的事件。
const TRANS_BODY_SHIFTED = JSON.stringify({
  events: [
    { tStartMs: 1000, dStartMs: 2000, segs: [{ utf8: '你好，世界' }] },
    { tStartMs: 3900, dStartMs: 1500, segs: [{ utf8: '你好吗？' }] },
    { tStartMs: 9000, dStartMs: 1000, segs: [{ utf8: '多余事件' }] },
  ],
});

const BASE_URL = 'https://www.youtube.com/api/timedtext?v=dQw4w9WgXcQ&lang=en&fmt=json3';

// 在沙箱中跑一次脚本。httpHandler(opts, cb) 由各用例注入，模拟 $httpClient.get。
// 返回 Promise<calls>：$done 被调用后 resolve；3 秒内无调用则按超时 resolve
//（用例可据此判定脚本是否可靠结束）。
function run(url, body, args, httpHandler) {
  const calls = [];
  const sandbox = {
    $request: { url },
    $response: { body },
    $argument: args,
    $httpClient: {
      get: (opts, cb) => {
        if (typeof httpHandler === 'function') httpHandler(opts, cb);
        // 未注入 handler 时：永不回调（配合超时用例测 setTimeout 兜底）。
      },
    },
    $done: arg => { calls.push(arg === undefined ? {} : arg); },
    setTimeout,
    clearTimeout,
    console,
  };
  vm.createContext(sandbox);
  vm.runInContext(src, sandbox, { filename: 'dualsubs.js' });
  return new Promise(resolve => {
    const start = Date.now();
    const tick = () => {
      if (calls.length > 0 || Date.now() - start > 3000) resolve(calls);
      else setTimeout(tick, 5);
    };
    tick();
  });
}

function okFetch(body, status) {
  return (_opts, cb) => cb(null, { status: status || 200 }, body);
}
function errFetch(_opts, cb) {
  cb(new Error('network down'), null, null);
}
function neverFetch() { /* 永不回调 */ }

async function expectPassthrough(name, url, body, args, httpHandler) {
  const calls = await run(url, body, args, httpHandler);
  check(`${name}：$done 恰一次`, calls.length === 1, `实际 ${calls.length} 次`);
  check(`${name}：透传（无 body）`, calls.length === 1 && !('body' in calls[0]), JSON.stringify(calls[0]).slice(0, 200));
}

async function expectMerged(name, url, body, args, httpHandler, assertFn) {
  const calls = await run(url, body, args, httpHandler);
  check(`${name}：$done 恰一次`, calls.length === 1, `实际 ${calls.length} 次`);
  check(`${name}：返回 body`, calls.length === 1 && typeof calls[0].body === 'string', JSON.stringify(calls[0]).slice(0, 200));
  if (calls.length === 1 && typeof calls[0].body === 'string') {
    let parsed = null;
    try { parsed = JSON.parse(calls[0].body); } catch (e) { /* 见下断言 */ }
    check(`${name}：body 为合法 JSON`, parsed !== null);
    if (parsed) assertFn(parsed);
  }
}

(async () => {
  const on = { targetLang: 'zh-Hans' };

  // 1. 正常合并：原文 + 换行 + 译文；无文本事件原样保留；其余字段保留。
  await expectMerged('正常合并', BASE_URL, ORIG_BODY, on, okFetch(TRANS_BODY), parsed => {
    const evs = parsed.events;
    check('正常合并：事件数不变', evs.length === 3, `实际 ${evs.length}`);
    check('正常合并：事件 1 双语', evs[0].segs[0].utf8 === 'Hello world\n你好，世界', JSON.stringify(evs[0].segs));
    check('正常合并：事件 2 双语', evs[1].segs[0].utf8 === 'How are you?\n你好吗？', JSON.stringify(evs[1].segs));
    check('正常合并：无文本事件原样保留', evs[2].tStartMs === 6000 && !evs[2].segs, JSON.stringify(evs[2]));
    check('正常合并：时间字段保留', evs[0].tStartMs === 1000 && evs[0].dStartMs === 2000);
  });

  // 2. showOriginal=false：只出译文。
  await expectMerged('仅译文', BASE_URL, ORIG_BODY, { targetLang: 'zh-Hans', showOriginal: 'false' }, okFetch(TRANS_BODY), parsed => {
    check('仅译文：事件 1 只有译文', parsed.events[0].segs[0].utf8 === '你好，世界', JSON.stringify(parsed.events[0].segs));
    check('仅译文：事件 2 只有译文', parsed.events[1].segs[0].utf8 === '你好吗？', JSON.stringify(parsed.events[1].segs));
  });

  // 3. 长度不一致：按 tStartMs 就近对齐（400ms 偏移在容差内），多余翻译事件不引入。
  await expectMerged('时间对齐', BASE_URL, ORIG_BODY, on, okFetch(TRANS_BODY_SHIFTED), parsed => {
    check('时间对齐：事件 2 仍合并', parsed.events[1].segs[0].utf8 === 'How are you?\n你好吗？', JSON.stringify(parsed.events[1].segs));
    check('时间对齐：不引入多余事件', parsed.events.length === 3, `实际 ${parsed.events.length}`);
  });

  // 4. tlang 已在 URL：透传（避免重复翻译与自触发循环）。
  await expectPassthrough('已有 tlang', BASE_URL + '&tlang=zh-Hans', ORIG_BODY, on, okFetch(TRANS_BODY));

  // 5. targetLang=off：透传，且不应发起任何 $httpClient 请求。
  let fetched = false;
  await expectPassthrough('targetLang=off', BASE_URL, ORIG_BODY, { targetLang: 'off' }, () => { fetched = true; });
  check('targetLang=off：未发起翻译请求', fetched === false);

  // 6. 无字幕：events 为空 → 透传。
  await expectPassthrough('无字幕', BASE_URL, JSON.stringify({ events: [] }), on, okFetch(TRANS_BODY));

  // 7. 空响应体 → 透传。
  await expectPassthrough('空响应', BASE_URL, '', on, okFetch(TRANS_BODY));

  // 8. 畸形 JSON → 透传。
  await expectPassthrough('畸形 JSON', BASE_URL, '{not json', on, okFetch(TRANS_BODY));

  // 9. 大响应（>1MiB）→ 透传，不解析。
  await expectPassthrough('大响应', BASE_URL, 'x'.repeat(1024 * 1024 + 1), on, okFetch(TRANS_BODY));

  // 10. 非 json3（fmt=srv3）→ 透传。
  await expectPassthrough('非 json3', BASE_URL.replace('fmt=json3', 'fmt=srv3'), ORIG_BODY, on, okFetch(TRANS_BODY));

  // 11. 源语言与目标语言同语种 → 透传。
  await expectPassthrough('同语种', BASE_URL.replace('lang=en', 'lang=zh-Hans'), ORIG_BODY, on, okFetch(TRANS_BODY));

  // 12. 翻译请求失败 → 透传。
  await expectPassthrough('翻译请求失败', BASE_URL, ORIG_BODY, on, errFetch);

  // 13. 翻译请求 529（YouTube tlang 限流）→ 透传。
  await expectPassthrough('翻译请求 529', BASE_URL, ORIG_BODY, on, okFetch('{}', 529));

  // 14. 翻译请求畸形 JSON → 透传。
  await expectPassthrough('翻译轨畸形', BASE_URL, ORIG_BODY, on, okFetch('{bad'));

  // 15. 翻译请求永不返回：setTimeout 兜底应在 ~50ms 后透传，且 $done 恰一次。
  const t0 = Date.now();
  const calls15 = await run(BASE_URL, ORIG_BODY, { targetLang: 'zh-Hans', timeoutMs: '50' }, neverFetch);
  const dt = Date.now() - t0;
  check('超时兜底：$done 恰一次', calls15.length === 1, `实际 ${calls15.length} 次`);
  check('超时兜底：透传（无 body）', calls15.length === 1 && !('body' in calls15[0]));
  check('超时兜底：约 50ms 内返回（非等满 3s）', dt < 2000, `实际 ${dt}ms`);

  // 16. $httpClient 请求检查：应带 tlang 与 timeout，且不带任何鉴权头。
  let seenOpts = null;
  await run(BASE_URL, ORIG_BODY, on, (opts, cb) => { seenOpts = opts; cb(null, { status: 200 }, TRANS_BODY); });
  check('翻译请求：URL 含 tlang=zh-Hans', seenOpts && /tlang=zh-Hans/.test(seenOpts.url), JSON.stringify(seenOpts));
  check('翻译请求：URL 同源 youtube.com', seenOpts && /^https:\/\/(www|m)\.youtube\.com\/api\/timedtext/.test(seenOpts.url), JSON.stringify(seenOpts));
  check('翻译请求：带 timeout 选项', seenOpts && typeof seenOpts.timeout === 'number', JSON.stringify(seenOpts));
  check('翻译请求：不带 headers（无 Cookie/Token）', seenOpts && !seenOpts.headers, JSON.stringify(seenOpts));

  // 17. 静态安全检查：去掉注释后扫描源码，无 eval / new Function /
  // $persistentStore / $notification / Cookie / Authorization。
  const codeOnly = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|\s)\/\/.*$/gm, '$1');
  const forbidden = ['eval(', 'new Function', '$persistentStore', '$notification', 'Cookie', 'Authorization'];
  for (const token of forbidden) {
    check(`静态检查：无 ${token}`, !codeOnly.includes(token), `代码含 ${token}`);
  }
  check('静态检查：IIFE 包裹', /^\s*;\(function \(\) \{/.test(src) || src.includes('(function () {'));

  console.log(`\ndualsubs.test.js：通过 ${passed}，失败 ${failed}`);
  if (failed > 0) {
    console.log('失败项：');
    for (const f of failures) console.log(`  - ${f}`);
    process.exit(1);
  }
})();
