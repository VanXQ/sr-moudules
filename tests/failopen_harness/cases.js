'use strict';
/**
 * fail-open 用例集（任务书 §15.2 覆盖维度）
 *
 * 每个用例：{ script, id, title, request, response, store?, argument?,
 *             expect, check?, expectNoOutbound?, expectNoNotification? }
 *
 * expect 语义：
 *   passthrough  — $done({}) 原样放行
 *   same         — 返回体与输入等价（JSON 归一化后相等），或 $done({})
 *   changed      — 返回了修改后的 body（配合 check() 断言改了什么）
 *   headers      — $done({headers})（youtube.request log_event）
 *   empty200     — $done({response:{status:200,...}})（initplayback 回退）
 *   notify-exit  — $done({}) 且发了一条 $notification（未匹配路由）
 *   any          — 只要求 $done 恰好一次、无异常、无出站调用
 *
 * FAIL = 脚本未满足 fail-open 要求（$done 次数 ≠1、抛未捕获异常、
 * 改了不该改的东西、或发起了意外出站调用），是审计发现，不是 harness 故障。
 */

const b64 = (s) => Buffer.from(s, 'utf8').toString('base64');

function bigDouyin() {
  const list = [];
  for (let i = 0; i < 3000; i++) {
    list.push({ aweme_id: String(i), is_ads: i % 10 === 0, desc: 'x'.repeat(1400), author: { nickname: 'n'.repeat(40) } });
  }
  return JSON.stringify({ aweme_list: list });
}
function bigJd() {
  const floors = [];
  for (let i = 0; i < 20000; i++) floors.push({ mId: i % 3 ? 'normalFloor' : 'banner', data: { x: 'y'.repeat(200) } });
  return JSON.stringify({ floors });
}
function bigPdd() {
  let divs = '';
  for (let i = 0; i < 20000; i++) divs += `<div class="index_goods-list-big-container__abc${i}"><div>item ${i}</div></div>`;
  return `<!doctype html><html><head></head><body>${divs}<script id="__NEXT_DATA__" type="application/json">${JSON.stringify({ props: { pageProps: { serverData: [{ key: 'normalList', value: 1 }] } } })}</script></body></html>`;
}
function bigTaobao() {
  const sections = [];
  for (let i = 0; i < 20000; i++) {
    sections.push({ bizData: { 'taobao-splash': { data: [{ waitTime: 5, imgUrl: 'https://x/y.jpg', startTime: 1 }] } } });
  }
  return JSON.stringify({ data: { containers: { splash_home_base: { base: { sections } } } } });
}
function bigWeibo() {
  const statuses = [];
  for (let i = 0; i < 20000; i++) {
    statuses.push({ id: i, text: 't'.repeat(200), mblogtypename: i % 7 === 0 ? '广告' : '原创' });
  }
  return JSON.stringify({ statuses });
}
function bigXhs() {
  const data = [];
  for (let i = 0; i < 60000; i++) {
    data.push({ model_type: 'note', id: String(i), ads_info: i % 5 === 0 ? { a: 1 } : undefined, note_attributes: [] });
  }
  return JSON.stringify({ code: 0, success: true, data });
}

const UA_VIDEO = { 'user-agent': 'com.google.ios.youtube/19.0.0 (iPhone; iOS 17.0)' };
const UA_MUSIC = { 'user-agent': 'com.google.ios.youtubemusic/6.0.0 (iPhone; iOS 17.0)' };

const cases = [
  // ================= douyin-adblock.js =================
  { script: 'douyin-adblock.js', id: 'douyin-01', title: '推荐流：含广告条目应被剔除',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/?type=0' },
    response: { body: JSON.stringify({ aweme_list: [{ aweme_id: '1', is_ads: true }, { aweme_id: '2' }, { aweme_id: '3', is_ads: 1 }, { aweme_id: '4', raw_ad_data: {} }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.aweme_list.length === 1 ? '' : `aweme_list 应剩 1 条，实剩 ${o.aweme_list.length} 条`; } },
  { script: 'douyin-adblock.js', id: 'douyin-02', title: '推荐流：无广告时原样返回',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: JSON.stringify({ aweme_list: [{ aweme_id: '1' }, { aweme_id: '2' }] }), status: 200 },
    expect: 'same' },
  { script: 'douyin-adblock.js', id: 'douyin-03', title: '空响应体',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: '', status: 200 }, expect: 'passthrough' },
  { script: 'douyin-adblock.js', id: 'douyin-04', title: '畸形 JSON（protobuf 响应同理）',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: '{not json\x00\x01\x02 binary', status: 200 }, expect: 'passthrough' },
  { script: 'douyin-adblock.js', id: 'douyin-05', title: '缺失关键字段（无 aweme_list）',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: JSON.stringify({ status_code: 0 }), status: 200 }, expect: 'same' },
  { script: 'douyin-adblock.js', id: 'douyin-06', title: '字段类型错误：aweme_list 为字符串、条目为 null/数字',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: JSON.stringify({ aweme_list: 'nope' }), status: 200 }, expect: 'same' },
  { script: 'douyin-adblock.js', id: 'douyin-07', title: '字段类型错误：列表内混杂 null/数字/广告',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: JSON.stringify({ aweme_list: [null, 42, 'x', { is_ads: 1 }, { aweme_id: '9' }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.aweme_list.length === 4 ? '' : `应剩 4 条，实剩 ${o.aweme_list.length} 条`; } },
  { script: 'douyin-adblock.js', id: 'douyin-08', title: '超大响应体（约 5MB）',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: bigDouyin(), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.aweme_list.length === 2700 ? '' : `应剩 2700 条，实剩 ${o.aweme_list.length} 条`; } },
  { script: 'douyin-adblock.js', id: 'douyin-09', title: '未知 URL（不在 RULES 内）',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/unknown_endpoint/' },
    response: { body: JSON.stringify({ aweme_list: [{ aweme_id: '1', is_ads: true }] }), status: 200 }, expect: 'same' },
  { script: 'douyin-adblock.js', id: 'douyin-10', title: '$response.body 缺失（undefined）',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/feed/' },
    response: { body: undefined, status: 200 }, expect: 'passthrough' },
  { script: 'douyin-adblock.js', id: 'douyin-11', title: '综合搜索 general：type=1 内嵌广告',
    request: { url: 'https://aweme.snssdk.com/aweme/v1/general/search/single/?q=x' },
    response: { body: JSON.stringify({ data: [{ type: 1, aweme_info: { is_ads: true } }, { type: 1, aweme_info: {} }, { type: 2 }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.data.length === 2 ? '' : `应剩 2 条，实剩 ${o.data.length} 条`; } },

  // ================= jd.js =================
  { script: 'jd.js', id: 'jd-01', title: '明文 JSON：开屏 images 应被清空',
    request: { url: 'https://api.m.jd.com/client.action?functionId=getSplash' },
    response: { body: JSON.stringify({ images: ['a.jpg', 'b.jpg'], showTimesDaily: 3 }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.images.length === 0 && o.showTimesDaily === 0 ? '' : `images/showTimesDaily 未清零：${a.body.slice(0, 120)}`; } },
  { script: 'jd.js', id: 'jd-02', title: 'base64 包裹 JSON（整包 base64）',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: b64(JSON.stringify({ floors: [{ mId: 'banner', data: {} }, { mId: 'normal', data: {} }] })), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(Buffer.from(a.body, 'base64').toString('utf8')); return o.floors.length === 1 ? '' : `floors 应剩 1 条，实剩 ${o.floors.length} 条`; } },
  { script: 'jd.js', id: 'jd-03', title: 'JSON 字符串内嵌 base64（双层包装）',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: JSON.stringify(b64(JSON.stringify({ floors: [{ mId: 'banner', data: {} }] }))), status: 200 },
    expect: 'changed', check: (a) => { const inner = JSON.parse(Buffer.from(JSON.parse(a.body), 'base64').toString('utf8')); return inner.floors.length === 0 ? '' : `floors 应清空，实剩 ${inner.floors.length} 条`; } },
  { script: 'jd.js', id: 'jd-04', title: '畸形体：既非 JSON 也非合法 base64',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: 'not json at all!!! ###', status: 200 }, expect: 'passthrough' },
  { script: 'jd.js', id: 'jd-05', title: '非 200 状态',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: JSON.stringify({ floors: [{ mId: 'banner' }] }), status: 500 }, expect: 'passthrough' },
  { script: 'jd.js', id: 'jd-06', title: '未知 URL（非 client.action）',
    request: { url: 'https://api.m.jd.com/other.action?functionId=home' },
    response: { body: JSON.stringify({ floors: [{ mId: 'banner' }] }), status: 200 }, expect: 'passthrough' },
  { script: 'jd.js', id: 'jd-07', title: '字段类型错误：floors/floorList 非数组、条目为 null',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: JSON.stringify({ floors: 'nope', floorList: [null, { type: 'float' }, 42], webViewFloorList: 'x' }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.floorList.length === 2 ? '' : `floorList 应剩 2 条，实剩 ${o.floorList.length} 条`; } },
  { script: 'jd.js', id: 'jd-08', title: 'functionId 含非法百分号编码',
    request: { url: 'https://api.m.jd.com/client.action?functionId=%E0%A4%A' },
    response: { body: JSON.stringify({ floors: [{ mId: 'banner', data: {} }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.floors.length === 0 ? '' : 'banner 未被清除'; } },
  { script: 'jd.js', id: 'jd-09', title: '超大响应体（约 5MB）',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: bigJd(), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.floors.every((f) => f.mId !== 'banner') ? '' : '仍有 banner 残留'; } },
  { script: 'jd.js', id: 'jd-10', title: 'data/result 嵌套 base64 字符串字段',
    request: { url: 'https://api.m.jd.com/client.action?functionId=home' },
    response: { body: JSON.stringify({ data: b64(JSON.stringify({ floors: [{ mId: 'banner', data: {} }] })) }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); const inner = JSON.parse(Buffer.from(o.data, 'base64').toString('utf8')); return inner.floors.length === 0 ? '' : '嵌套 floors 未清理'; } },

  // ================= pinduoduo.js =================
  { script: 'pinduoduo.js', id: 'pdd-01', title: '__NEXT_DATA__ 内 serverData 含广告 key',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: `<html><head></head><body><script id="__NEXT_DATA__" type="application/json">${JSON.stringify({ props: { pageProps: { serverData: [{ key: 'goodsRecommendList', v: 1 }, { key: 'adBanner', v: 2 }, { key: 'normalList', v: 3 }] } } })}</script></body></html>`, status: 200 },
    expect: 'changed', check: (a) => a.body.includes('goodsRecommendList') || a.body.includes('adBanner') ? '广告 serverData 未被过滤' : '' },
  { script: 'pinduoduo.js', id: 'pdd-02', title: '无 __NEXT_DATA__、有推广 div：应移除并注入隐藏样式',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: '<html><head></head><body><div class="index_gif-container__x"><div>ad</div></div><div class="keep">ok</div></body></html>', status: 200 },
    expect: 'changed', check: (a) => (a.body.includes('index_gif-container__x') ? '推广 div 未移除' : '') || (!a.body.includes('ukix-pickup-adblock') ? '隐藏样式未注入' : '') || (!a.body.includes('class="keep"') ? '正常 div 被误删' : '') },
  { script: 'pinduoduo.js', id: 'pdd-03', title: '普通页面（无推广、无 html/head/body 标记）',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: '<div class="keep">ok</div>', status: 200 }, expect: 'passthrough' },
  { script: 'pinduoduo.js', id: 'pdd-04', title: '__NEXT_DATA__ 内 JSON 畸形（无推广 div，应 fail-open 透传）',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: '<html><head></head><body><script id="__NEXT_DATA__" type="application/json">{broken json</script></body></html>', status: 200 },
    expect: 'passthrough' },
  { script: 'pinduoduo.js', id: 'pdd-05', title: '非 200 状态',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: '<html></html>', status: 404 }, expect: 'passthrough' },
  { script: 'pinduoduo.js', id: 'pdd-06', title: '未知 URL（缺 from_app_scan 参数）',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?foo=1' },
    response: { body: '<html></html>', status: 200 }, expect: 'passthrough' },
  { script: 'pinduoduo.js', id: 'pdd-07', title: '超大响应体（1.52MB HTML、2 万个 div）',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: bigPdd(), status: 200 },
    expect: 'changed', check: (a) => a.body.includes('index_goods-list-big-container__abc') ? '推广 div 未移除干净' : '' },
  { script: 'pinduoduo.js', id: 'pdd-08', title: '空响应体',
    request: { url: 'https://m.pinduoduo.net/mdkd/package?from_app_scan=1' },
    response: { body: '', status: 200 }, expect: 'passthrough' },

  // ================= taobao.js =================
  { script: 'taobao.js', id: 'tb-01', title: '视频接口：duration/resources 应被清空',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.cloudvideo.video.query' },
    response: { body: JSON.stringify({ data: { duration: 30, resources: [1, 2], caches: [3], respTimeInMs: 123 } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.data.duration === 0 && o.data.resources.length === 0 ? '' : `video 字段未清零：${a.body.slice(0, 120)}`; } },
  { script: 'taobao.js', id: 'tb-02', title: '开屏接口：广告时间窗应被推到 2090',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.wireless.home.splash.awesome.get' },
    response: { body: JSON.stringify({ data: { containers: { splash_home_base: { base: { sections: [{ bizData: { 'taobao-splash': { data: [{ waitTime: 5, imgUrl: 'https://x/a.jpg', startTime: 1 }] } } }] } } } } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); const ad = o.data.containers.splash_home_base.base.sections[0].bizData['taobao-splash'].data[0]; return ad.waitTime === 0 && ad.imgUrl === '' && ad.startTime === 3818332800000 ? '' : `splash 广告未失效：${JSON.stringify(ad)}`; } },
  { script: 'taobao.js', id: 'tb-03', title: '弹窗模板 JSON：images/videos 清空、enable=false',
    request: { url: 'https://poplayer.template.alibaba.com/abc-def.json' },
    response: { body: JSON.stringify({ res: { images: [1], videos: [2] }, mainRes: { images: [3] }, enable: true }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.res.images.length === 0 && o.enable === false ? '' : 'activity 字段未清理'; } },
  { script: 'taobao.js', id: 'tb-04', title: '畸形 JSON',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.cloudvideo.video.query' },
    response: { body: '{oops', status: 200 }, expect: 'passthrough' },
  { script: 'taobao.js', id: 'tb-05', title: '顶层为数组',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.cloudvideo.video.query' },
    response: { body: '[1,2,3]', status: 200 }, expect: 'passthrough' },
  { script: 'taobao.js', id: 'tb-06', title: '字段类型错误：data 为字符串、sections 为对象',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.wireless.home.splash.awesome.get' },
    response: { body: JSON.stringify({ data: 'nope' }), status: 200 }, expect: 'passthrough' },
  { script: 'taobao.js', id: 'tb-07', title: '未知 host',
    request: { url: 'https://acs.m.taobao.com/gw/mtop.taobao.cloudvideo.video.query' },
    response: { body: JSON.stringify({ data: { duration: 30 } }), status: 200 }, expect: 'passthrough' },
  { script: 'taobao.js', id: 'tb-08', title: '未知 path（同 host 不同接口）',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.other.api' },
    response: { body: JSON.stringify({ data: { duration: 30 } }), status: 200 }, expect: 'passthrough' },
  { script: 'taobao.js', id: 'tb-09', title: '超大响应体（约 4MB splash）',
    request: { url: 'https://guide-acs.m.taobao.com/gw/mtop.taobao.wireless.home.splash.awesome.get' },
    response: { body: bigTaobao(), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); const ads = o.data.containers.splash_home_base.base.sections; return ads.every((s) => s.bizData['taobao-splash'].data[0].waitTime === 0) ? '' : '仍有 splash 广告未失效'; } },

  // ================= weibo_launch.js =================
  { script: 'weibo_launch.js', id: 'wbl-01', title: 'sdkad.php：时间窗推至 2040、时长清零、push 开屏关闭',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php' },
    response: { body: `cb({"ads":[{"id":1,"displaytime":5}],"background_delay_display_time":5,"show_push_splash_ad":true,"realtime_ad_video_stall_time":3,"realtime_ad_timeout_duration":5})`, status: 200 },
    expect: 'changed', check: (a) => { const m = a.body.match(/\{[\s\S]*\}/); if (!m) return '返回体无 JSON'; const o = JSON.parse(m[0]); return o.ads[0].begintime === '2040-01-01 00:00:00' && o.ads[0].displaytime === 0 && o.show_push_splash_ad === false && o.background_delay_display_time === 31536000 && o.realtime_ad_video_stall_time === 0 ? '' : `sdkad 未失效：${a.body.slice(0, 180)}`; } },
  { script: 'weibo_launch.js', id: 'wbl-02', title: 'wbpullad.lua：cached_ad.ads 时间窗推至 2090、duration=0',
    request: { url: 'https://wbapp.uve.weibo.com/wbapplua/wbpullad.lua' },
    response: { body: JSON.stringify({ cached_ad: { ads: [{ id: 1, duration: 5, show_count: 0 }] } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); const ad = o.cached_ad.ads[0]; return ad.start_date === 3818332800 && ad.end_date === 3818419199 && ad.duration === 0 && ad.show_count === 50 ? '' : `cached_ad 未失效：${JSON.stringify(ad)}`; } },
  { script: 'weibo_launch.js', id: 'wbl-03', title: 'sdkad.php：花括号内 JSON 畸形',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php' },
    response: { body: 'cb({broken json})', status: 200 }, expect: 'passthrough' },
  { script: 'weibo_launch.js', id: 'wbl-04', title: 'wbpullad.lua：整体非 JSON',
    request: { url: 'https://wbapp.uve.weibo.com/wbapplua/wbpullad.lua' },
    response: { body: 'not json', status: 200 }, expect: 'passthrough' },
  { script: 'weibo_launch.js', id: 'wbl-05', title: 'sdkad.php：body 无花括号',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php' },
    response: { body: 'plain text no braces', status: 200 }, expect: 'same' },
  { script: 'weibo_launch.js', id: 'wbl-06', title: '未知 URL：原样返回',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/other.php' },
    response: { body: JSON.stringify({ ads: [1] }), status: 200 }, expect: 'same' },
  { script: 'weibo_launch.js', id: 'wbl-07', title: '匹配 URL 但 body 为空字符串',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php' },
    response: { body: '', status: 200 }, expect: 'same' },
  { script: 'weibo_launch.js', id: 'wbl-08', title: '匹配 URL 但 $response.body 缺失',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php' },
    response: { body: undefined, status: 200 }, expect: 'passthrough' },
  { script: 'weibo_launch.js', id: 'wbl-09', title: 'bootpreload /v2/ad/preload：广告及 creatives 时间窗推至 2090',
    request: { url: 'https://bootpreload.uve.weibo.com/v2/ad/preload?from=ios' },
    response: { body: JSON.stringify({ ads: [{ id: 'a1', start_time: 1, end_time: 2, display_duration: 5, creatives: [{ id: 'c1', start_time: 1, end_time: 2, display_duration: 5 }] }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); const ad = o.ads[0]; const c = ad.creatives[0]; return ad.start_time === 3818332800 && ad.display_duration === 0 && c.start_time === 3818332800 && c.display_duration === 0 ? '' : `preload 未失效：${a.body.slice(0, 180)}`; } },
  { script: 'weibo_launch.js', id: 'wbl-10', title: 'sdkad.php：多行 JSON + OK 尾标',
    request: { url: 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php' },
    response: { body: '{\n  "show_push_splash_ad": true,\n  "ads": [\n    {"id": 9, "displaytime": 3}\n  ]\n}OK', status: 200 },
    expect: 'changed', check: (a) => { const m = a.body.match(/\{[\s\S]*\}/); if (!m) return '无 JSON'; const o = JSON.parse(m[0]); return o.ads[0].begintime === '2040-01-01 00:00:00' && a.body.endsWith('OK') ? '' : `多行 sdkad 处理失败：${a.body.slice(0, 150)}`; } },
  { script: 'weibo_launch.js', id: 'wbl-11', title: 'wbapp /preload/get_ad：cached_ad 推至 2090',
    request: { url: 'https://wbapp.uve.weibo.com/preload/get_ad?uid=1' },
    response: { body: JSON.stringify({ cached_ad: { ads: [{ id: 2, duration: 4 }] } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.cached_ad.ads[0].start_date === 3818332800 && o.cached_ad.ads[0].duration === 0 ? '' : 'get_ad 未失效'; } },

  // ================= weibo_main.js =================
  { script: 'weibo_main.js', id: 'wbm-01', title: '好友时间线：广告/热推状态应被剔除',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: JSON.stringify({ statuses: [{ id: 1, mblogtypename: '广告' }, { id: 2, text: 'ok' }, { id: 3, promotion: { type: 'ad' } }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.statuses.length === 1 && o.statuses[0].id === 2 ? '' : `statuses 应剩 1 条，实剩 ${o.statuses.length} 条`; } },
  { script: 'weibo_main.js', id: 'wbm-02', title: 'cardlist：card_type=118 的卡片组应被剔除',
    request: { url: 'https://api.weibo.cn/2/cardlist' },
    response: { body: JSON.stringify({ cards: [{ card_group: [{ card_type: 118 }, { card_type: 1 }] }, { card_type: 9, mblog: { mblogtypename: '广告' } }, { card_type: 9, mblog: {} }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.cards.length === 2 && o.cards[0].card_group.length === 1 ? '' : `cards 处理异常：${a.body.slice(0, 150)}`; } },
  { script: 'weibo_main.js', id: 'wbm-03', title: '个人页 /profile/me：vip/任务卡片处理',
    request: { url: 'https://api.weibo.cn/2/profile/me' },
    response: { body: JSON.stringify({ items: [{ itemId: 'profileme_mine', header: { vipView: { a: 1 } } }, { itemId: '100505_-_vipkaitong' }, { itemId: 'other' }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.items.length === 2 && o.items[0].header.vipView === null ? '' : `items 处理异常：${a.body.slice(0, 150)}`; } },
  { script: 'weibo_main.js', id: 'wbm-04', title: '详情页 /statuses/extend：相关推荐/关注模块移除',
    request: { url: 'https://api.weibo.cn/2/statuses/extend' },
    response: { body: JSON.stringify({ trend: { titles: { title: '相关推荐' } }, follow_data: { x: 1 } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return !('trend' in o) && o.follow_data === null ? '' : `extend 未处理：${a.body.slice(0, 120)}`; } },
  { script: 'weibo_main.js', id: 'wbm-05', title: '未知 URL：原样返回 body',
    request: { url: 'https://api.weibo.cn/2/unknown/endpoint' },
    response: { body: JSON.stringify({ statuses: [{ id: 1, mblogtypename: '广告' }] }), status: 200 }, expect: 'same' },
  { script: 'weibo_main.js', id: 'wbm-06', title: '匹配 URL 但 body 为畸形 JSON',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: '{broken', status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-07', title: '持久化 mainConfig 损坏（非 JSON 字符串）',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: JSON.stringify({ statuses: [{ id: 1 }] }), status: 200 },
    store: { mainConfig: '{corrupted json' }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-08', title: '持久化 itemMenusConfig 损坏',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: JSON.stringify({ statuses: [{ id: 1 }] }), status: 200 },
    store: { itemMenusConfig: '###not json###' }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-09', title: '字段类型错误：statuses 为数字',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: JSON.stringify({ statuses: 42 }), status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-10', title: '字段类型错误：个人页 itemId 为数字',
    request: { url: 'https://api.weibo.cn/2/profile/me' },
    response: { body: JSON.stringify({ items: [{ itemId: 123 }] }), status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-11', title: '皮肤预览：data.skin_info 缺失',
    request: { url: 'https://new.vip.weibo.cn/littleskin/preview' },
    response: { body: JSON.stringify({ data: {} }), status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-12', title: '/2/page：card_group 条目缺 itemid',
    request: { url: 'https://api.weibo.cn/2/page?x=1' },
    response: { body: JSON.stringify({ cards: [{ card_group: [{ card_type: 1 }] }] }), status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-13', title: '/search/finder：channelInfo 缺失',
    request: { url: 'https://api.weibo.cn/2/search/finder' },
    response: { body: JSON.stringify({}), status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-14', title: '超大响应体（约 5MB 时间线）',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: bigWeibo(), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.statuses.every((s) => s.mblogtypename !== '广告') ? '' : '仍有广告残留'; } },
  { script: 'weibo_main.js', id: 'wbm-15', title: '匹配 URL 但 $response.body 缺失',
    request: { url: 'https://api.weibo.cn/2/statuses/friends/timeline' },
    response: { body: undefined, status: 200 }, expect: 'passthrough' },
  { script: 'weibo_main.js', id: 'wbm-16', title: '超话 topicHandler：itemid 为数字（需开 removeUnfollowTopic）',
    request: { url: 'https://api.weibo.cn/2/statuses/container_timeline_topic' },
    response: { body: JSON.stringify({ items: [{ category: 'card', data: { itemid: 12345 } }] }), status: 200 },
    store: { mainConfig: JSON.stringify({ removeUnfollowTopic: true, removeUnusedPart: true }) }, expect: 'passthrough' },

  // ================= xiaohongshu.js =================
  { script: 'xiaohongshu.js', id: 'xhs-01', title: 'v6/homefeed：ads_info/带货/商品条目应被剔除',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v6/homefeed?x=1' },
    response: { body: JSON.stringify({ code: 0, success: true, data: [{ model_type: 'note', id: '1' }, { model_type: 'note', ads_info: { a: 1 } }, { model_type: 'live_v2' }, { model_type: 'note', has_related_goods: true }, { model_type: 'note', note_attributes: ['goods'] }] }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.data.length === 1 ? '' : `data 应剩 1 条，实剩 ${o.data.length} 条`; } },
  { script: 'xiaohongshu.js', id: 'xhs-02', title: 'splash_config：广告时间窗推到 2090',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v2/system_service/splash_config' },
    response: { body: JSON.stringify({ code: 0, success: true, data: { ads_groups: [{ start_time: 1, end_time: 2, ads: [{ start_time: 1, end_time: 2 }] }] } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); const g = o.data.ads_groups[0]; return g.start_time === 3818332800 && g.ads[0].end_time === 3818419199 ? '' : '时间窗未改写'; } },
  { script: 'xiaohongshu.js', id: 'xhs-03', title: 'v10/search/notes：只保留 model_type=note',
    request: { url: 'https://so.xiaohongshu.com/api/sns/v10/search/notes' },
    response: { body: JSON.stringify({ code: 0, success: true, data: { items: [{ model_type: 'note' }, { model_type: 'video' }, { model_type: 'note' }] } }), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.data.items.length === 2 ? '' : `items 应剩 2 条，实剩 ${o.data.items.length} 条`; } },
  { script: 'xiaohongshu.js', id: 'xhs-04', title: '畸形 JSON',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v6/homefeed' },
    response: { body: '{bad', status: 200 }, expect: 'passthrough' },
  { script: 'xiaohongshu.js', id: 'xhs-05', title: 'success=false：直接放行',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v6/homefeed' },
    response: { body: JSON.stringify({ code: -1, success: false, data: [] }), status: 200 }, expect: 'passthrough' },
  { script: 'xiaohongshu.js', id: 'xhs-06', title: '未知 URL',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v9/unknown' },
    response: { body: JSON.stringify({ code: 0, success: true, data: [] }), status: 200 }, expect: 'passthrough' },
  { script: 'xiaohongshu.js', id: 'xhs-07', title: '字段类型错误：data 为字符串',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v6/homefeed' },
    response: { body: JSON.stringify({ code: 0, success: true, data: 'nope' }), status: 200 }, expect: 'passthrough' },
  { script: 'xiaohongshu.js', id: 'xhs-08', title: 'images_list 含 null 条目（v1/note/imagefeed）',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v1/note/imagefeed' },
    response: { body: JSON.stringify({ code: 0, success: true, data: [{ note_list: [{ images_list: [null, { live_photo_file_id: 'f1', live_photo: {} }] }] }] }), status: 200 },
    expect: 'passthrough' },
  { script: 'xiaohongshu.js', id: 'xhs-09', title: '持久化缓存损坏（redBookLivePhoto 非 JSON）',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v1/interaction/comment/video/download' },
    response: { body: JSON.stringify({ code: 0, success: true, data: { video: { video_id: 'v1' } } }), status: 200 },
    store: { redBookCommentLivePhoto: '{corrupted' }, expect: 'same' },
  { script: 'xiaohongshu.js', id: 'xhs-10', title: '超大响应体（约 4MB homefeed）',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v6/homefeed' },
    response: { body: bigXhs(), status: 200 },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.data.every((i) => !i.ads_info) ? '' : '仍有 ads_info 残留'; } },
  { script: 'xiaohongshu.js', id: 'xhs-11', title: '非 200 状态',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v6/homefeed' },
    response: { body: JSON.stringify({ code: 0, success: true, data: [] }), status: 503 }, expect: 'passthrough' },
  { script: 'xiaohongshu.js', id: 'xhs-12', title: 'live_photo/save：datas 为空且缓存有数据时用缓存补全',
    request: { url: 'https://edith.xiaohongshu.com/api/sns/v1/note/live_photo/save' },
    response: { body: JSON.stringify({ code: 0, success: true, data: { datas: [] } }), status: 200 },
    store: { redBookLivePhoto: JSON.stringify([{ file_id: 'f1', video_id: 'v1', url: 'https://cdn/x.mp4' }]) },
    expect: 'changed', check: (a) => { const o = JSON.parse(a.body); return o.data.datas.length === 1 ? '' : '缓存未补全 datas'; } },

  // ================= youtube.request.js =================
  // 注意：Shadowrocket 里 $request.bodyBytes 经 Surge 适配器读 $request.body；
  // mock 按同样语义把二进制体放在 $request.body（Uint8Array）。
  { script: 'youtube.request.js', id: 'ytr-01', title: 'log_event（视频端）：剥离 content-encoding',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/log_event', headers: { ...UA_VIDEO, 'content-encoding': 'gzip' }, body: new Uint8Array(0) },
    response: { status: 200 },
    expect: 'headers', check: (a) => ('content-encoding' in a.headers ? 'content-encoding 未剥离' : '') },
  { script: 'youtube.request.js', id: 'ytr-02', title: 'log_event（音乐端）：无缓存 clientKey 时剥离 hot-hash',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/log_event', headers: { ...UA_MUSIC, 'x-youtube-hot-hash-data': 'abc' }, body: new Uint8Array(0) },
    response: { status: 200 },
    expect: 'headers', check: (a) => ('x-youtube-hot-hash-data' in a.headers ? 'hot-hash 未剥离' : '') },
  { script: 'youtube.request.js', id: 'ytr-03', title: 'log_event：已有缓存 clientKey 时保留 hot-hash',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/log_event', headers: { ...UA_MUSIC, 'x-youtube-hot-hash-data': 'abc' }, body: new Uint8Array(0) },
    response: { status: 200 },
    store: { YouTubeConfig: JSON.stringify({ youtubeMusic: { clientKey: 'k', encryptKey: 'e' } }) },
    expect: 'headers', check: (a) => ('x-youtube-hot-hash-data' in a.headers ? '' : 'hot-hash 不应被剥离') },
  { script: 'youtube.request.js', id: 'ytr-04', title: 'initplayback：返回空 200、清缓存（回退 v1/player）',
    request: { url: 'https://rr1---sn.googlevideo.com/initplayback?x=1&ack=1', headers: { ...UA_VIDEO }, body: new Uint8Array(0) },
    response: { status: 200 },
    store: { YouTubeConfig: JSON.stringify({ youtube: { clientKey: 'k' } }) },
    expect: 'empty200', check: (a, r) => (r.storeWrites.some((w) => w.key === 'YouTubeConfig') ? '' : '未清理 YouTubeConfig 缓存') },
  { script: 'youtube.request.js', id: 'ytr-05', title: '未知 URL：原样放行',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/get_watch', headers: { ...UA_VIDEO }, body: new Uint8Array(0) },
    response: { status: 200 }, expect: 'passthrough' },
  { script: 'youtube.request.js', id: 'ytr-06', title: '请求头缺 user-agent',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/log_event', headers: {}, body: new Uint8Array(0) },
    response: { status: 200 }, expect: 'passthrough' },
  { script: 'youtube.request.js', id: 'ytr-07', title: '请求头对象缺失（$request.headers 为 undefined）',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/log_event', headers: undefined, body: new Uint8Array(0) },
    response: { status: 200 }, expect: 'passthrough' },
  { script: 'youtube.request.js', id: 'ytr-08', title: '持久化 YouTubeConfig 损坏',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/log_event', headers: { ...UA_VIDEO }, body: new Uint8Array(0) },
    response: { status: 200 },
    store: { YouTubeConfig: '{corrupted' }, expect: 'passthrough' },
  { script: 'youtube.request.js', id: 'ytr-09', title: 'initplayback 且 $argument 为畸形 JSON 字符串',
    request: { url: 'https://rr1---sn.googlevideo.com/initplayback?x=1&ack=1', headers: { ...UA_VIDEO }, body: new Uint8Array(0) },
    response: { status: 200 },
    argument: '{"captionLang":', expect: 'passthrough' },
  { script: 'youtube.request.js', id: 'ytr-10', title: 'initplayback 且 $argument 含未替换占位符 {{{...}}}',
    request: { url: 'https://rr1---sn.googlevideo.com/initplayback?x=1&ack=1', headers: { ...UA_VIDEO }, body: new Uint8Array(0) },
    response: { status: 200 },
    argument: '{"captionLang":"{{{字幕翻译语言}}}"}', expect: 'empty200' },
  { script: 'youtube.request.js', id: 'ytr-11', title: 'initplayback 且 $argument 为合法 JSON',
    request: { url: 'https://rr1---sn.googlevideo.com/initplayback?x=1&ack=1', headers: { ...UA_VIDEO }, body: new Uint8Array(0) },
    response: { status: 200 },
    argument: '{"captionLang":"off"}', expect: 'empty200' },

  // ================= youtube.response.js =================
  // 注意：同上，二进制响应体放在 $response.body（Uint8Array），
  // 与 Surge 适配器 bodyBytes→body 的语义一致。只读审计，不改脚本。
  { script: 'youtube.response.js', id: 'ytp-01', title: 'player + 空 protobuf 体',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: new Uint8Array(0), status: 200 }, expect: 'any' },
  { script: 'youtube.response.js', id: 'ytp-02', title: 'player + 随机损坏的 protobuf 体',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: Uint8Array.from([0xff, 0xfe, 0xfd, 0x80, 0x80, 0x80, 0x80, 0x80, 0x01, 0x00, 0x07, 0x12, 0xff]), status: 200 },
    expect: 'passthrough' },
  { script: 'youtube.response.js', id: 'ytp-03', title: 'player + 仅含未知字段的合法 protobuf（field 1 varint）',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: Uint8Array.from([0x08, 0x01]), status: 200 }, expect: 'any' },
  { script: 'youtube.response.js', id: 'ytp-04', title: 'player + bodyBytes 为 null',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: null, status: 200 }, expect: 'passthrough' },
  { script: 'youtube.response.js', id: 'ytp-05', title: '未知 youtubei 路径（不在路由表内）',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/att/get?key=x', headers: { ...UA_VIDEO } },
    response: { body: new Uint8Array(0), status: 200 }, expect: 'notify-exit' },
  { script: 'youtube.response.js', id: 'ytp-06', title: '请求头缺 user-agent（音乐端判定）',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: {} },
    response: { body: new Uint8Array(0), status: 200 }, expect: 'passthrough' },
  { script: 'youtube.response.js', id: 'ytp-07', title: '持久化 YouTubeConfig 损坏',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: new Uint8Array(0), status: 200 },
    store: { YouTubeConfig: '{corrupted' }, expect: 'passthrough' },
  { script: 'youtube.response.js', id: 'ytp-08', title: '持久化 YouTubeAdvertiseInfo 损坏',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: new Uint8Array(0), status: 200 },
    store: { YouTubeAdvertiseInfo: '###bad###' }, expect: 'passthrough' },
  { script: 'youtube.response.js', id: 'ytp-09', title: '$argument 为畸形 JSON 字符串',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/player?key=x', headers: { ...UA_VIDEO } },
    response: { body: new Uint8Array(0), status: 200 },
    argument: '{"captionLang":', expect: 'passthrough' },
  { script: 'youtube.response.js', id: 'ytp-10', title: 'browse + 空 protobuf 体（音乐端 UA）',
    request: { url: 'https://youtubei.googleapis.com/youtubei/v1/browse?key=x', headers: { ...UA_MUSIC } },
    response: { body: new Uint8Array(0), status: 200 }, expect: 'any' },

  // ================= third-party/weatherkit/v4.1.0/response.bundle.js =================
  // WeatherKit v4.1.0 依赖浏览器全局（URL/TypedArrays）及 $rocket 环境识别，仅对本组注入。
  ...(() => {
    const WK_SCRIPT = 'third-party/weatherkit/v4.1.0/response.bundle.js';
    const WK_ARG = 'Storage="database"&LogLevel="WARN"';
    const WK_GLOBALS = {
      URL, URLSearchParams,
      Int8Array, Uint16Array, Int16Array, Uint32Array, Int32Array,
      Float32Array, Float64Array, BigInt64Array, BigUint64Array,
      $rocket: { version: '2.2.73' },
      console: { log: () => {}, warn: () => {}, error: () => {}, info: () => {}, debug: () => {} },
    };
    const WK_HDR_JSON = { 'Content-Type': 'application/json' };
    const WK_HDR_FB = { 'Content-Type': 'application/vnd.apple.flatbuffer' };
    return [
      { script: WK_SCRIPT, id: 'wk-01', title: 'v1/availability 解锁下一小时降水/预警/空气质量',
        globals: WK_GLOBALS, argument: WK_ARG, settleMs: 100,
        request: { url: 'https://weatherkit.apple.com/api/v1/availability/39.9/116.4?country=CN', method: 'GET', headers: {} },
        response: { status: 200, headers: WK_HDR_JSON, body: '["currentWeather","forecastDaily","forecastHourly"]' },
        expect: 'changed',
        check: (doneArg) => {
          const arr = JSON.parse(doneArg.body);
          for (const k of ['forecastNextHour', 'weatherAlerts', 'airQuality']) {
            if (!arr.includes(k)) return `missing unlocked dataset: ${k}`;
          }
        } },
      { script: WK_SCRIPT, id: 'wk-02', title: 'v2/weather 损坏 FlatBuffer 二进制体原样保活',
        globals: WK_GLOBALS, argument: WK_ARG, settleMs: 100,
        request: { url: 'https://weatherkit.apple.com/api/v2/weather/zh-CN/39.9/116.4?countryCode=CN&dataSets=currentWeather', method: 'GET', headers: {} },
        response: { status: 200, headers: WK_HDR_FB, body: Uint8Array.from([0x01, 0x02, 0x03, 0x04]) },
        expect: 'same' },
      { script: WK_SCRIPT, id: 'wk-03', title: 'v3/weather 损坏 FlatBuffer 二进制体原样保活',
        globals: WK_GLOBALS, argument: WK_ARG, settleMs: 100,
        request: { url: 'https://weatherkit.apple.com/api/v3/weather/zh-CN/39.9/116.4?countryCode=CN&dataSets=currentWeather', method: 'GET', headers: {} },
        response: { status: 200, headers: WK_HDR_FB, body: Uint8Array.from([0x09, 0x08, 0x07, 0x06]) },
        expect: 'same' },
      { script: WK_SCRIPT, id: 'wk-04', title: 'v3/weather 合法 JSON 上游数据源失败时原样保活',
        globals: WK_GLOBALS, argument: WK_ARG, settleMs: 100, expectNoOutbound: false,
        request: { url: 'https://weatherkit.apple.com/api/v3/weather/zh-CN/39.9/116.4?countryCode=CN&dataSets=currentWeather', method: 'GET', headers: {} },
        response: { status: 200, headers: WK_HDR_JSON, body: '{"currentWeather":{"metadata":{"latitude":39.9,"longitude":116.4},"temperature":5}}' },
        expect: 'same' },
      { script: WK_SCRIPT, id: 'wk-05', title: 'v3/weather 畸形 JSON 字符串原样保活',
        globals: WK_GLOBALS, argument: WK_ARG, settleMs: 100,
        request: { url: 'https://weatherkit.apple.com/api/v3/weather/zh-CN/39.9/116.4?countryCode=CN&dataSets=currentWeather', method: 'GET', headers: {} },
        response: { status: 200, headers: WK_HDR_JSON, body: '{broken-json' },
        expect: 'same' },
      { script: WK_SCRIPT, id: 'wk-06', title: 'v3/weather JSON 遇 binary-body-mode Uint8Array 原样保活',
        globals: WK_GLOBALS, argument: WK_ARG, settleMs: 100,
        request: { url: 'https://weatherkit.apple.com/api/v3/weather/zh-CN/39.9/116.4?countryCode=CN&dataSets=currentWeather', method: 'GET', headers: {} },
        response: { status: 200, headers: WK_HDR_JSON, body: new TextEncoder().encode('{"currentWeather":{"temperature":5}}') },
        expect: 'same' },
    ];
  })(),
];

module.exports = { cases };
