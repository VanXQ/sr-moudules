//参考@yichahucha 的脚本（Phase 11 fail-open 加固 + preload/get_ad 补全）

const launchAdUrl1 = '/interface/sdk/sdkad.php';
const launchAdUrl2 = '/wbapplua/wbpullad.lua';
const launchAdUrl3 = '/preload/get_ad';

function stripSplashFields(data) {
	if (!data || typeof data !== 'object') return;
	if (Array.isArray(data.ads)) data.ads = [];
	if (data.background_delay_display_time) data.background_delay_display_time = 60 * 60 * 24 * 1000;
	if (Object.prototype.hasOwnProperty.call(data, 'show_push_splash_ad')) data.show_push_splash_ad = false;
	if (data.cached_ad && Array.isArray(data.cached_ad.ads)) {
		data.cached_ad.ads = [];
	}
	if (data.data && typeof data.data === 'object') {
		if (Array.isArray(data.data.ads)) data.data.ads = [];
		if (data.data.background_delay_display_time) data.data.background_delay_display_time = 60 * 60 * 24 * 1000;
	}
}

function modifyMain(url, raw) {
	if (typeof raw !== 'string' || !raw || typeof url !== 'string') return null;
	if (url.indexOf(launchAdUrl1) > -1) {
		const temp = raw.match(/\{.*\}/);
		if (!temp) return null;
		const data = JSON.parse(temp[0]);
		if (!data || typeof data !== 'object') return null;
		stripSplashFields(data);
		return JSON.stringify(data) + 'OK';
	}
	if (url.indexOf(launchAdUrl2) > -1 || url.indexOf(launchAdUrl3) > -1) {
		const data = JSON.parse(raw);
		if (!data || typeof data !== 'object') return null;
		stripSplashFields(data);
		return JSON.stringify(data);
	}
	return null;
}

(() => {
	try {
		const raw = typeof $response !== 'undefined' ? $response.body : null;
		const url = typeof $request !== 'undefined' ? $request.url : '';
		const modified = modifyMain(url, raw);
		$done(modified !== null ? { body: modified } : {});
	} catch (_) {
		$done({});
	}
})();
