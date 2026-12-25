'use strict';
/**
 * Unit & DOM-safety regression suite for Van-Enhance scripts:
 *   - scripts/link_redirect.js
 *   - scripts/wechat_unblock.js
 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.resolve(__dirname, '..');
const linkScript = new vm.Script(fs.readFileSync(path.join(root, 'scripts/link_redirect.js'), 'utf8'));
const wechatScript = new vm.Script(fs.readFileSync(path.join(root, 'scripts/wechat_unblock.js'), 'utf8'));

let total = 0;
let failed = 0;

function run(script, ctx) {
  const calls = [];
  const notifications = [];
  script.runInNewContext({
    ...ctx,
    $notification: { post: (...a) => notifications.push(a) },
    $done: (r) => calls.push(r),
  }, { timeout: 1000 });
  if (calls.length !== 1) throw new Error(`expected 1 $done call, got ${calls.length}`);
  return { res: calls[0], notifications };
}

function check(label, fn) {
  total++;
  try {
    fn();
  } catch (e) {
    failed++;
    console.error('FAIL', label, '->', e.message);
  }
}

function assert(cond, msg) {
  if (!cond) throw new Error(msg || 'assertion failed');
}

// ---- link_redirect.js ----
const redirects = [
  ['zhihu', 'https://link.zhihu.com/?target=https%3A%2F%2Fexample.com%2Fp%3Fa%3D1%26utm_source%3Dzhihu', 'https://example.com/p?a=1'],
  ['jianshu-go', 'https://links.jianshu.com/go?to=https%3A%2F%2Fdocs.rs%2Fcrate%3Ffbclid%3D123', 'https://docs.rs/crate'],
  ['jianshu-wild', 'https://www.jianshu.com/go-wild?ac=2&url=https%3A%2F%2Fgithub.com%2FVanXQ', 'https://github.com/VanXQ'],
  ['juejin', 'https://link.juejin.cn/?target=https%3A%2F%2Fexample.org%2F%3Fgclid%3D9%26keep%3D2', 'https://example.org/?keep=2'],
  ['csdn', 'https://link.csdn.net/?target=https%3A%2F%2Fexample.net%2Fdocs%23sec', 'https://example.net/docs#sec'],
  ['sspai', 'https://sspai.com/link?target=example.com%2Fabc', 'https://example.com/abc'],
  ['weibo-u', 'https://weibo.cn/sinaurl?u=https%3A%2F%2Fexample.com%2Fx%3Fvd_source%3Dabc', 'https://example.com/x'],
  ['weibo-toast', 'https://weibo.cn/sinaurl?toasturl=https%3A%2F%2Fexample.com%2Fy', 'https://example.com/y'],
  ['bili-strip', 'https://www.bilibili.com/video/BV1xx411c7mD?p=2&t=45&vd_source=deadbeef&spm_id_from=333.999', 'https://www.bilibili.com/video/BV1xx411c7mD?p=2&t=45'],
  ['bili-mobile-strip', 'https://m.bilibili.com/video/BV1xx411c7mD?share_source=copy_web&bbid=1', 'https://m.bilibili.com/video/BV1xx411c7mD'],
];

for (const [name, url, expectedLoc] of redirects) {
  check(`link_redirect:${name}`, () => {
    const { res } = run(linkScript, { $request: { url } });
    assert(res.response && res.response.status === 302, 'expected 302');
    assert(res.response.headers.Location === expectedLoc, `got ${res.response.headers.Location}`);
  });
}

for (const [name, url] of [
  ['reject-javascript', 'https://link.zhihu.com/?target=javascript%3Aalert(1)'],
  ['reject-data', 'https://link.zhihu.com/?target=data%3Atext%2Fhtml%2C%3Cscript%3E'],
  ['reject-self-loop', 'https://link.zhihu.com/?target=https%3A%2F%2Flink.zhihu.com%2F%3Ftarget%3Dfoo'],
  ['bili-clean-passthrough', 'https://www.bilibili.com/video/BV1xx411c7mD?p=2&t=45'],
  ['missing-param', 'https://link.zhihu.com/?other=1'],
  ['unrelated-url', 'https://example.com/hello'],
]) {
  check(`link_redirect:${name}`, () => {
    const { res } = run(linkScript, { $request: { url } });
    assert(Object.keys(res).length === 0, `expected passthrough {}, got ${JSON.stringify(res)}`);
  });
}

// ---- wechat_unblock.js ----
check('wechat_unblock:extract-notify-valid-dom', () => {
  const html = '<html><body><script>var cgiData = {"url":"https://example.com/a?k=1&amp;utm_source=wx&amp;fbclid=9"};</script></body></html>';
  const { res, notifications } = run(wechatScript, {
    $request: { url: 'https://weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi?x=1' },
    $response: { status: 200, body: html },
  });
  assert(typeof res.body === 'string', 'expected modified HTML body');
  assert(notifications.length === 1, 'expected 1 notification');
  assert(notifications[0][2] === 'https://example.com/a?k=1', `unexpected notified url: ${notifications[0][2]}`);
  // Verify button attributes are strictly balanced (catches old onclick="...var u="https://..."" truncation bug!)
  const btn = res.body.match(/<button\b[^>]*>/);
  assert(btn, 'missing injected copy button');
  const tag = btn[0];
  assert(tag.includes('data-url="https://example.com/a?k=1"'), 'missing escaped data-url attribute');
  // Parse all double-quoted attributes on <button ...> and verify zero stray quotes or malformed tokens
  const attrs = tag.slice('<button'.length, -1).trim();
  const stripped = attrs.replace(/[a-z-]+="[^"]*"/gi, '').trim();
  assert(stripped === '', `malformed button HTML attributes (unbalanced quotes?): leftover=${stripped} | tag=${tag}`);
  assert(tag.includes("btn.getAttribute('data-url')"), 'onclick must read data-url');
});

check('wechat_unblock:desc-fallback-and-entity-decode', () => {
  const html = '<html><body><script>var cgiData = {"desc":"访问 https://example.org/p&#63;a=1&amp;utm_medium=chat"};</script></body></html>';
  const { res } = run(wechatScript, {
    $request: { url: 'https://weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi' },
    $response: { status: 200, body: html },
  });
  assert(res.body && res.body.includes('https://example.org/p?a=1'), 'failed to extract/decode desc URL');
});

for (const [name, resp] of [
  ['reject-javascript-url', { status: 200, body: '<body><script>var cgiData = {"url":"javascript:alert(1)"};</script></body>' }],
  ['non-200', { status: 502, body: '<body><script>var cgiData = {"url":"https://example.com"};</script></body>' }],
  ['no-cgiData', { status: 200, body: '<html><body>normal page</body></html>' }],
  ['broken-json', { status: 200, body: '<body><script>var cgiData = {broken;</script></body>' }],
]) {
  check(`wechat_unblock:${name}`, () => {
    const { res } = run(wechatScript, {
      $request: { url: 'https://weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi' },
      $response: resp,
    });
    assert(Object.keys(res).length === 0, `expected passthrough {}, got ${JSON.stringify(res)}`);
  });
}

console.log(`${total - failed}/${total} enhance script cases passed`);
process.exitCode = failed ? 1 : 0;
