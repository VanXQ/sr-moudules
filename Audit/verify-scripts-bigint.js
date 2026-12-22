// Run only the local files referenced by the modular per-app switches. Never parse outputs as Numbers.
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
  function test(label, body, check, status = {status:200}, target = url) {
    count++;
    const calls = [];
    try {
      script.runInNewContext({$request:{url:target}, $response:{body,...status}, $httpClient:{},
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
    test('homefeed clean', '{"data":[{' + fields + ',"model_type":"note"}]}',
      null, undefined, 'https://edith.xiaohongshu.com/api/sns/v6/homefeed');
  }
  if (name === 'jd') {
    test('getSplash', raw, cleaned, undefined, url.replace('startup','getSplash'));
    test('wareBusiness passthrough', '{"code":"0","wareInfo":{"skuId":1234567890123456789,"name":"normal"}}',
      null, undefined, 'https://api.m.jd.com/client.action?functionId=wareBusiness');
    test('floors rewrite on non-splash functionId', '{"code":"0",' + fields + ',"floors":[{"mId":"bannerFloor"},{"mId":"normalFloor"}]}',
      out => out.includes(fields) && out.includes('"normalFloor"') && !out.includes('"bannerFloor"'),
      undefined, 'https://api.m.jd.com/client.action?functionId=personinfoBusiness');
    const encoded = Buffer.from(raw).toString('base64');
    const decode = s => Buffer.from(s,'base64').toString();
    test('base64', encoded, out=>cleaned(decode(out)));
    test('quoted base64', JSON.stringify(encoded), out=>/^".*"$/.test(out) && cleaned(decode(out.slice(1,-1))));
    test('nested JSON', JSON.stringify({data:raw}), out=>out.includes(JSON.stringify(fields).slice(1,-1)) && out.includes('images\\":[]'));
  }
}
console.log(count-failed+'/'+count, 'cases across seven scripts');
process.exitCode = failed ? 1 : 0;
