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

// 微博开屏去广告脚本（独立 MIT 实现，完整覆盖 4 个开屏接口 + 2090/2040 时间窗失效 + fail-open）
//
// 覆盖接口：
//   1. sdkapp.uve.weibo.com/interface/sdk/sdkad.php
//   2. bootpreload.uve.weibo.com/v1|v2|v3/ad/preload
//   3. wbapp.uve.weibo.com/wbapplua/wbpullad.lua
//   4. wbapp.uve.weibo.com/preload/get_ad

const FUTURE_TS_START = 3818332800; // 2090-12-31 00:00:00 UTC
const FUTURE_TS_END = 3818419199;   // 2090-12-31 23:59:59 UTC
const ONE_YEAR_SEC = 31536000;

function isPlainObject(v) {
	return !!v && typeof v === 'object' && !Array.isArray(v);
}

function expireSdkAdItem(item) {
	if (!isPlainObject(item)) return false;
	item.displaytime = 0;
	item.displayintervel = ONE_YEAR_SEC;
	item.allowdaydisplaynum = 0;
	item.begintime = '2040-01-01 00:00:00';
	item.endtime = '2040-01-01 23:59:59';
	return true;
}

function expirePreloadItem(item) {
	if (!isPlainObject(item)) return false;
	item.start_time = FUTURE_TS_START;
	item.end_time = FUTURE_TS_END;
	item.daily_display_cnt = 50;
	item.display_duration = 0;
	if (Array.isArray(item.creatives)) {
		for (const c of item.creatives) expirePreloadItem(c);
	}
	return true;
}

function expireCachedAdItem(item) {
	if (!isPlainObject(item)) return false;
	item.show_count = 50;
	item.duration = 0;
	item.start_date = FUTURE_TS_START;
	item.end_date = FUTURE_TS_END;
	return true;
}

function handleSdkAd(raw) {
	const first = raw.indexOf('{');
	const last = raw.lastIndexOf('}');
	if (first === -1 || last <= first) return null;
	const data = lossless.parse(raw.slice(first, last + 1));
	if (!isPlainObject(data)) return null;

	let changed = false;
	if ('needlocation' in data) { data.needlocation = false; changed = true; }
	if ('show_push_splash_ad' in data || Array.isArray(data.ads)) { data.show_push_splash_ad = false; changed = true; }
	if ('background_delay_display_time' in data) { data.background_delay_display_time = ONE_YEAR_SEC; changed = true; }
	if ('lastAdShow_delay_display_time' in data) { data.lastAdShow_delay_display_time = ONE_YEAR_SEC; changed = true; }
	if ('realtime_ad_video_stall_time' in data) { data.realtime_ad_video_stall_time = 0; changed = true; }
	if ('realtime_ad_timeout_duration' in data) { data.realtime_ad_timeout_duration = 0; changed = true; }
	if (Array.isArray(data.ads)) {
		for (const item of data.ads) {
			if (expireSdkAdItem(item)) changed = true;
		}
	}
	return changed ? lossless.stringify(data) + 'OK' : null;
}

function handleBootPreload(raw) {
	const data = lossless.parse(raw);
	if (!isPlainObject(data)) return null;

	let changed = false;
	if (Array.isArray(data.ads)) {
		for (const item of data.ads) {
			if (expirePreloadItem(item)) changed = true;
		}
	} else if (isPlainObject(data.ads) && Array.isArray(data.ads.creatives)) {
		for (const c of data.ads.creatives) {
			if (expirePreloadItem(c)) changed = true;
		}
	}
	if (isPlainObject(data.data) && Array.isArray(data.data.ads)) {
		for (const item of data.data.ads) {
			if (expirePreloadItem(item)) changed = true;
		}
	}
	if ('background_delay_display_time' in data) {
		data.background_delay_display_time = ONE_YEAR_SEC;
		changed = true;
	}
	return changed ? lossless.stringify(data) : null;
}

function handleWbPullAd(raw) {
	const data = lossless.parse(raw);
	if (!isPlainObject(data)) return null;

	let changed = false;
	if (isPlainObject(data.cached_ad) && Array.isArray(data.cached_ad.ads)) {
		for (const item of data.cached_ad.ads) {
			if (expireCachedAdItem(item)) changed = true;
		}
	}
	if (Array.isArray(data.ads)) {
		for (const item of data.ads) {
			if (expirePreloadItem(item)) changed = true;
			expireCachedAdItem(item);
		}
	}
	if (isPlainObject(data.data) && Array.isArray(data.data.ads)) {
		for (const item of data.data.ads) {
			if (expirePreloadItem(item)) changed = true;
			expireCachedAdItem(item);
		}
	}
	if ('show_push_splash_ad' in data) { data.show_push_splash_ad = false; changed = true; }
	if ('background_delay_display_time' in data) { data.background_delay_display_time = ONE_YEAR_SEC; changed = true; }
	return changed ? lossless.stringify(data) : null;
}

function modifyMain(url, raw) {
	if (typeof raw !== 'string' || !raw || typeof url !== 'string') return null;
	if (url.indexOf('/interface/sdk/sdkad.php') > -1) return handleSdkAd(raw);
	if (/\/v[1-3]\/ad\/preload(?:\?|$)/.test(url)) return handleBootPreload(raw);
	if (url.indexOf('/wbapplua/wbpullad.lua') > -1 || url.indexOf('/preload/get_ad') > -1) return handleWbPullAd(raw);
	return null;
}

(() => {
	try {
		if (Number($response.status ?? $response.statusCode) !== 200) return $done({});
		const raw = typeof $response !== 'undefined' ? $response.body : null;
		const url = typeof $request !== 'undefined' ? $request.url : '';
		const modified = modifyMain(url, raw);
		$done(modified !== null ? { body: modified } : {});
	} catch (_) {
		$done({});
	}
})();
