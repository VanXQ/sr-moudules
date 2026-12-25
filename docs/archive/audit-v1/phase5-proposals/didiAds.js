// 滴滴去广告（Phase 5 候选脚本，自研，MIT）
// SPDX-License-Identifier: MIT
// ============================================================================
// PROPOSAL — 提案文件，未并入模块，待 Van 拍板后方可落入 scripts/didi/didiAds.js。
// 行为依据：App 可观测响应结构（common.diditaxi.com.cn / conf.diditaxi.com.cn /
// api.udache.com），对照 DiDiClean 5 条 http-response-jq 与 fmz200 同源 JS 的公开
// 行为描述独立编写，不复制任一来源的代码文本（DiDiClean 无许可证且作者禁转，
// fmz200 为 GPL-3.0；两者均仅作行为参考）。
// 替代 DiDiClean 的 5 条 http-response-jq：Body Rewrite / JQ 在 Shadowrocket 下
// 无官方确认，仓库一律用 JS 做 JSON 改写（见 research/compat.md §5.6.3）。
// Fail-open：空响应体、畸形 JSON、非对象 JSON、缺失字段一律原样放行（$done({})）。
// 本文件以 IIFE 包裹，return $done(...) 可靠结束（仓库既有写法，见
// scripts/xiaohongshu.js / scripts/douyin-adblock.js）。
// 与 Phase 4 草案（Audit/phase4-didi-rewrite.md §3.1）的两处改动：
//   ① 修正 bottom_items 过滤 bug：草案的 keep() 按元素整体比对字符串，对对象
//      数组恒为 false，会清空全部 bottom_items；此处改为按 .title 比对。
//   ② $done({}) 后一律 return：草案的空体/解析失败分支调 $done 后继续执行，
//      解析失败时 obj 为 undefined，后续 obj.data 会抛 TypeError。
// 未定项标记：待定①（顶部导航 carmate）、待定②（钱包卡 bottom_items 清单）、
// 待定③（/common/v5 小程序过滤），见 Audit/phase5-didi-proposal.md。
// ============================================================================
(() => {
  const url = $request.url || '';
  if (!$response.body) return $done({});
  let obj;
  try {
    obj = JSON.parse($response.body);
  } catch (_) {
    return $done({});
  }
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return $done({});
  const d = obj.data || {};
  const before = JSON.stringify(obj);

  // 我的页：去掉营销卡片，钱包卡只留券类入口
  if (/\/common\/v\d+\/usercenter\/me/.test(url)) {
    const dropCards = ['天天领福利', '金融服务', '更多服务', '企业服务', '安全中心'];
    if (Array.isArray(d.cards)) {
      d.cards = d.cards.filter(c => c && !dropCards.includes(c.title));
      d.cards.forEach(c => {
        if (!c || c.tag !== 'wallet') return;
        if (Array.isArray(c.items)) c.items = c.items.filter(i => i && i.title === '优惠券');
        // 待定②：fmz200「省钱套餐＋天天神券」与 DiDiClean「省钱套餐＋出行里程」的并集 3 项。
        // 若 Van 拍板收紧，改这一行数组即可。
        if (c.card_type === 4 && Array.isArray(c.bottom_items)) {
          c.bottom_items = c.bottom_items.filter(
            i => i && ['省钱套餐', '天天神券', '出行里程'].includes(i.title)
          );
        }
      });
    }
  }

  // 首页核心：顶部导航与底部导航只留行程相关入口
  if (/\/homepage\/v\d+\/core/.test(url)) {
    // 待定①：fmz200 留 3 项，DiDiClean 留 4 项（含 carmate 车主服务入口）。
    // 本提案默认 3 项（Van 为乘客身份）；若 Van 要车主入口，把 'carmate' 加回数组即可。
    const nav = d.order_cards?.nav_list_card?.data;
    if (Array.isArray(nav)) {
      d.order_cards.nav_list_card.data = nav.filter(
        i => i && ['dache_anycar', 'driverservice', 'bike'].includes(i.nav_id)
      );
    }
    const bottom = d.disorder_cards?.bottom_nav_list?.data;
    if (Array.isArray(bottom)) {
      d.disorder_cards.bottom_nav_list.data = bottom.filter(
        i => i && ['v6x_home', 'home_page', 'user_center'].includes(i.id)
      );
    }
  }

  // 场景列表：去掉优惠商城
  if (url.includes('/gulfstream/pre-sale/v1/other/pGetSceneList')) {
    if (Array.isArray(d.scene_list)) {
      d.scene_list = d.scene_list.filter(i => i && i.text !== '优惠商城');
    }
    if (Array.isArray(d.show_data)) {
      d.show_data.forEach(b => {
        if (b && Array.isArray(b.scene_ids)) {
          b.scene_ids = b.scene_ids.filter(id => id !== 'scene_coupon_mall');
        }
      });
    }
  }

  // 元图信息流：去掉顶部横幅
  if (/\/ota\/na\/yuantu\/infoList/.test(url)) {
    const top = d.disorder_cards?.top_banner_card?.data;
    if (Array.isArray(top) && top[0]?.T === 'yuentu_top_banner') top.splice(0, 1);
  }

  // 行程中布局：去掉常驻推广组件
  if (url.includes('/gulfstream/passenger-center/v2/other/pInTripLayout')) {
    if (Array.isArray(d.order_components)) {
      d.order_components = d.order_components.filter(c => c && c.name !== 'passenger_common_casper');
    }
  }

  // 微信小程序：只留核心功能区（待定③：仅 fmz200 有此变换，DiDiClean 无；
  // 宿主域名待抓包确认，Script 登记 pattern 暂不路由 /common/v5，本块目前休眠）
  if (url.includes('/common/v5')) {
    if (Array.isArray(d.sections)) {
      d.sections = d.sections.filter(
        s => s && ['center_v2', 'head_v2', 'core_function'].includes(s.sectionId)
      );
    }
  }

  const after = JSON.stringify(obj);
  return $done(after === before ? {} : { body: after });
})();
