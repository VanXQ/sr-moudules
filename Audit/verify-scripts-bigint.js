// Run only the local files referenced by the candidate module. Never parse outputs as Numbers.
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
const moduleText = fs.readFileSync(path.join(root, 'Van-ADBlock.sgmodule'), 'utf8');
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
  function test(label, body, check, status = {status:200}, target = url, arg = '') {
    count++;
    const calls = [];
    try {
      script.runInNewContext({$request:{url:target}, $response:{body,...status}, $httpClient:{}, $argument:arg,
        $persistentStore:{read:()=>null,write:()=>true}, $done:r=>calls.push(r)}, {timeout:1000});
      if (calls.length !== 1 || !(check ? check(calls[0].body) : Object.keys(calls[0]).length === 0)) throw Error('output or done count');
    } catch (e) { console.error('FAIL', name, label, e.message); failed++; }
  }
  const cleaned = out => out.includes(fields) && out.includes(expected) && !(forbidden && out.includes(forbidden));
  test('rewrite', wrap(raw), cleaned);
  test('plain', wrap('{  ' + fields + ' }'));
  test('malformed', wrap(raw.slice(0,-1)));
  test('status', wrap(raw), null, {status:503});
  test('statusCode', wrap(raw), null, {statusCode:403});
  test('exception', wrap(raw), null, {status:{valueOf(){throw Error('status');}}});
  test('unsafe exponent', wrap('{"bad":1e999,'+ad+'}'));
  test('escaped collision', wrap('{"key":"\\u005f_SR_INT__0",' + fields + ',' + ad + '}'));
  test('invalid numeric key', wrap('{1234567890123456789:1,' + ad + '}'));
  test('unmatched', wrap(raw), null, undefined, 'https://example.org/');
  if (name === 'douyin-adblock') {
    test('retained feed item', '{"aweme_list":[{' + fields + '},{"is_ads":true}]}',
      out => out === '{"aweme_list":[{' + fields + '}]}');
  }
  if (name === 'xiaohongshu') {
    test('homefeed', '{"data":[{' + fields + '},{"ads_info":{"ad":true}}]}',
      out => out === '{"data":[{' + fields + '}]}', undefined, 'https://edith.xiaohongshu.com/api/sns/v6/homefeed');
  }
  if (name === 'pinduoduo') {
    const hubUrl = 'https://api.pinduoduo.com/api/alexa/homepage/hub?pdduid=1';
    const hubBody = '{' + fields + ',"result":{"bottom_tabs":[{"link":"index.html","title":"首页"},{"link":"pdd_live_tab_list.html","title":"多多视频"},{"link":"chat_list.html","title":"聊天"},{"link":"custom_biz.html","title":"自定义"}],"buffer_bottom_tabs":[{"link":"pdd_live_tab_list.html","title":"视频"},{"link":"personal.html","title":"个人中心"}]}}';
    test('hub blockVideo=true', hubBody,
      out => out.includes(fields) && !out.includes('pdd_live_tab_list') && !out.includes('多多视频')
        && out.includes('index.html') && out.includes('chat_list.html') && out.includes('custom_biz.html') && out.includes('personal.html'),
      undefined, hubUrl, 'blockVideo=true');
    test('hub blockVideo=false', hubBody, null, undefined, hubUrl, 'blockVideo=false');
    test('hub no video tab', '{' + fields + ',"result":{"bottom_tabs":[{"link":"index.html","title":"首页"}]}}',
      null, undefined, hubUrl, 'blockVideo=true');
  }
  if (name === 'jd') {
    test('getSplash', raw, cleaned, undefined, url.replace('startup','getSplash'));
    const encoded = Buffer.from(raw).toString('base64');
    const decode = s => Buffer.from(s,'base64').toString();
    test('base64', encoded, out=>cleaned(decode(out)));
    test('quoted base64', JSON.stringify(encoded), out=>/^".*"$/.test(out) && cleaned(decode(out.slice(1,-1))));
    test('nested JSON', JSON.stringify({data:raw}), out=>out.includes(JSON.stringify(fields).slice(1,-1)) && out.includes('images\\":[]'));
    const surfaceUrl = 'https://api.m.jd.com/client.action?functionId=readCustomSurfaceList';
    const surfaceBody = '{' + fields + ',"nodeMap":{"normal":{"navigationAll":[{"cutLabelName":"首页","functionId":"index"},{"cutLabelName":"逛","functionId":"find"},{"cutLabelName":"短视频","functionId":"video"},{"cutLabelName":"购物车","functionId":"cart"},{"cutLabelName":"自定义","functionId":"custom"}]}}}';
    test('surface blockVideo=true', surfaceBody,
      out => out.includes(fields) && !out.includes('"逛"') && !out.includes('"短视频"')
        && out.includes('"首页"') && out.includes('"购物车"') && out.includes('"自定义"'),
      undefined, surfaceUrl, 'blockVideo=true');
    test('surface blockVideo=false', surfaceBody, null, undefined, surfaceUrl, 'blockVideo=false');
    const navUrl = 'https://api.m.jd.com/client.action?functionId=navigation';
    const navBody = '{' + fields + ',"navigationconfig":[{"lableName":"首页","functionId":"index"},{"lableName":"逛","functionId":"find"},{"lableName":"我的","functionId":"home"}]}';
    test('navigation blockVideo=true', navBody,
      out => out.includes(fields) && !out.includes('"find"') && out.includes('"index"') && out.includes('"home"'),
      undefined, navUrl, 'blockVideo=true');
    test('navigation blockVideo=false', navBody, null, undefined, navUrl, 'blockVideo=false');
  }
}
console.log(count-failed+'/'+count, 'cases across seven scripts');
process.exitCode = failed ? 1 : 0;
