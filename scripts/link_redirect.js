/*
 * 外链拦截页直跳 & 分享链接追踪参数清洗 (Shadowrocket / Surge http-request)
 *
 * 功能:
 * 1. 自动解包知乎/简书/掘金/CSDN/少数派/微博外链中转页，正确 decodeURIComponent 并 302 直达目标页
 * 2. 严格校验目标协议仅为 http:// 或 https://，拒绝 javascript:/data: 等非法跳转
 * 3. 对直达目标 URL 及 B 站视频分享页剥离安全追踪参数 (utm_*, fbclid, gclid, vd_source, spm_id_from, share_*)，保留 p/t 等功能参数
 * 4. 任何异常或无需改动一律 fail-open 放行 $done({})
 */

const TRACKING_PARAMS = new Set([
  'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id',
  'fbclid', 'gclid', 'dclid', 'msclkid', 'mc_cid', 'mc_eid',
  'spm_id_from', 'vd_source', 'share_source', 'share_medium', 'share_plat',
  'share_session_id', 'share_tag', 'share_times', 'bbid', 'buvid', 'from_spmid',
  'is_story_h5', 'mid', 'plat_id', 'share_from', 'unique_k',
]);

function safeDecode(s) {
  let out = s;
  for (let i = 0; i < 2; i++) {
    try {
      const dec = decodeURIComponent(out);
      if (dec === out) break;
      out = dec;
    } catch (_) {
      break;
    }
  }
  return out;
}

function getQueryParam(url, keys) {
  const qIdx = url.indexOf('?');
  if (qIdx === -1) return null;
  const hashIdx = url.indexOf('#', qIdx);
  const query = hashIdx === -1 ? url.slice(qIdx + 1) : url.slice(qIdx + 1, hashIdx);
  for (const pair of query.split('&')) {
    if (!pair) continue;
    const eq = pair.indexOf('=');
    const k = eq === -1 ? pair : pair.slice(0, eq);
    const v = eq === -1 ? '' : pair.slice(eq + 1);
    if (keys.includes(k) && v) return safeDecode(v);
  }
  return null;
}

function stripTrackingParams(url) {
  const qIdx = url.indexOf('?');
  if (qIdx === -1) return { url, changed: false };
  const hashIdx = url.indexOf('#', qIdx);
  const base = url.slice(0, qIdx);
  const query = hashIdx === -1 ? url.slice(qIdx + 1) : url.slice(qIdx + 1, hashIdx);
  const hash = hashIdx === -1 ? '' : url.slice(hashIdx);

  const kept = [];
  let changed = false;
  for (const pair of query.split('&')) {
    if (!pair) continue;
    const eq = pair.indexOf('=');
    const rawKey = eq === -1 ? pair : pair.slice(0, eq);
    const key = rawKey.toLowerCase();
    if (TRACKING_PARAMS.has(key)) {
      changed = true;
    } else {
      kept.push(pair);
    }
  }
  if (!changed) return { url, changed: false };
  const clean = kept.length > 0 ? `${base}?${kept.join('&')}${hash}` : `${base}${hash}`;
  return { url: clean, changed: clean !== url };
}

function isSafeHttpUrl(u) {
  return typeof u === 'string' && /^https?:\/\/[^\s<>"'`]+$/i.test(u);
}

function redirect302(location) {
  return {
    response: {
      status: 302,
      headers: {
        Location: location,
        'Cache-Control': 'no-store',
      },
    },
  };
}

const INTERSTITIAL_RULES = [
  { re: /^https?:\/\/link\.zhihu\.com\/\?/i, params: ['target'] },
  { re: /^https?:\/\/links\.jianshu\.com\/go\?/i, params: ['to'] },
  { re: /^https?:\/\/www\.jianshu\.com\/go-wild\?/i, params: ['url'] },
  { re: /^https?:\/\/link\.juejin\.cn\/\?/i, params: ['target'] },
  { re: /^https?:\/\/link\.csdn\.net\/\?/i, params: ['target'] },
  { re: /^https?:\/\/sspai\.com\/link\?/i, params: ['target'] },
  { re: /^https?:\/\/weibo\.cn\/sinaurl\?/i, params: ['u', 'toasturl'] },
];

(() => {
  try {
    const url = typeof $request !== 'undefined' ? $request.url : '';
    if (typeof url !== 'string' || !url) return $done({});

    // 1. 外链中转页直跳
    for (const rule of INTERSTITIAL_RULES) {
      if (!rule.re.test(url)) continue;
      let target = getQueryParam(url, rule.params);
      if (!target) return $done({});
      if (!/^https?:\/\//i.test(target) && /^[a-z0-9.-]+\.[a-z]{2,}(\/|$)/i.test(target)) {
        target = 'https://' + target;
      }
      if (!isSafeHttpUrl(target)) return $done({});
      // 防止自跳或嵌套回同一中转页造成循环
      if (target === url || rule.re.test(target)) return $done({});
      const cleaned = stripTrackingParams(target).url;
      return $done(redirect302(cleaned));
    }

    // 2. B 站视频分享链接清洗追踪参数（仅当存在追踪参数时 302 一次，无循环风险）
    if (/^https?:\/\/(www|m)\.bilibili\.com\/video\/(BV|av)[0-9A-Za-z]+/i.test(url)) {
      const res = stripTrackingParams(url);
      if (res.changed && isSafeHttpUrl(res.url)) {
        return $done(redirect302(res.url));
      }
    }

    $done({});
  } catch (_) {
    $done({});
  }
})();
