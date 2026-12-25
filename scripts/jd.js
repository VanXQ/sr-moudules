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
 * JD response cleanup for Surge / Shadowrocket.
 * Handles plaintext and base64 JSON without changing unrelated API responses.
 */
(function () {
  const request = $request;
  const response = $response;
  const base64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const b64Lut = new Int8Array(128).fill(-1);
  for (let i = 0; i < 64; i++) b64Lut[base64.charCodeAt(i)] = i;
  const hexLut = new Array(256);
  for (let i = 0; i < 256; i++) hexLut[i] = "%" + (i < 16 ? "0" : "") + i.toString(16);

  const floorAds = new Set([
    "banner", "jdDeliveryBanner", "bannerFloor", "bpDynamicFloor", "plusFloor",
    "bigSaleFloor", "buyOften", "newAttentionCard", "newBigSaleFloor",
    "newStyleAttentionCard", "newsFloor", "noticeFloor", "recommendfloor",
  ]);
  const homeAds = new Set([
    "bottomXview", "float", "photoCeiling", "ruleFloat", "searchIcon",
    "topRotate", "tabBarAtmosphere",
  ]);
  let functionId = "";
  try {
    const functionMatch = /[?&]functionId=([^&#]*)/i.exec(request.url);
    if (functionMatch) {
      try { functionId = decodeURIComponent(functionMatch[1]); }
      catch (_) { functionId = functionMatch[1]; }
    }
  } catch (_) { return $done({}); }
  let splashChanged = false;

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function decodeBase64(text) {
    text = text.replace(/\s+/g, "").replace(/-/g, "+").replace(/_/g, "/");
    let len = text.length;
    if (len % 4 === 1) throw new Error("unsupported base64");
    if (len >= 2 && text.charCodeAt(len - 1) === 61 && text.charCodeAt(len - 2) === 61) len -= 2;
    else if (len >= 1 && text.charCodeAt(len - 1) === 61) len -= 1;
    const chunks = [];
    let accumulator = 0;
    let bits = 0;
    let buf = "";
    for (let i = 0; i < len; i++) {
      const code = text.charCodeAt(i);
      const val = code < 128 ? b64Lut[code] : -1;
      if (val === -1) throw new Error("unsupported base64");
      accumulator = (accumulator << 6) | val;
      bits += 6;
      if (bits >= 8) {
        bits -= 8;
        const b = (accumulator >>> bits) & 255;
        buf += b >= 0x20 && b < 0x7f && b !== 37 ? String.fromCharCode(b) : hexLut[b];
        if (buf.length >= 4096) { chunks.push(buf); buf = ""; }
      }
    }
    if (buf) chunks.push(buf);
    return decodeURIComponent(chunks.join(""));
  }

  function encodeBase64(text) {
    const bytes = encodeURIComponent(text).replace(/%([0-9A-F]{2})/g,
      (_, hex) => String.fromCharCode(parseInt(hex, 16)));
    const chunks = [];
    let buf = "";
    for (let index = 0; index < bytes.length; index += 3) {
      const a = bytes.charCodeAt(index);
      const b = bytes.charCodeAt(index + 1);
      const c = bytes.charCodeAt(index + 2);
      buf += base64[a >>> 2]
        + base64[((a & 3) << 4) | (Number.isNaN(b) ? 0 : b >>> 4)]
        + (Number.isNaN(b) ? "=" : base64[((b & 15) << 2) | (Number.isNaN(c) ? 0 : c >>> 6)])
        + (Number.isNaN(c) ? "=" : base64[c & 63]);
      if (buf.length >= 4096) { chunks.push(buf); buf = ""; }
    }
    if (buf) chunks.push(buf);
    return chunks.join("");
  }

  function unpack(text) {
    // 每次解包使用独立 codec 实例，避免嵌套 JSON 失败污染外层 integers/unsafe 状态
    try {
      const codec = lossless.create();
      const value = codec.parse(text);
      if (isObject(value)) return { value, pack: codec.stringify };
      if (typeof value === "string") {
        const innerCodec = lossless.create();
        const inner = innerCodec.parse(decodeBase64(value));
        if (isObject(inner)) return {
          value: inner,
          pack: (object) => JSON.stringify(encodeBase64(innerCodec.stringify(object))),
        };
      }
    } catch (_) {
      const codec = lossless.create();
      const value = codec.parse(decodeBase64(text));
      if (isObject(value)) return {
        value,
        pack: (object) => encodeBase64(codec.stringify(object)),
      };
    }
    return null;
  }

  function clearList(object, key) {
    if (!Array.isArray(object[key]) || !object[key].length) return false;
    object[key] = [];
    return true;
  }

  function remove(object, key) {
    if (!Object.prototype.hasOwnProperty.call(object, key)) return false;
    delete object[key];
    return true;
  }

  function cleanPayload(payload) {
    let changed = false;
    const splash = Array.isArray(payload.images)
      && (Object.prototype.hasOwnProperty.call(payload, "showTimesDaily")
        || ["start", "startup", "getSplash"].includes(functionId));
    if (splash) {
      changed = clearList(payload, "images") || changed;
      if (Object.prototype.hasOwnProperty.call(payload, "showTimesDaily")
        && Number(payload.showTimesDaily) !== 0) {
        payload.showTimesDaily = typeof payload.showTimesDaily === "string" ? "0" : 0;
        changed = true;
      }
      splashChanged = changed || splashChanged;
    }
    if (Array.isArray(payload.floorList)) {
      const kept = payload.floorList.filter((floor) => !homeAds.has(floor?.type));
      if (kept.length !== payload.floorList.length) {
        payload.floorList = kept;
        changed = true;
      }
      changed = clearList(payload, "webViewFloorList") || changed;
    }
    if (Array.isArray(payload.floors)) {
      const kept = payload.floors.filter((floor) => !floorAds.has(floor?.mId));
      if (kept.length !== payload.floors.length) {
        payload.floors = kept;
        changed = true;
      }
      changed = remove(payload, "bannerInfo") || changed;
      for (const floor of payload.floors) {
        const data = floor?.data;
        if (!isObject(data)) continue;
        if (floor.mId === "basefloorinfo") {
          for (const key of ["commonPopup", "commonPopup_dynamic", "floatLayer"]) {
            changed = remove(data, key) || changed;
          }
          for (const key of ["commonTips", "commonWindows"]) {
            changed = clearList(data, key) || changed;
          }
        } else if (floor.mId === "userinfo") {
          changed = remove(data, "newPlusBlackCard") || changed;
        }
      }
    }
    if (functionId === "getTabHomeInfo" && isObject(payload.result)) {
      changed = remove(payload.result, "iconInfo") || changed;
      changed = remove(payload.result, "roofTop") || changed;
    }
    const monitors = [
      [payload.JDMessage?.socketmonitor, "isSocketEstablishedAhead"],
      [payload.JDMessage?.socketmonitor, "isSocketReport"],
      [payload.JDHttpToolKit?.httpdns, "httpdns"],
    ];
    for (const [object, key] of monitors) {
      if (isObject(object) && Object.prototype.hasOwnProperty.call(object, key)
        && Number(object[key]) !== 0) {
        object[key] = 0;
        changed = true;
      }
    }
    return changed;
  }

  function cleanContainer(object, depth = 0) {
    let changed = cleanPayload(object);
    if (depth >= 2) return changed;
    for (const key of ["data", "result"]) {
      if (isObject(object[key])) {
        changed = cleanContainer(object[key], depth + 1) || changed;
      } else if (typeof object[key] === "string" && object[key].length) {
        try {
          const nested = unpack(object[key]);
          if (nested && cleanContainer(nested.value, depth + 1)) {
            object[key] = nested.pack(nested.value);
            changed = true;
          }
        } catch (_) { /* Non-JSON data fields stay untouched. */ }
      }
    }
    return changed;
  }

  const quickFunctions = new Set(["start", "startup", "getSplash", "getTabHomeInfo"]);
  // 精准快检：仅在出现目标广告字段或嵌套 JSON/Base64 字符串前导（{ / eyJ / Ik / \u007b）时才进入解包
  const quickMarkers = /"(?:floorList|floors|showTimesDaily|JDMessage|JDHttpToolKit)"|"(?:data|result)"\s*:\s*"(?:[\s\\]*(?:\{|\\u007b)|eyJ|Ik)/i;

  try {
    if (!/^https?:\/\/api\.m\.jd\.com(?::443)?\/client\.action(?:\?|$)/i.test(request.url)
      || typeof response.body !== "string"
      || !response.body
      || Number(response.status ?? response.statusCode) !== 200) {
      return $done({});
    }
    const rawBody = response.body;
    const firstChar = rawBody.trimStart()[0];
    if (firstChar === "{" && !quickFunctions.has(functionId) && !quickMarkers.test(rawBody)) {
      return $done({});
    }
    const decoded = unpack(rawBody);
    if (!decoded || !cleanContainer(decoded.value)) return $done({});
    return $done({ body: decoded.pack(decoded.value) });
  } catch (_) {
    return $done({});
  }
})();
