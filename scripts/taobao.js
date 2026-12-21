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
