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

/*
 * 抖音去广告 — 信息流响应过滤 (Surge / Shadowrocket)
 *
 * 作用: 剔除推荐 / 关注 / 同城 / 搜索 / 热搜信息流 JSON 中的广告条目
 *       (依据 is_ads / raw_ad_data 字段判定)
 * 开屏广告由模块中的 URL-REGEX / 域名规则处理, 不在本脚本内
 *
 * Phase 11c 性能优化:
 * - JSON.parse 前先做字符串快速预检 (无 is_ads / raw_ad_data 直接透传)
 * - 未实际剔除条目时直接 $done({})，避免对大体积信息流做无意义 JSON.stringify
 *
 * 容错: 非 JSON 响应 (如 protobuf) 或解析失败时直接透传, 不影响正常使用
 */

const RULES = [
  { match: "/follow/feed/", list: "data", pick: "aweme" }, // 关注信息流
  { match: "/feed/", list: "aweme_list" },                 // 推荐信息流
  { match: "/aweme/post/", list: "aweme_list" },           // 作品列表
  { match: "/nearby/feed/", list: "aweme_list" },          // 同城
  { match: "/search/item/", list: "aweme_list" },          // 视频搜索
  { match: "/hot/search/video/", list: "aweme_list" },     // 热搜视频
  { match: "/general/search/", special: "general" },       // 综合搜索
];

function isAd(aweme) {
  if (!aweme || typeof aweme !== "object") return false;
  return aweme.is_ads === true || aweme.is_ads === 1 || !!aweme.raw_ad_data;
}

function filterList(list, pick) {
  if (!Array.isArray(list)) return { list: list, changed: false };
  const filtered = list.filter(function (entry) {
    return !isAd(pick ? (entry && entry[pick]) : entry);
  });
  return { list: filtered, changed: filtered.length !== list.length };
}

(function main() {
  try {
    if (Number($response.status ?? $response.statusCode) !== 200) return $done({});
    const url = typeof $request !== "undefined" ? $request.url : "";
    const raw = typeof $response !== "undefined" ? $response.body : null;
    if (typeof raw !== "string" || !raw || typeof url !== "string") return $done({});

    // 快速预检：响应体中完全不含广告标记时跳过 JSON.parse 与 JSON.stringify
    if (raw.indexOf('"is_ads"') === -1 && raw.indexOf('"raw_ad_data"') === -1) {
      return $done({});
    }

    let matchedRule = null;
    for (const r of RULES) {
      if (url.indexOf(r.match) !== -1) {
        matchedRule = r;
        break;
      }
    }
    if (!matchedRule) return $done({});

    const obj = lossless.parse(raw); // 非 JSON 直接抛到 catch 透传
    if (!obj || typeof obj !== "object") return $done({});

    let changed = false;
    if (matchedRule.special === "general") {
      // 综合搜索: data[].type===1 的条目内嵌 aweme_info
      if (Array.isArray(obj.data)) {
        const filtered = obj.data.filter(function (x) {
          return !(x && x.type === 1 && isAd(x.aweme_info));
        });
        if (filtered.length !== obj.data.length) {
          obj.data = filtered;
          changed = true;
        }
      }
    } else if (Array.isArray(obj[matchedRule.list])) {
      const res = filterList(obj[matchedRule.list], matchedRule.pick);
      if (res.changed) {
        obj[matchedRule.list] = res.list;
        changed = true;
      }
    }

    $done(changed ? { body: lossless.stringify(obj) } : {});
  } catch (e) {
    $done({}); // 解析失败一律透传
  }
})();
