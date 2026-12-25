/*
 * 微信内被拦截外链直开 (Shadowrocket / Surge http-response)
 *
 * 作用:
 * - 仅精准作用于 https://weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi
 * - 从页面 var cgiData JSON 提取原始目标链接，安全解码 HTML 实体并剥离追踪参数
 * - 发出可点击的本地通知（点击直接跳 Safari 打开）并在原拦截页顶部注入「直接打开 / 复制链接」卡片
 * - 不强制 302 以防微信 WKWebView 二次拦截陷入死循环；任何异常一律 fail-open 原样放行
 */

const TRACKING_PARAMS = new Set([
  'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id',
  'fbclid', 'gclid', 'dclid', 'msclkid', 'spm_id_from', 'vd_source',
]);

function decodeHtmlEntities(str) {
  if (typeof str !== 'string') return '';
  return str
    .replace(/&#x([0-9a-fA-F]+);/g, (_, hex) => {
      const cp = parseInt(hex, 16);
      return Number.isFinite(cp) && cp >= 0 && cp <= 0x10ffff ? String.fromCodePoint(cp) : _;
    })
    .replace(/&#(\d+);/g, (_, dec) => {
      const cp = parseInt(dec, 10);
      return Number.isFinite(cp) && cp >= 0 && cp <= 0x10ffff ? String.fromCodePoint(cp) : _;
    })
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;/g, "'");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function stripTrackingParams(url) {
  const qIdx = url.indexOf('?');
  if (qIdx === -1) return url;
  const hashIdx = url.indexOf('#', qIdx);
  const base = url.slice(0, qIdx);
  const query = hashIdx === -1 ? url.slice(qIdx + 1) : url.slice(qIdx + 1, hashIdx);
  const hash = hashIdx === -1 ? '' : url.slice(hashIdx);
  const kept = query.split('&').filter((pair) => {
    if (!pair) return false;
    const eq = pair.indexOf('=');
    const key = (eq === -1 ? pair : pair.slice(0, eq)).toLowerCase();
    return !TRACKING_PARAMS.has(key);
  });
  return kept.length ? `${base}?${kept.join('&')}${hash}` : `${base}${hash}`;
}

function extractTargetUrl(html) {
  const m = html.match(/var\s+cgiData\s*=\s*(\{[\s\S]*?\});\s*<\/script>/);
  if (!m) return null;
  let data;
  try {
    data = JSON.parse(m[1]);
  } catch (_) {
    try {
      data = JSON.parse(m[1].replace(/\\(?!["\\/bfnrtu])/g, ''));
    } catch (__) {
      return null;
    }
  }
  if (!data || typeof data !== 'object') return null;

  let candidate = '';
  if (typeof data.url === 'string' && data.url.trim()) {
    candidate = data.url.trim();
  } else if (typeof data.desc === 'string') {
    const hm = data.desc.match(/https?:\/\/[^\s<>"']+/i);
    if (hm) candidate = hm[0];
  }
  if (!candidate) return null;

  candidate = decodeHtmlEntities(candidate).trim();
  if (!/^https?:\/\//i.test(candidate)) {
    if (/^[a-z0-9.-]+\.[a-z]{2,}(\/|$)/i.test(candidate)) {
      candidate = 'https://' + candidate;
    } else {
      return null;
    }
  }
  if (!/^https?:\/\/[^\s<>"'`]+$/i.test(candidate)) return null;
  return stripTrackingParams(candidate);
}

function notifyOpenUrl(targetUrl) {
  try {
    if (typeof $notification !== 'undefined' && typeof $notification.post === 'function') {
      $notification.post('微信拦截外链直开', '点此直接用浏览器打开', targetUrl, { url: targetUrl });
    }
  } catch (_) {
    // 通知失败不影响页面注入
  }
}

function injectCard(html, targetUrl) {
  const safeHref = escapeHtml(targetUrl);
  // 通过 data-url 传递目标链接，杜绝 JSON.stringify 双引号截断 onclick 属性导致按钮失效
  const copyJs = "(function(btn){var u=btn.getAttribute('data-url');if(navigator.clipboard){navigator.clipboard.writeText(u).then(function(){alert('已复制原链接');}).catch(function(){prompt('请长按复制：',u);});}else{prompt('请长按复制：',u);}})(this)";
  const card = `<div id="van-wechat-unblock" style="position:relative;z-index:99999;margin:16px;padding:16px;border-radius:12px;background:#111827;color:#f9fafb;font-family:-apple-system,BlinkMacSystemFont,sans-serif;box-shadow:0 6px 20px rgba(0,0,0,.18);">`
    + `<div style="font-size:15px;font-weight:600;margin-bottom:8px;">已提取被微信拦截的原链接</div>`
    + `<div style="font-size:12px;line-height:1.45;word-break:break-all;color:#d1d5db;margin-bottom:14px;">${safeHref}</div>`
    + `<div style="display:flex;gap:10px;">`
    + `<a href="${safeHref}" rel="noopener noreferrer" style="flex:1;text-align:center;padding:10px 12px;border-radius:8px;background:#22c55e;color:#fff;font-size:14px;font-weight:600;text-decoration:none;">直接访问原链接</a>`
    + `<button type="button" data-url="${safeHref}" onclick="${copyJs}" style="padding:10px 14px;border-radius:8px;border:1px solid #374151;background:#1f2937;color:#f9fafb;font-size:14px;">复制</button>`
    + `</div></div>`;

  if (/<body[^>]*>/i.test(html)) {
    return html.replace(/<body[^>]*>/i, (tag) => `${tag}${card}`);
  }
  return card + html;
}

(() => {
  try {
    if (typeof $response === 'undefined' || !$response) return $done({});
    const status = $response.status ?? $response.statusCode;
    if (status !== undefined && Number(status) !== 200) return $done({});
    const raw = $response.body;
    if (typeof raw !== 'string' || !raw || raw.indexOf('cgiData') === -1) {
      return $done({});
    }
    const targetUrl = extractTargetUrl(raw);
    if (!targetUrl) return $done({});
    notifyOpenUrl(targetUrl);
    return $done({ body: injectCard(raw, targetUrl) });
  } catch (_) {
    $done({});
  }
})();
