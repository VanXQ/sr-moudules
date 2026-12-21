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
    if (!/\d{16}|[eE][+-]?\d{3}/.test(raw) && !raw.includes(prefix) && !/\\u00/i.test(raw)) {
      return JSON.parse(raw);
    }
    const tokens = /"(?:[^"\\]|\\.)*"|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    const protectedText = raw.replace(tokens, (token, offset) => {
      if (token[0] === '"') {
        if (token.includes(prefix) || (/\\u00/i.test(token) && JSON.parse(token).includes(prefix))) abort();
        return token;
      }
      if (!Number.isFinite(Number(token))) abort();
      if (/[.eE]/.test(token) || Number.isSafeInteger(Number(token))) return token;
      // A bare numeric object key must never become valid JSON after quoting.
      let next = offset + token.length;
      while (next < raw.length && (raw[next] === " " || raw[next] === "\t" || raw[next] === "\n" || raw[next] === "\r")) next++;
      if (raw[next] === ":") abort();
      return '"' + prefix + (integers.push(token) - 1) + '"';
    });
    return JSON.parse(protectedText);
  }
  function stringify(value) {
    if (unsafe) abort();
    const json = JSON.stringify(value);
    if (!integers.length) return json;
    const output = json.replace(/"__SR_INT__(\d+)"/g, (_, i) => integers[i] || abort());
    if (output.includes(prefix)) abort();
    return output;
  }
  return { parse, stringify };
})();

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
