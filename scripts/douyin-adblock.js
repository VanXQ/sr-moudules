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

/*
 * 抖音去广告 — 信息流响应过滤 (Surge / Shadowrocket)
 *
 * 作用: 剔除推荐 / 关注 / 同城 / 搜索 / 热搜信息流 JSON 中的广告条目
 *       (依据 is_ads / raw_ad_data 字段判定)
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

const AD_TRUE_RE = /"is_ads"\s*:\s*(?:true|1)\b/;
const RAW_AD_RE = /"raw_ad_data"\s*:\s*(?!null\b|""|false\b|0\b)/;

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

    let matchedRule = null;
    for (const r of RULES) {
      if (url.indexOf(r.match) !== -1) {
        matchedRule = r;
        break;
      }
    }
    if (!matchedRule) return $done({});

    // 精准预检：正常条目常带 "is_ads":false 或不含 "raw_ad_data"，避免无信号时的整包二次扫描与 JSON 解析
    const hasAdTrue = raw.indexOf('"is_ads"') !== -1 && AD_TRUE_RE.test(raw);
    const hasRawAd = !hasAdTrue && raw.indexOf('"raw_ad_data"') !== -1 && RAW_AD_RE.test(raw);
    if (!hasAdTrue && !hasRawAd) {
      return $done({});
    }

    const obj = lossless.parse(raw);
    if (!obj || typeof obj !== "object") return $done({});

    let changed = false;
    if (matchedRule.special === "general") {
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
    $done({});
  }
})();
