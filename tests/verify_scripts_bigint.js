'use strict';
// Run all self-managed hosted scripts. Never parse outputs as Numbers when asserting BigInt fidelity.
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
const appsDir = path.join(root, 'modules', 'apps');
const moduleText = fs.readdirSync(appsDir)
  .filter(f => f.startsWith('Van-App-') && f.endsWith('.sgmodule'))
  .sort()
  .map(f => fs.readFileSync(path.join(appsDir, f), 'utf8'))
  .join('\n');

const fixtures = {
  'weibo_main': ['api.weibo.cn/2/statuses/friends/timeline', '"ad":1,"statuses":[]', '"statuses":[]', '"ad":1'],
  'douyin-adblock': ['aweme.snssdk.com/aweme/v1/feed/', '"aweme_list":[{"is_ads":true}]', '"aweme_list":[]'],
  jd: ['api.m.jd.com/client.action?functionId=startup', '"images":["ad"],"showTimesDaily":1', '"images":[]'],
  taobao: ['poplayer.template.alibaba.com/a.json', '"res":{"images":["ad"]}', '"images":[]'],
  pinduoduo: ['m.pinduoduo.net/mdkd/package?from_app_scan=1', '"props":{"pageProps":{"serverData":[{"key":"ad"}]}}', '"serverData":[]'],
  weibo_launch: ['bootpreload.uve.weibo.com/v2/ad/preload', '"ads":[{}]', '"display_duration":0'],
  xiaohongshu: ['edith.xiaohongshu.com/api/sns/v2/system_service/splash_config', '"data":{"ads_groups":[{}]}', '"start_time":3818332800'],
};
const fields = String.raw`"id":1234567890123456789,"nested":[-9007199254740993,9007199254740991,"1234567890123456789","a\"-9007199254740993","__sr_int_0__"]`;
let count = 0, failed = 0;

for (const [name, [route, ad, expected, forbidden]] of Object.entries(fixtures)) {
  const relative = 'scripts/' + name + '.js';
  if (!moduleText.includes('script-path=https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/' + relative)) throw Error(relative);
  const script = new vm.Script(fs.readFileSync(path.join(root, relative), 'utf8'));
  const url = 'https://' + route;
  const wrap = raw => name === 'pinduoduo' ? '<html><script id="__NEXT_DATA__">' + raw + '</script></html>' : raw;
  const raw = '{' + fields + ',' + ad + '}';

  function test(label, body, check, status = { status: 200 }, target = url, storeMap = null) {
    count++;
    const calls = [];
    const store = new Map(Object.entries(storeMap || {}));
    try {
      script.runInNewContext({
        $request: { url: target },
        $response: { body, ...status },
        $httpClient: {},
        $persistentStore: {
          read: k => (store.has(k) ? store.get(k) : null),
          write: (v, k) => { store.set(k, v); return true; },
        },
        $done: r => calls.push(r),
      }, { timeout: 1000 });
      if (calls.length !== 1 || !(check ? check(calls[0].body) : Object.keys(calls[0]).length === 0)) {
        throw Error('output or done count: got ' + JSON.stringify(calls[0]).slice(0, 140));
      }
    } catch (e) {
      console.error('FAIL', name, label, e.message);
      failed++;
    }
  }

  const cleaned = out => typeof out === 'string' && out.includes(fields) && out.includes(expected) && !(forbidden && out.includes(forbidden));
  test('rewrite', wrap(raw), cleaned);
  test('plain', wrap('{  ' + fields + ' }'));
  test('malformed', wrap(raw.slice(0, -1)));
  test('status', wrap(raw), null, { status: 503 });
  test('statusCode', wrap(raw), null, { statusCode: 403 });
  test('exception', wrap(raw), null, { status: { valueOf() { throw Error('status'); } } });
  test('unsafe exponent', wrap('{"bad":1e999,' + ad + '}'));
  test('escaped collision', wrap('{"key":"\\u005f_SR_INT__0",' + fields + ',' + ad + '}'));
  test('invalid numeric key', wrap('{1234567890123456789:1,' + ad + '}'));
  test('unmatched', wrap(raw), null, undefined, 'https://example.org/');

  if (name === 'douyin-adblock') {
    test('retained feed item', '{"aweme_list":[{' + fields + '},{"is_ads":true}]}',
      out => out === '{"aweme_list":[{' + fields + '}]}');
    test('clean feed with is_ads:false fast skip', '{"aweme_list":[{"aweme_id":"7412345678901234567","is_ads":false,"raw_ad_data":""}]}', null);
    test('raw_ad_data truthy removed', '{"aweme_list":[{"aweme_id":"1","is_ads":false,"raw_ad_data":"{\\"x\\":1}"},{"aweme_id":"2","is_ads":false}]}',
      out => out === '{"aweme_list":[{"aweme_id":"2","is_ads":false}]}');
  }

  if (name === 'weibo_main') {
    test('clean timeline zero-ad passthrough', '{"statuses":[{"id":1234567890123456789,"text":"hello \\u0026 world"}]}', null);
    test('dirty timeline removes ad & keeps 64b int', '{"statuses":[{"id":1234567890123456789,"text":"ok"},{"id":2,"mblogtypename":"广告"}]}',
      out => out === '{"statuses":[{"id":1234567890123456789,"text":"ok"}]}');
    test('container get_item default config fast skip', '{"card_type_name":"超话里的好友","card_group":[1]}',
      null, undefined, 'https://api.weibo.cn/2/container/get_item?x=1');
    test('removePage null itemid safety', '{"cards":[{"card_group":[{"id":1},{"itemid":"t:51_top"}]}]}',
      out => out === '{"cards":[{"card_group":[{"id":1}]}]}', undefined, 'https://api.weibo.cn/2/page?containerid=1');
  }

  if (name === 'weibo_launch') {
    test('sdkad truncated large brace payload O(N) fail-open', '{' + 'a'.repeat(100000),
      null, undefined, 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php');
    test('sdkad inverted braces fail-open', '} before {',
      null, undefined, 'https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php');
  }

  if (name === 'xiaohongshu') {
    // Verify ALL 6 unified jq -> JS endpoints preserve 64-bit ints and match original jq semantics!
    test('homefeed unified (all predicates + 64b int)',
      '{"data":[{' + fields + ',"model_type":"note"},{"model_type":"live_v2"},{"ads_info":{"a":1}},{"is_ads":true},{"recommend":{"track_id":"pgy_1"}},{"note_attributes":["GOODS"]},{"note_attributes":["cooperate"]},{"id":2,"note_attributes":["normal"]}]}',
      out => out === '{"data":[{' + fields + ',"model_type":"note"},{"id":2,"note_attributes":["normal"]}]}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v6/homefeed?cursor=1');
    test('homefeed v7 version-agnostic',
      '{"data":[{"id":1,"model_type":"note"},{"recommend":{"track_id":"PGY_2"}}]}',
      out => out === '{"data":[{"id":1,"model_type":"note"}]}',
      undefined, 'https://rec.xiaohongshu.com/api/sns/v7/homefeed?cursor=1');
    test('homefeed clean (fast-skip with benign falsy ad fields)',
      '{"data":[{' + fields + ',"model_type":"note","is_ads":false,"has_related_goods":false,"card_icon":{},"related_ques":null,"note_attributes":["normal"]}]}',
      null, undefined, 'https://edith.xiaohongshu.com/api/sns/v6/homefeed');
    test('homefeed related_ques truthy stripped (0.5 / object)',
      '{"data":[{"id":1,"model_type":"note","related_ques":{"q":1}},{"id":2,"model_type":"note","related_ques":0.5}]}',
      out => out === '{"data":[{"id":1,"model_type":"note"},{"id":2,"model_type":"note"}]}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v6/homefeed');
    test('homefeed non-empty card_icon stripped',
      '{"data":[{"id":1,"model_type":"note"},{"id":2,"model_type":"note","card_icon":{"url":"x"}}]}',
      out => out === '{"data":[{"id":1,"model_type":"note"}]}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v6/homefeed');
    test('followfeed_v4 clean fast-skip & dirty filter',
      '{"data":{"items":[{"id":1,"recommend_reason":"friend"}]}}',
      null, undefined, 'https://edith.xiaohongshu.com/api/sns/v4/followfeed');
    test('followfeed_v4 removes recommend_user',
      '{"data":{"items":[{"id":1},{"id":2,"recommend_reason":"recommend_user"}]}}',
      out => out === '{"data":{"items":[{"id":1}]}}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v4/followfeed');
    test('follow_recommend empty rec_users fast-skip',
      '{"data":{"rec_users":[]}}',
      null, undefined, 'https://edith.xiaohongshu.com/api/sns/v5/recommend/user/follow_recommend?x=1');
    test('search/notes missing model_type item not skipped',
      '{"data":{"items":[{"model_type":"note","id":1},{"id":2}]}}',
      out => out === '{"data":{"items":[{"model_type":"note","id":1}]}}',
      undefined, 'https://so.xiaohongshu.com/api/sns/v10/search/notes?keyword=abc');
    test('videofeed v3 unified (strips live/ad/order_cooperate/cooperate/illegal_info/note_statement)',
      '{"data":[{' + fields + ',"illegal_info":"x","note_statement":"y"},{"model_type":"live"},{"ad":{}},{"order_cooperate":1},{"note_attributes":["cooperate"]}]}',
      out => out === '{"data":[{' + fields + '}]}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v3/note/videofeed?x=1');
    test('search/notes unified (drops pgy/cooperate/goods + non-note)',
      '{"data":{"items":[{"model_type":"note","id":1,"note":{"note_attributes":["normal"]}},{"model_type":"note","note":{"note_attributes":["PGY"]}},{"model_type":"ads"}]}}',
      out => out === '{"data":{"items":[{"model_type":"note","id":1,"note":{"note_attributes":["normal"]}}]}}',
      undefined, 'https://so.xiaohongshu.com/api/sns/v10/search/notes?keyword=abc');
    test('note/widgets unified (strips ads jump_bar + comment_component at depth 1 & 2)',
      '{"data":{' + fields + ',"second_jump_bar":{"type":"ads"},"widget_list":[1],"pgy_comment_component":1,"sub":{"ads_comment_component":2,"keep":3},"ok":true}}',
      out => out === '{"data":{' + fields + ',"sub":{"keep":3},"ok":true}}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v2/note/widgets');
    test('follow_recommend unified (any rec_users cleared)',
      '{"data":{"rec_users":[{"id":1}]}}',
      out => out === '{"data":{}}',
      undefined, 'https://edith.xiaohongshu.com/api/sns/v5/recommend/user/follow_recommend?x=1');
    test('ui/config unified (sidebar whitelist + divider collapse)',
      '{"data":{"sideConfigPersonalPage":{"componentConfig":{"sidebar_config_order":{},"sidebar_config_promo":{},"sidebar_config_divider":{}},"hierarchy":{"structure":{"body":["sidebar_config_divider","sidebar_config_order","sidebar_config_divider","sidebar_config_promo","sidebar_config_divider","sidebar_config_wallet","sidebar_config_divider"]}}}}}',
      out => {
        const o = JSON.parse(out);
        const body = o.data.sideConfigPersonalPage.hierarchy.structure.body;
        return !('sidebar_config_promo' in o.data.sideConfigPersonalPage.componentConfig)
          && JSON.stringify(body) === JSON.stringify(['sidebar_config_order', 'sidebar_config_divider', 'sidebar_config_wallet']);
      },
      undefined, 'https://edith.xiaohongshu.com/api/sns/v1/system/service/ui/config?x=1');
  }

  if (name === 'jd') {
    test('getSplash', raw, cleaned, undefined, url.replace('startup', 'getSplash'));
    test('wareBusiness passthrough with \\u0026 & plain data string',
      '{"code":"0","data":"plain-token","wareInfo":{"skuId":1234567890123456789,"name":"a\\u0026b"}}',
      null, undefined, 'https://api.m.jd.com/client.action?functionId=wareBusiness');
    test('floors rewrite on non-splash functionId',
      '{"code":"0",' + fields + ',"floors":[{"mId":"bannerFloor"},{"mId":"normalFloor"}]}',
      out => out.includes(fields) && out.includes('"normalFloor"') && !out.includes('"bannerFloor"'),
      undefined, 'https://api.m.jd.com/client.action?functionId=personinfoBusiness');
    test('nested unsafe string does NOT poison outer rewrite',
      '{"code":"0",' + fields + ',"data":"{\\"bad\\":1e999}","floors":[{"mId":"bannerFloor"},{"mId":"keep"}]}',
      out => out.includes(fields) && out.includes('"keep"') && !out.includes('"bannerFloor"'),
      undefined, 'https://api.m.jd.com/client.action?functionId=personinfoBusiness');
    const encoded = Buffer.from(raw).toString('base64');
    const decode = s => Buffer.from(s, 'base64').toString();
    test('base64', encoded, out => cleaned(decode(out)));
    test('quoted base64', JSON.stringify(encoded), out => /^".*"$/.test(out) && cleaned(decode(out.slice(1, -1))));
    test('nested JSON', JSON.stringify({ data: raw }), out => out.includes(JSON.stringify(fields).slice(1, -1)) && out.includes('images\\":[]'));
  }
}

console.log(count - failed + '/' + count, 'cases across seven lossless scripts');
process.exitCode = failed ? 1 : 0;
