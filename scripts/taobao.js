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

(() => {
  try {
    if (Number($response.status || $response.statusCode) !== 200 || typeof $response.body !== "string" || !$response.body) return $done({});
    const route = /^https:\/\/(guide-acs\.m\.taobao\.com|poplayer\.template\.alibaba\.com)(?::443)?(\/[^?#]*)(?:[?#]|$)/i.exec($request.url || "");
    if (!route) return $done({});
    const path = route[2].toLowerCase();
    const video = route[1].toLowerCase() === "guide-acs.m.taobao.com" && /^\/gw\/mtop\.taobao\.cloudvideo\.video\.query(?:\/|$)/.test(path);
    const splash = route[1].toLowerCase() === "guide-acs.m.taobao.com" && /^\/gw\/mtop\.taobao\.wireless\.home\.splash\.awesome\.get(?:\/|$)/.test(path);
    const activity = route[1].toLowerCase() === "poplayer.template.alibaba.com" && /^\/[\w-]+\.json$/.test(path);
    if (!video && !splash && !activity) return $done({});
    const obj = lossless.parse($response.body);
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) return $done({});
    let changed = false;
    function set(object, name, value, create = false) {
      if (!object || typeof object !== "object" || Array.isArray(object)) return;
      if (!Object.prototype.hasOwnProperty.call(object, name) || object[name] === null) {
        if (create) {
          object[name] = String(value);
          changed = true;
        }
        return;
      }
      const type = typeof object[name];
      let next = object[name];
      if (type === "string") next = String(value);
      else if (type === "number") next = Number(value);
      else if (type === "boolean") next = Boolean(value);
      if (next !== object[name]) {
        object[name] = next;
        changed = true;
      }
    }
    function clear(object, name) {
      if (Array.isArray(object?.[name]) && object[name].length) {
        object[name] = [];
        changed = true;
      }
    }
    if (video) {
      set(obj.data, "duration", 0); clear(obj.data, "resources"); clear(obj.data, "caches");
      set(obj.data, "respTimeInMs", 3818332800000);
    } else if (splash) {
      const sections = obj.data?.containers?.splash_home_base?.base?.sections;
      if (Array.isArray(sections)) for (const section of sections) {
        const ads = section?.bizData?.["taobao-splash"]?.data;
        if (!Array.isArray(ads)) continue;
        for (const ad of ads) {
          if (!ad || typeof ad !== "object" || Array.isArray(ad)) continue;
          for (const name of ["waitTime", "times"]) set(ad, name, 0, true);
          for (const name of ["hotStart", "haveVoice", "hideTBLogo", "enable4G", "coldStart"]) set(ad, name, false, true);
          for (const name of ["imgUrl", "videoUrl"]) set(ad, name, "");
          for (const name of ["startTime", "gmtStartMs"]) set(ad, name, 3818332800000, true);
          for (const name of ["endTime", "gmtEndMs"]) set(ad, name, 3818419199000, true);
          set(ad, "gmtStart", "2090-12-31 00:00:00", true); set(ad, "gmtEnd", "2090-12-31 23:59:59", true);
        }
      }
    } else {
      clear(obj.res, "images"); clear(obj.res, "videos"); clear(obj.mainRes, "images"); set(obj, "enable", false);
    }
    $done(changed ? { body: lossless.stringify(obj) } : {});
  } catch (_) { $done({}); }
})();
