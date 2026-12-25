// 滴滴去广告候选脚本测试 harness（Node，无依赖）
// 用法：node didiAds.test.js
// 以 mock 的 $request / $response / $done 在 vm 沙箱中执行 didiAds.js，覆盖
// 5 个主端点 + /common/v5：广告响应（字段被删）、无广告响应（原样返回）、
// 空响应体、畸形 JSON（fail-open 返回原始响应）、缺失字段；并校验 Phase 4
// §3.2 的 Script 登记 pattern 是否覆盖 5 端点且排除 /common/v5。
// 约定：
//   - 「原样返回」指脚本以 $done({}) 透传（不带 body），即原始响应一字不改；
//   - 「字段被删」指 $done({ body }) 的解析结果符合预期删/留清单；
//   - 每次运行都断言 $done 恰好被调用一次（可靠结束）。
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SCRIPT_PATH = path.join(__dirname, 'didiAds.js');
const src = fs.readFileSync(SCRIPT_PATH, 'utf8');

let passed = 0;
let failed = 0;
const failures = [];

function check(name, cond, extra) {
  if (cond) {
    passed++;
  } else {
    failed++;
    failures.push(`${name}${extra ? ` — ${extra}` : ''}`);
    console.log(`FAIL: ${name}${extra ? ` — ${extra}` : ''}`);
  }
}

function deepEqual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

// 在沙箱中跑一次脚本，返回 $done 的全部调用参数数组。
function run(url, body) {
  const calls = [];
  const sandbox = {
    $request: { url },
    $response: { body },
    $done: arg => {
      calls.push(arg === undefined ? {} : arg);
    },
    console,
  };
  vm.createContext(sandbox);
  vm.runInContext(src, sandbox, { filename: 'didiAds.js' });
  return calls;
}

// 期望透传：$done 恰一次且不带 body。
function expectPassthrough(name, url, body) {
  const calls = run(url, body);
  check(`${name}：$done 恰一次`, calls.length === 1, `实际 ${calls.length} 次`);
  check(`${name}：透传（无 body）`, calls.length === 1 && !('body' in calls[0]), JSON.stringify(calls[0]));
}

// 期望改写：$done 恰一次且带 body，解析后由 assertFn 校验。
function expectRewrite(name, url, inputObj, assertFn) {
  const calls = run(url, JSON.stringify(inputObj));
  check(`${name}：$done 恰一次`, calls.length === 1, `实际 ${calls.length} 次`);
  if (calls.length !== 1 || !calls[0].body) {
    check(`${name}：返回改写后 body`, false, `实际 ${JSON.stringify(calls[0])}`);
    return;
  }
  let out;
  try {
    out = JSON.parse(calls[0].body);
  } catch (e) {
    check(`${name}：返回体为合法 JSON`, false, String(e));
    return;
  }
  assertFn(out);
}

// 期望改写后与输入解析结果一致（无广告响应：改写前后语义相同；
// 脚本以 $done({}) 透传或返回等价 body 均算通过，但此处要求返回等价 body
// 的情形不出现——无变化时脚本应透传，见 expectPassthrough）。
function expectNoChange(name, url, inputObj) {
  expectPassthrough(name, url, JSON.stringify(inputObj));
}

// ---------------------------------------------------------------------------
// 端点 URL
// ---------------------------------------------------------------------------
const U_ME = 'https://common.diditaxi.com.cn/common/v1/usercenter/me?x=1';
const U_CORE = 'https://conf.diditaxi.com.cn/homepage/v2/core';
const U_SCENE = 'https://api.udache.com/gulfstream/pre-sale/v1/other/pGetSceneList';
const U_INFO = 'https://conf.diditaxi.com.cn/ota/na/yuantu/infoList?foo=bar';
const U_TRIP = 'https://api.udache.com/gulfstream/passenger-center/v2/other/pInTripLayout';
const U_V5 = 'https://common.diditaxi.com.cn/common/v5';

// ---------------------------------------------------------------------------
// 1. 我的页 /common/v*/usercenter/me
// ---------------------------------------------------------------------------
const ME_AD = {
  code: 0,
  data: {
    cards: [
      { title: '天天领福利', tag: 'promo' },
      {
        title: '我的钱包', tag: 'wallet', card_type: 4,
        items: [{ title: '优惠券' }, { title: '我的银行卡' }, { title: '滴滴月卡' }],
        bottom_items: [
          { title: '省钱套餐' }, { title: '天天神券' }, { title: '出行里程' },
          { title: '滴滴月卡' }, { title: '加油优惠' },
        ],
      },
      // card_type 非 4 的钱包卡：items 照 filter，bottom_items 不动
      {
        title: '钱包2', tag: 'wallet', card_type: 2,
        items: [{ title: '优惠券' }, { title: '其他' }],
        bottom_items: [{ title: 'A' }, { title: 'B' }],
      },
      { title: '金融服务', tag: 'promo' },
      { title: '更多服务', tag: 'x' },
      { title: '企业服务', tag: 'x' },
      { title: '安全中心', tag: 'x' },
      { title: '行程', tag: 'trip' },
    ],
  },
};
expectRewrite('1a 我的页·广告响应', U_ME, ME_AD, out => {
  const titles = out.data.cards.map(c => c.title);
  check('1a 我的页·5 张营销卡已删', deepEqual(titles, ['我的钱包', '钱包2', '行程']), JSON.stringify(titles));
  const wallet = out.data.cards[0];
  check(
    '1a 我的页·钱包卡 items 只留优惠券',
    deepEqual(wallet.items.map(i => i.title), ['优惠券']),
    JSON.stringify(wallet.items)
  );
  check(
    '1a 我的页·bottom_items 留并集 3 项（回归 Phase 4 keep() bug：错版会清空）',
    deepEqual(wallet.bottom_items.map(i => i.title), ['省钱套餐', '天天神券', '出行里程']),
    JSON.stringify(wallet.bottom_items)
  );
  const wallet2 = out.data.cards[1];
  check(
    '1a 我的页·card_type 非 4 的钱包卡 bottom_items 不动',
    deepEqual(wallet2.bottom_items.map(i => i.title), ['A', 'B']),
    JSON.stringify(wallet2.bottom_items)
  );
  check(
    '1a 我的页·card_type 非 4 的钱包卡 items 仍 filter',
    deepEqual(wallet2.items.map(i => i.title), ['优惠券']),
    JSON.stringify(wallet2.items)
  );
});

const ME_CLEAN = {
  code: 0,
  data: {
    cards: [
      {
        title: '我的钱包', tag: 'wallet', card_type: 4,
        items: [{ title: '优惠券' }],
        bottom_items: [{ title: '省钱套餐' }],
      },
      { title: '行程', tag: 'trip' },
    ],
  },
};
expectNoChange('1b 我的页·无广告响应', U_ME, ME_CLEAN);
expectPassthrough('1c 我的页·缺失字段 data={}', U_ME, JSON.stringify({ code: 0, data: {} }));
expectPassthrough('1d 我的页·缺失字段 无 data', U_ME, JSON.stringify({ code: 0 }));
expectPassthrough('1e 我的页·缺失字段 cards=null', U_ME, JSON.stringify({ code: 0, data: { cards: null } }));

// ---------------------------------------------------------------------------
// 2. 首页核心 /homepage/v*/core
// ---------------------------------------------------------------------------
const CORE_AD = {
  data: {
    order_cards: {
      nav_list_card: {
        data: [
          { nav_id: 'dache_anycar' }, { nav_id: 'driverservice' }, { nav_id: 'bike' },
          { nav_id: 'carmate' }, { nav_id: 'ad_banner' }, { nav_id: 'promo' },
        ],
      },
    },
    disorder_cards: {
      bottom_nav_list: {
        data: [{ id: 'v6x_home' }, { id: 'home_page' }, { id: 'user_center' }, { id: 'ad_tab' }],
      },
    },
  },
};
expectRewrite('2a 首页核心·广告响应', U_CORE, CORE_AD, out => {
  const top = out.data.order_cards.nav_list_card.data.map(i => i.nav_id);
  check(
    '2a 首页核心·顶部导航留 3 项（carmate 按提案默认去掉，待定①）',
    deepEqual(top, ['dache_anycar', 'driverservice', 'bike']),
    JSON.stringify(top)
  );
  const bottom = out.data.disorder_cards.bottom_nav_list.data.map(i => i.id);
  check(
    '2a 首页核心·底部导航留 3 项',
    deepEqual(bottom, ['v6x_home', 'home_page', 'user_center']),
    JSON.stringify(bottom)
  );
});

const CORE_CLEAN = {
  data: {
    order_cards: { nav_list_card: { data: [{ nav_id: 'dache_anycar' }, { nav_id: 'driverservice' }, { nav_id: 'bike' }] } },
    disorder_cards: { bottom_nav_list: { data: [{ id: 'v6x_home' }, { id: 'home_page' }, { id: 'user_center' }] } },
  },
};
expectNoChange('2b 首页核心·无广告响应', U_CORE, CORE_CLEAN);
expectPassthrough('2c 首页核心·缺失字段 data={}', U_CORE, JSON.stringify({ data: {} }));
expectPassthrough('2d 首页核心·缺失字段 order_cards=null', U_CORE, JSON.stringify({ data: { order_cards: null } }));

// ---------------------------------------------------------------------------
// 3. 场景列表 pGetSceneList
// ---------------------------------------------------------------------------
const SCENE_AD = {
  data: {
    scene_list: [{ text: '优惠商城' }, { text: '打车' }, { text: '顺风车' }],
    show_data: [
      { scene_ids: ['scene_coupon_mall', 'scene_dache'] },
      { scene_ids: ['scene_shunfeng'] },
      {},
    ],
  },
};
expectRewrite('3a 场景列表·广告响应', U_SCENE, SCENE_AD, out => {
  check(
    '3a 场景列表·scene_list 去掉优惠商城',
    deepEqual(out.data.scene_list.map(i => i.text), ['打车', '顺风车']),
    JSON.stringify(out.data.scene_list)
  );
  check(
    '3a 场景列表·show_data[0].scene_ids 去掉 scene_coupon_mall',
    deepEqual(out.data.show_data[0].scene_ids, ['scene_dache']),
    JSON.stringify(out.data.show_data[0].scene_ids)
  );
  check(
    '3a 场景列表·show_data[1].scene_ids 不动',
    deepEqual(out.data.show_data[1].scene_ids, ['scene_shunfeng']),
    JSON.stringify(out.data.show_data[1].scene_ids)
  );
  check('3a 场景列表·无 scene_ids 的块不报错', deepEqual(out.data.show_data[2], {}), JSON.stringify(out.data.show_data[2]));
});

const SCENE_CLEAN = {
  data: {
    scene_list: [{ text: '打车' }],
    show_data: [{ scene_ids: ['scene_dache'] }],
  },
};
expectNoChange('3b 场景列表·无广告响应', U_SCENE, SCENE_CLEAN);
expectPassthrough('3c 场景列表·缺失字段 data={}', U_SCENE, JSON.stringify({ data: {} }));
expectPassthrough('3d 场景列表·缺失字段 show_data 块无 scene_ids', U_SCENE, JSON.stringify({ data: { show_data: [{}] } }));

// ---------------------------------------------------------------------------
// 4. 元图信息流 infoList
// ---------------------------------------------------------------------------
const INFO_AD = {
  data: {
    disorder_cards: {
      top_banner_card: {
        data: [{ T: 'yuentu_top_banner', title: 'ad' }, { T: 'normal', title: 'x' }],
      },
    },
  },
};
expectRewrite('4a 元图信息流·广告响应', U_INFO, INFO_AD, out => {
  const top = out.data.disorder_cards.top_banner_card.data;
  check(
    '4a 元图信息流·首个 yuentu_top_banner 已移除',
    deepEqual(top.map(t => t.T), ['normal']),
    JSON.stringify(top)
  );
});

const INFO_CLEAN = {
  data: {
    disorder_cards: {
      top_banner_card: { data: [{ T: 'normal_banner', title: 'x' }, { T: 'normal', title: 'y' }] },
    },
  },
};
expectNoChange('4b 元图信息流·无广告响应（首横幅非 yuentu_top_banner）', U_INFO, INFO_CLEAN);
expectPassthrough('4c 元图信息流·缺失字段 data={}', U_INFO, JSON.stringify({ data: {} }));
expectPassthrough(
  '4d 元图信息流·缺失字段 top_banner_card.data 为空数组',
  U_INFO,
  JSON.stringify({ data: { disorder_cards: { top_banner_card: { data: [] } } } })
);

// ---------------------------------------------------------------------------
// 5. 行程中布局 pInTripLayout
// ---------------------------------------------------------------------------
const TRIP_AD = {
  data: {
    order_components: [
      { name: 'passenger_common_casper' }, { name: 'trip_info' }, { name: 'safety' },
    ],
  },
};
expectRewrite('5a 行程中布局·广告响应', U_TRIP, TRIP_AD, out => {
  check(
    '5a 行程中布局·passenger_common_casper 已去掉',
    deepEqual(out.data.order_components.map(c => c.name), ['trip_info', 'safety']),
    JSON.stringify(out.data.order_components)
  );
});

const TRIP_CLEAN = {
  data: { order_components: [{ name: 'trip_info' }, { name: 'safety' }] },
};
expectNoChange('5b 行程中布局·无广告响应', U_TRIP, TRIP_CLEAN);
expectPassthrough('5c 行程中布局·缺失字段 data={}', U_TRIP, JSON.stringify({ data: {} }));

// ---------------------------------------------------------------------------
// 6. 微信小程序 /common/v5（仅 fmz200 有，DiDiClean 无；待定③）
// ---------------------------------------------------------------------------
const V5_AD = {
  data: {
    sections: [
      { sectionId: 'center_v2' }, { sectionId: 'head_v2' }, { sectionId: 'core_function' },
      { sectionId: 'ad_banner' }, { sectionId: 'promo' },
    ],
  },
};
expectRewrite('6a 小程序 v5·广告响应', U_V5, V5_AD, out => {
  check(
    '6a 小程序 v5·sections 只留 3 项',
    deepEqual(out.data.sections.map(s => s.sectionId), ['center_v2', 'head_v2', 'core_function']),
    JSON.stringify(out.data.sections)
  );
});

const V5_CLEAN = {
  data: {
    sections: [{ sectionId: 'center_v2' }, { sectionId: 'head_v2' }, { sectionId: 'core_function' }],
  },
};
expectNoChange('6b 小程序 v5·无广告响应', U_V5, V5_CLEAN);
expectPassthrough('6c 小程序 v5·缺失字段 sections=null', U_V5, JSON.stringify({ data: { sections: null } }));

// ---------------------------------------------------------------------------
// 7. 通用 fail-open：空响应体 / 畸形 JSON / 非对象 JSON
// ---------------------------------------------------------------------------
expectPassthrough('7a 空响应体', U_ME, '');
expectPassthrough('7b 畸形 JSON', U_ME, '{"code":0,');
expectPassthrough('7c 畸形 JSON（截断数组）', U_CORE, '{"data":{"cards":[');
expectPassthrough('7d 非对象 JSON（数字）', U_ME, '123');
expectPassthrough('7e 非对象 JSON（字符串）', U_ME, '"str"');
expectPassthrough('7f 非对象 JSON（null）', U_ME, 'null');
expectPassthrough('7g 非对象 JSON（数组）', U_ME, '[]');

// ---------------------------------------------------------------------------
// 8. Script 登记 pattern 校验（Phase 4 §3.2 原文，(?i) 为客户端正则写法，
//    此处去掉 (?i) 后以 JS 的 i 标志等价测试）
// ---------------------------------------------------------------------------
const PATTERN_SRC =
  '^https:\\/\\/(common\\.diditaxi\\.com\\.cn|conf\\.diditaxi\\.com\\.cn|api\\.udache\\.com)' +
  '(?::443)?\\/(common\\/v\\d+\\/usercenter\\/me|homepage\\/v\\d+\\/core|ota\\/na\\/yuantu\\/infoList|' +
  'gulfstream\\/(pre-sale\\/v1\\/other\\/pGetSceneList|passenger-center\\/v2\\/other\\/pInTripLayout))(?:\\/|\\?|$)';
const pattern = new RegExp(PATTERN_SRC, 'i');
const PATTERN_CASES = [
  ['8a pattern 覆盖我的页', 'https://common.diditaxi.com.cn/common/v1/usercenter/me', true],
  ['8b pattern 覆盖我的页（带端口 :443 与查询串）', 'https://common.diditaxi.com.cn:443/common/v2/usercenter/me?x=1', true],
  ['8c pattern 覆盖首页核心', 'https://conf.diditaxi.com.cn/homepage/v1/core', true],
  ['8d pattern 覆盖元图信息流', 'https://conf.diditaxi.com.cn/ota/na/yuantu/infoList?foo=bar', true],
  ['8e pattern 覆盖场景列表', 'https://api.udache.com/gulfstream/pre-sale/v1/other/pGetSceneList', true],
  ['8f pattern 覆盖行程中布局', 'https://api.udache.com/gulfstream/passenger-center/v2/other/pInTripLayout', true],
  ['8g pattern 不路由 /common/v5（待定③，须抓包确认宿主域名后另行追加）', 'https://common.diditaxi.com.cn/common/v5', false],
  ['8h pattern 不匹配无关端点', 'https://api.udache.com/gulfstream/porsche/v1/pSFCHomePage', false],
  ['8i pattern 不匹配路径前缀相近的 me2', 'https://common.diditaxi.com.cn/common/v1/usercenter/me2', false],
  ['8j pattern 不匹配其他主机', 'https://res.xiaojukeji.com/resapi/activity/mget', false],
];
for (const [name, url, expected] of PATTERN_CASES) {
  check(name, pattern.test(url) === expected, `url=${url} 期望 ${expected}`);
}

// ---------------------------------------------------------------------------
// 汇总
// ---------------------------------------------------------------------------
console.log(`\n通过 ${passed} / ${passed + failed}，失败 ${failed}`);
if (failures.length) {
  console.log('失败项：');
  for (const f of failures) console.log(`  - ${f}`);
}
process.exitCode = failed ? 1 : 0;
