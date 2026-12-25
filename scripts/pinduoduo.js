// @lossless:start
// Standalone Shadowrocket scripts cannot import a shared codec.
// Generated from src/lib/lossless.js by tools/build_repo.py — do not hand-edit.
const lossless = (() => {
  const prefix = "__SR_INT__";
  const maybeUnsafeNum = /(?:^|[{:,[\s])-?(?:\d{16}|(?:0|[1-9]\d*)(?:\.\d+)?[eE][+-]?\d{3})/;
  const escCheck = /\\u00(?:5f|53|52|49|4e|54)/i;
  function create() {
    const integers = [];
    let unsafe = false;
    function abort() {
      unsafe = true;
      throw new Error("unsafe JSON round trip");
    }
    function parse(raw) {
      if (!maybeUnsafeNum.test(raw)) {
        return JSON.parse(raw);
      }
      const len = raw.length;
      const parts = [];
      let last = 0;
      let i = 0;
      const hasEsc = raw.indexOf("\\u00") !== -1;
      const hasPrefix = raw.indexOf(prefix) !== -1;
      while (i < len) {
        const ch = raw.charCodeAt(i);
        if (ch === 34) {
          const start = i++;
          let esc = false;
          while (i < len) {
            const c = raw.charCodeAt(i++);
            if (c === 92) { esc = true; i++; }
            else if (c === 34) break;
          }
          if (hasPrefix) {
            const p = raw.indexOf(prefix, start);
            if (p !== -1 && p < i) abort();
          }
          if (esc && hasEsc) {
            const tok = raw.slice(start, i);
            if (escCheck.test(tok) && JSON.parse(tok).includes(prefix)) abort();
          }
        } else if (ch === 45 || (ch >= 48 && ch <= 57)) {
          const start = i++;
          let hasDotOrExp = false;
          while (i < len) {
            const c = raw.charCodeAt(i);
            if (c >= 48 && c <= 57) i++;
            else if (c === 46 || c === 101 || c === 69 || c === 43 || c === 45) { hasDotOrExp = true; i++; }
            else break;
          }
          if (i - start >= 16 || hasDotOrExp) {
            const token = raw.slice(start, i);
            const num = Number(token);
            if (!Number.isFinite(num)) abort();
            if (!hasDotOrExp && !Number.isSafeInteger(num)) {
              let next = i;
              while (next < len) {
                const w = raw.charCodeAt(next);
                if (w === 32 || w === 9 || w === 10 || w === 13) next++;
                else break;
              }
              if (next < len && raw.charCodeAt(next) === 58) abort();
              parts.push(raw.slice(last, start), '"' + prefix + (integers.push(token) - 1) + '"');
              last = i;
            }
          }
        } else {
          i++;
        }
      }
      if (last === 0) return JSON.parse(raw);
      parts.push(raw.slice(last));
      return JSON.parse(parts.join(""));
    }
    function stringify(value) {
      if (unsafe) abort();
      const json = JSON.stringify(value);
      if (!integers.length) return json;
      const output = json.replace(/"__SR_INT__(\d+)"/g, (_, idx) => integers[idx] || abort());
      if (output.includes(prefix)) abort();
      return output;
    }
    return { parse, stringify };
  }
  const def = create();
  return { parse: def.parse, stringify: def.stringify, create };
})();
// @lossless:end

// Clean the pickup page without replacing its versioned application bundles.
(() => {
  try {
    const url = $request.url || "", original = $response.body;
    if (Number($response.status || $response.statusCode) !== 200 || typeof original !== "string"
      || !/^https:\/\/m\.pinduoduo\.net(?::443)?\/mdkd\/package\/?(?:\?|$)/i.test(url)
      || !/[?&]from_app_scan(?:=[^&#]*|)(?:&|#|$)/i.test(url)) return $done({});
    const promotionClass = /(?:^|\s)index_(?:gif-container|goods-list-big-container)(?:__[^\s]*)?(?=\s|$)/;
    let body = original, recognized = false;
    body = body.replace(/(<script\b(?=[^>]*\bid\s*=\s*["']__NEXT_DATA__["'])[^>]*>)([\s\S]*?)(<\/script\s*>)/i, (all, open, raw, close) => {
      try {
        const codec = lossless.create();
        const data = codec.parse(raw), serverData = data?.props?.pageProps?.serverData;
        if (!Array.isArray(serverData)) return all;
        data.props.pageProps.serverData = serverData.filter(item => {
          if (typeof item?.key !== "string") return true;
          const parts = item.key.replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase().split(/[^a-z0-9]+/);
          return !parts.some(p => ["ad", "ads", "advert", "advertisement", "advertising", "promotion", "marketing", "splash"].includes(p))
            && !(parts.some(p => ["goods", "product"].includes(p)) && parts.some(p => ["recommend", "recommendation", "recommendations"].includes(p)));
        });
        if (data.props.pageProps.serverData.length === serverData.length) return all;
        recognized = true;
        return open + codec.stringify(data).replace(/</g, "\\u003c") + close;
      } catch (_) {
        // Malformed or unsafe __NEXT_DATA__ stays untouched (fail-open).
        return all;
      }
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
