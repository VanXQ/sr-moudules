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
    const before = lossless.stringify(obj);
    function set(object, name, value, create = false) {
      if (!object || typeof object !== "object" || Array.isArray(object)) return;
      if (!Object.prototype.hasOwnProperty.call(object, name) || object[name] === null) {
        if (create) object[name] = String(value);
        return;
      }
      const type = typeof object[name];
      if (type === "string") object[name] = String(value);
      else if (type === "number") object[name] = Number(value);
      else if (type === "boolean") object[name] = Boolean(value);
    }
    function clear(object, name) { if (Array.isArray(object?.[name])) object[name] = []; }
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
    const body = lossless.stringify(obj);
    $done(body === before ? {} : { body });
  } catch (_) { $done({}); }
})();
