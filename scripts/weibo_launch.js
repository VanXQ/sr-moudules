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

// 微博开屏去广告脚本（Phase 11c: 独立 MIT 实现，完整覆盖 4 个开屏接口 + 2090/2040 时间窗失效 + fail-open）
//
// 覆盖接口：
//   1. sdkapp.uve.weibo.com/interface/sdk/sdkad.php
//   2. bootpreload.uve.weibo.com/v1|v2|v3/ad/preload
//   3. wbapp.uve.weibo.com/wbapplua/wbpullad.lua
//   4. wbapp.uve.weibo.com/preload/get_ad
//
// 策略说明：现代微博 iOS 客户端会本地缓存开屏素材；若服务端返回空 {} 或空数组 ads=[]，
// 客户端会判定拉取失败并继续播放本地旧缓存。将广告条目的展示时间窗推迟至 2040/2090 年
// 并将时长清零、日展示次数拉满，可让客户端用“永不到期且 0 秒”的记录覆盖本地缓存。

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
	// 多行安全匹配（旧版 /\{.*\}/ 遇到换行会匹配失败导致静默漏放）
	const m = raw.match(/\{[\s\S]*\}/);
	if (!m) return null;
	const data = lossless.parse(m[0]);
	if (!isPlainObject(data)) return null;

	let changed = false;
	if ('needlocation' in data) {
		data.needlocation = false;
		changed = true;
	}
	if ('show_push_splash_ad' in data || Array.isArray(data.ads)) {
		data.show_push_splash_ad = false;
		changed = true;
	}
	if ('background_delay_display_time' in data) {
		data.background_delay_display_time = ONE_YEAR_SEC;
		changed = true;
	}
	if ('lastAdShow_delay_display_time' in data) {
		data.lastAdShow_delay_display_time = ONE_YEAR_SEC;
		changed = true;
	}
	if ('realtime_ad_video_stall_time' in data) {
		data.realtime_ad_video_stall_time = 0;
		changed = true;
	}
	if ('realtime_ad_timeout_duration' in data) {
		data.realtime_ad_timeout_duration = 0;
		changed = true;
	}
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
		if (Array.isArray(data.ads.creatives)) {
			for (const c of data.ads.creatives) {
				if (expirePreloadItem(c)) changed = true;
			}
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
	if ('show_push_splash_ad' in data) {
		data.show_push_splash_ad = false;
		changed = true;
	}
	if ('background_delay_display_time' in data) {
		data.background_delay_display_time = ONE_YEAR_SEC;
		changed = true;
	}
	return changed ? lossless.stringify(data) : null;
}

function modifyMain(url, raw) {
	if (typeof raw !== 'string' || !raw || typeof url !== 'string') return null;
	if (url.indexOf('/interface/sdk/sdkad.php') > -1) {
		return handleSdkAd(raw);
	}
	if (/\/v[1-3]\/ad\/preload(?:\?|$)/.test(url)) {
		return handleBootPreload(raw);
	}
	if (url.indexOf('/wbapplua/wbpullad.lua') > -1 || url.indexOf('/preload/get_ad') > -1) {
		return handleWbPullAd(raw);
	}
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
