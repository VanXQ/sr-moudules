// dualsubs.js — YouTube 双语字幕候选脚本（第七阶段，独立可选模块，P3）
// MIT License. 自写候选实现，仅参考 DualSubs 的公开机制思路，未复制其代码。
//
// 参考来源（只作思路参考，不照搬代码）：
//   - DualSubs/YouTube v1.6.0（Apache-2.0），https://github.com/DualSubs/YouTube
//     仓库头提交 037dce00e0082012df49f89840f9d64feaa4e38d9（2026-12-10 抓取时）；
//     其 srmodule（modules/DualSubs.YouTube.srmodule，v1.3.4）与 v1.6.0 发布说明
//     （2026-10-11）说明机制：拦截 /api/timedtext，Translate 模式由响应脚本
//     自行向 YouTube 的 tlang 端点取翻译轨再合并；翻译过慢会触发 YouTube
//     客户端“字幕加载失败”超时，故须超时 fail-open（Eugene-Prime 修复版
//     README 同样记录该失效模式；其 Shadowrocket 产物明确标注“未测试”）。
//   - DualSubs/Universal（Apache-2.0），https://github.com/DualSubs/Universal
//     仓库头提交 c30268c8c1b52ba2aa41907a7b6cb6dffbc36aca（2026-12-10 抓取时）。
//   - 现有模块 youtube.response.js 的 Pi() 已有单语字幕翻译（captionLang，
//     默认 off）：向 player 响应注入一条 baseUrl 带 &tlang= 的翻译轨并设为
//     默认轨——那是“单语替换”，不是双语；本脚本与之互斥使用（见下）。
//
// 机制（自研简化版，只处理 YouTube 自身翻译，不接任何第三方翻译 API）：
//   1. 拦截 YouTube App 的字幕请求 https://(www|m).youtube.com/api/timedtext
//      的响应（fmt=json3 的 JSON 轨）；
//   2. 用 $httpClient 向同一 youtube.com 域名再取一条 tlang=<目标语言> 的
//      翻译轨（YouTube 服务端自带翻译，无需 API Key、不走第三方）；
//   3. 按事件对齐合并：原文 + 换行 + 译文，写回同一条字幕轨返回给 App。
//   任何一步失败（无字幕、非 json3、解析失败、取翻译轨失败/超时/非 200、
//   响应过大）都 fail-open 原样透传，绝不阻塞字幕加载。
//
// 与现有 youtube.response.js 的关系（重要）：
//   - 本脚本只挂 timedtext 响应，不碰 /youtubei/v1/player，与
//     youtube.response.js（player 响应、后台播放逻辑已冻结）无同一响应
//     上的改写冲突；但两者在“选哪条轨”上互斥：若模块参数“字幕翻译语言”
//     不是 off，App 默认拉的是已带 tlang 的翻译轨，本脚本见 tlang 即透传，
//     双语不生效也不破坏——二者只能二选一启用。
//   - 本脚本不读、不写、不依赖 youtube.response.js 的任何状态。
//
// 部署形态（提案，未并入生产模块）：独立可选模块，不进常驻核心（任务书
// §8.6：在线字幕翻译类功能应作独立可选模块）。新增 MITM：
// www.youtube.com、m.youtube.com（现模块只 MITM youtubei.googleapis.com
// 与 *.googlevideo.com，未含 timedtext 所在域，须新增）。
//
// 安全边界：无 eval / new Function；无 $persistentStore / $notification；
// 不读 Cookie、Authorization 或任何 Token（只发同源 tlang 请求，且不带
// 自定义鉴权头——代价是 tlang 端点在无 Cookie 时更容易 529，见报告）；
// 不访问 youtube.com 之外的任何域名；不写任何持久化状态；$done 恰一次。
//
// 未验证项（须真机验证，见 Audit/phase7-dualsubs.md）：
//   - iOS YouTube App 的 timedtext 请求是否确为 fmt=json3（若为 XML 则本
//     脚本恒透传，须扩展 XML 合并分支）；
//   - Shadowrocket 响应脚本内 $httpClient + setTimeout 超时竞态是否如期
//     工作；$httpClient 的 timeout 选项在 SR 是否生效；
//   - tlang 端点在无 Cookie 下的 529 频率与实际合并显示效果。
;(function () {
  'use strict';

  var MAX_BODY_BYTES = 1024 * 1024; // 1 MiB：超限直接透传，不解析
  var DEFAULT_TIMEOUT_MS = 4000;
  var MIN_TIMEOUT_MS = 500;
  var MAX_TIMEOUT_MS = 15000;

  var finished = false;
  function done(result) {
    if (finished) return;
    finished = true;
    $done(result || {});
  }
  // 透传：不带 body 调用 $done，原始响应一字不改。
  function passthrough() { done({}); }

  try {
    var args = (typeof $argument === 'object' && $argument) || {};
    var targetLang = String(args.targetLang || args.TargetLang || 'off').trim();
    if (!targetLang || targetLang.toLowerCase() === 'off') { passthrough(); return; }
    var showOriginal = String(args.showOriginal == null ? 'true' : args.showOriginal).toLowerCase() !== 'false';
    var timeoutMs = parseInt(args.timeoutMs || args.TimeoutMs || DEFAULT_TIMEOUT_MS, 10);
    if (isNaN(timeoutMs)) timeoutMs = DEFAULT_TIMEOUT_MS;
    timeoutMs = Math.max(MIN_TIMEOUT_MS, Math.min(MAX_TIMEOUT_MS, timeoutMs));

    var url = ($request && $request.url) || '';
    if (!/^https:\/\/(www|m)\.youtube\.com\/api\/timedtext\?/.test(url)) { passthrough(); return; }

    var body = ($response && $response.body) || '';
    if (!body || body.length > MAX_BODY_BYTES) { passthrough(); return; }

    // 解析查询参数（不用 URL 类，保证旧 JS 运行时兼容）。
    function queryParam(name) {
      var m = url.match(new RegExp('[?&]' + name + '=([^&#]*)'));
      return m ? decodeURIComponent(m[1]) : null;
    }
    var videoId = queryParam('v');
    var srcLang = queryParam('lang');
    var fmt = queryParam('fmt');
    var tlang = queryParam('tlang');
    // 已是翻译轨：直接透传，避免重复翻译与自触发循环。
    if (tlang) { passthrough(); return; }
    if (!videoId || !srcLang) { passthrough(); return; }
    // 只处理 json3；XML（srv3 等）与其他格式恒透传。
    if (fmt && fmt !== 'json3') { passthrough(); return; }
    // 源语言与目标语言同一语种：无翻译可做。
    var base = function (l) { return String(l).split(/[-_]/)[0].toLowerCase(); };
    if (base(srcLang) === base(targetLang)) { passthrough(); return; }

    var original;
    try {
      original = JSON.parse(body);
    } catch (e) {
      passthrough(); return;
    }
    if (!original || !Array.isArray(original.events) || original.events.length === 0) {
      passthrough(); return;
    }

    // 取每条事件的纯文本（json3：segs[].utf8 拼接）。
    function eventText(ev) {
      if (!ev || !Array.isArray(ev.segs)) return '';
      var out = '';
      for (var i = 0; i < ev.segs.length; i++) {
        if (ev.segs[i] && typeof ev.segs[i].utf8 === 'string') out += ev.segs[i].utf8;
      }
      return out;
    }
    function hasText(ev) { return eventText(ev).replace(/\s+/g, '').length > 0; }
    // 至少一条事件含文本，否则无字幕可合并。
    var anyText = false;
    for (var k = 0; k < original.events.length; k++) {
      if (hasText(original.events[k])) { anyText = true; break; }
    }
    if (!anyText) { passthrough(); return; }

    // 构造翻译轨 URL：与原请求同源，只加 tlang（与 fmt 保持一致）。
    var sep = url.indexOf('?') === -1 ? '?' : '&';
    var transUrl = url + sep + 'tlang=' + encodeURIComponent(targetLang);
    if (!fmt) transUrl += '&fmt=json3';

    // 超时竞态：$httpClient 的 timeout 选项为主；setTimeout 为兜底
    //（若运行环境无 setTimeout，则只依赖前者与客户端自身的脚本超时）。
    var timer = null;
    if (typeof setTimeout === 'function') {
      timer = setTimeout(function () { passthrough(); }, timeoutMs);
    }

    $httpClient.get({ url: transUrl, timeout: timeoutMs / 1000 }, function (error, response, data) {
      if (timer !== null && typeof clearTimeout === 'function') clearTimeout(timer);
      if (finished) return;
      try {
        if (error || !response || response.status !== 200 || !data) { passthrough(); return; }
        var translated = (typeof data === 'string') ? JSON.parse(data) : data;
        if (!translated || !Array.isArray(translated.events)) { passthrough(); return; }
        var merged = mergeEvents(original.events, translated.events);
        if (!merged) { passthrough(); return; }
        var out = { events: merged };
        if (original.wireMagic) out.wireMagic = original.wireMagic;
        done({ body: JSON.stringify(out) });
      } catch (e) {
        passthrough();
      }
    });

    // 按事件对齐合并：长度一致时按下标；否则按 tStartMs 就近匹配
    //（容差 1000ms），未匹配的事件保留原文。返回 null 表示无法合并。
    function mergeEvents(origEvents, transEvents) {
      var transByStart = {};
      for (var j = 0; j < transEvents.length; j++) {
        var te = transEvents[j];
        if (te && typeof te.tStartMs === 'number') transByStart[te.tStartMs] = te;
      }
      var used = {};
      var result = [];
      for (var i = 0; i < origEvents.length; i++) {
        var oe = origEvents[i];
        var copy = {};
        for (var key in oe) { if (Object.prototype.hasOwnProperty.call(oe, key)) copy[key] = oe[key]; }
        if (!hasText(oe)) { result.push(copy); continue; }
        var match = null;
        if (i < transEvents.length && transEvents[i] && typeof transEvents[i].tStartMs === 'number'
            && typeof oe.tStartMs === 'number'
            && Math.abs(transEvents[i].tStartMs - oe.tStartMs) <= 1000) {
          match = transEvents[i];
        } else if (typeof oe.tStartMs === 'number') {
          var best = null, bestDiff = 1000;
          for (var t in transByStart) {
            if (used[t]) continue;
            var diff = Math.abs(Number(t) - oe.tStartMs);
            if (diff <= bestDiff) { bestDiff = diff; best = transByStart[t]; }
          }
          match = best;
        }
        if (match) {
          used[match.tStartMs] = true;
          var tText = eventText(match).replace(/\s+$/g, '');
          var oText = eventText(oe);
          var mergedText = showOriginal
            ? (oText + (tText ? '\n' + tText : ''))
            : (tText || oText);
          copy.segs = [{ utf8: mergedText }];
        }
        result.push(copy);
      }
      return result;
    }
  } catch (e) {
    passthrough();
  }
})();
