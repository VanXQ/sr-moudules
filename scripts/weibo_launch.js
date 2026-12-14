//参考@yichahucha 的脚本（Phase 11 fail-open 加固）

const launchAdUrl1 = '/interface/sdk/sdkad.php';
const launchAdUrl2 = '/wbapplua/wbpullad.lua';

function modifyMain(url, raw) {
	if (typeof raw !== 'string' || !raw || typeof url !== 'string') return null;
	if (url.indexOf(launchAdUrl1) > -1) {
		const temp = raw.match(/\{.*\}/);
		if (!temp) return null;
		const data = JSON.parse(temp[0]);
		if (!data || typeof data !== 'object') return null;
		if (data.ads) data.ads = [];
		if (data.background_delay_display_time) data.background_delay_display_time = 60 * 60 * 24 * 1000;
		if (data.show_push_splash_ad) data.show_push_splash_ad = false;
		return JSON.stringify(data) + 'OK';
	}
	if (url.indexOf(launchAdUrl2) > -1) {
		const data = JSON.parse(raw);
		if (!data || typeof data !== 'object') return null;
		if (data.cached_ad && data.cached_ad.ads) {
			data.cached_ad.ads = [];
		}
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
