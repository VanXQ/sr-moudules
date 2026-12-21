// Standalone Shadowrocket scripts cannot import a shared codec.
// Consume whole strings (including escapes) before considering numeric tokens.
// A reserved marker in decoded input, even via Unicode escapes, aborts the rewrite.
const lossless = (() => {
  const prefix = "__SR_INT__";
  const integers = [];
  let unsafe = false;
  function abort() {
    unsafe = true;
    throw new Error("unsafe JSON round trip");
  }
  function parse(raw) {
    const tokens = /"(?:[^"\\]|\\.)*"|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    const protectedText = raw.replace(tokens, token => {
      if (token[0] === '"') {
        if ((token.includes("\\") ? JSON.parse(token) : token).includes(prefix)) abort();
        return token;
      }
      if (!Number.isFinite(Number(token))) abort();
      if (/[.eE]/.test(token) || Number.isSafeInteger(Number(token))) return token;
      return '"' + prefix + (integers.push(token) - 1) + '"';
    });
    // In particular, a bare numeric object key must never become valid JSON.
    if (integers.length) JSON.parse(raw);
    return JSON.parse(protectedText);
  }
  function stringify(value) {
    if (unsafe) abort();
    const output = JSON.stringify(value).replace(/"__SR_INT__(\d+)"/g, (_, i) => integers[i] || abort());
    if (output.includes(prefix)) abort();
    return output;
  }
  return { parse, stringify };
})();

function readBoolArg(name, fallback = true) {
  const raw = typeof $argument === "string" ? $argument.trim() : "";
  if (!raw) return fallback;
  try {
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && Object.prototype.hasOwnProperty.call(parsed, name)) {
      const val = parsed[name];
      if (val === false || val === 0) return false;
      if (val === true || val === 1) return true;
      const s = String(val).trim().toLowerCase();
      if (s === "false" || s === "0" || s === "off") return false;
      if (s === "true" || s === "1" || s === "on") return true;
    }
  } catch (_) {}
  const m = new RegExp(`(?:^|[&,])${name}=([^&,]*)`, "i").exec(raw);
  if (!m) return fallback;
  const v = m[1].trim().toLowerCase();
  if (v === "false" || v === "0" || v === "off") return false;
  if (v === "true" || v === "1" || v === "on") return true;
  return fallback;
}

// Clean homepage bottom short-video tab ("多多视频") and pickup page promotions.
(() => {
  try {
    const url = $request.url || "", original = $response.body;
    if (Number($response.status || $response.statusCode) !== 200 || typeof original !== "string" || !original) {
      return $done({});
    }
    if (/^https:\/\/api\.pinduoduo\.com(?::443)?\/api\/alexa\/homepage\/hub\/?(?:\?|$)/i.test(url)) {
      if (!readBoolArg("blockVideo", true)) return $done({});
      if (original.indexOf("bottom_tabs") === -1
        && original.indexOf("pdd_live_tab_list") === -1
        && original.indexOf("多多视频") === -1) {
        return $done({});
      }
      const data = lossless.parse(original);
      if (!data || typeof data !== "object" || !data.result || typeof data.result !== "object") {
        return $done({});
      }
      const isVideoTab = item => {
        if (!item || typeof item !== "object") return false;
        const link = typeof item.link === "string" ? item.link : "";
        const title = typeof item.title === "string" ? item.title : "";
        return /pdd_live_tab_list/i.test(link) || title === "多多视频";
      };
      let changed = false;
      for (const key of ["bottom_tabs", "buffer_bottom_tabs"]) {
        const list = data.result[key];
        if (!Array.isArray(list)) continue;
        const kept = list.filter(item => !isVideoTab(item));
        if (kept.length !== list.length) {
          data.result[key] = kept;
          changed = true;
        }
      }
      return $done(changed ? { body: lossless.stringify(data) } : {});
    }
    if (!/^https:\/\/m\.pinduoduo\.net(?::443)?\/mdkd\/package\/?(?:\?|$)/i.test(url)
      || !/[?&]from_app_scan(?:=[^&#]*|)(?:&|#|$)/i.test(url)) return $done({});
    const promotionClass = /(?:^|\s)index_(?:gif-container|goods-list-big-container)(?:__[^\s]*)?(?=\s|$)/;
    let body = original, recognized = false;
    body = body.replace(/(<script\b(?=[^>]*\bid\s*=\s*["']__NEXT_DATA__["'])[^>]*>)([\s\S]*?)(<\/script\s*>)/i, (all, open, raw, close) => {
      const data = lossless.parse(raw), serverData = data?.props?.pageProps?.serverData;
      if (!Array.isArray(serverData)) return all;
      data.props.pageProps.serverData = serverData.filter(item => {
        if (typeof item?.key !== "string") return true;
        const parts = item.key.replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase().split(/[^a-z0-9]+/);
        return !parts.some(p => ["ad", "ads", "advert", "advertisement", "advertising", "promotion", "marketing", "splash"].includes(p))
          && !(parts.some(p => ["goods", "product"].includes(p)) && parts.some(p => ["recommend", "recommendation", "recommendations"].includes(p)));
      });
      if (data.props.pageProps.serverData.length === serverData.length) return all;
      recognized = true;
      return open + lossless.stringify(data).replace(/</g, "\\u003c") + close;
    });
    // Scripts and comments are opaque tokens, not real page elements.
    const tags = /<script\b[^>]*>[\s\S]*?<\/script\s*>|<!--[\s\S]*?-->|<\/?div\b[^>]*>/gi;
    const ranges = []; let start = -1, depth = 0, match;
    while ((match = tags.exec(body))) {
      const tag = match[0];
      if (!/^<\/?div\b/i.test(tag)) continue;
      const closing = /^<\/div\b/i.test(tag);
      if (start < 0 && !closing) {
        const classes = /\bclass\s*=\s*(["'])(.*?)\1/i.exec(tag)?.[2] || "";
        if (promotionClass.test(classes)) { recognized = true; start = match.index; depth = 1; }
      } else if (start >= 0) {
        depth += closing ? -1 : 1;
        if (!depth) { ranges.push([start, tags.lastIndex]); start = -1; }
      }
    }
    if (ranges.length) {
      const chunks = [];
      let cursor = 0;
      for (const [from, to] of ranges) {
        chunks.push(body.slice(cursor, from));
        cursor = to;
      }
      chunks.push(body.slice(cursor));
      body = chunks.join("");
    }
    // Prefix selectors survive CSS-module hash changes and cover hydration.
    // Reuse an existing nonce where available; keep the site's CSP unchanged.
    if (recognized && !/\bid=["']ukix-pickup-adblock["']/i.test(body)) {
      const nonce = /<style\b[^>]*\bnonce=["']([A-Za-z0-9+/_=-]{1,256})["']/i.exec(body)?.[1]
        || /<script\b[^>]*\bnonce=["']([A-Za-z0-9+/_=-]{1,256})["']/i.exec(body)?.[1];
      const selectors = ["index_gif-container", "index_goods-list-big-container"].flatMap(name => ['[class~="' + name + '"]', '[class^="' + name + '__"]', '[class*=" ' + name + '__"]']).join(",");
      const style = '<style id="ukix-pickup-adblock"' + (nonce ? ' nonce="' + nonce + '"' : "") + '>' + selectors + '{display:none!important}</style>';
      body = /<\/head\s*>/i.test(body) ? body.replace(/<\/head\s*>/i, style + "$&") : style + body;
    }
    $done(body === original ? {} : { body });
  } catch (_) { $done({}); }
})();
