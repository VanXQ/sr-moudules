// @lossless:start
// Standalone Shadowrocket scripts cannot import a shared codec.
// Generated from src/lib/lossless.js by tools/build_repo.py — do not hand-edit.
const lossless = (() => {
  const prefix = "__SR_INT__";
  const maybeUnsafeNum = /(?:^|[{:,[\s])-?(?:\d{16}|(?:0|[1-9]\d*)(?:\.\d+)?[eE][+-]?\d{3})/;
  const escCheck = /\\u00(?:5f|53|52|49|4e|54)/i;
  function create() {
    const integers = [];
    let unsafe = false;
    function abort() {
      unsafe = true;
      throw new Error("unsafe JSON round trip");
    }
    function parse(raw) {
      if (!maybeUnsafeNum.test(raw)) {
        return JSON.parse(raw);
      }
      const len = raw.length;
      const parts = [];
      let last = 0;
      let i = 0;
      const hasEsc = raw.indexOf("\\u00") !== -1;
      const hasPrefix = raw.indexOf(prefix) !== -1;
      while (i < len) {
        const ch = raw.charCodeAt(i);
        if (ch === 34) {
          const start = i++;
          let esc = false;
          while (i < len) {
            const c = raw.charCodeAt(i++);
            if (c === 92) { esc = true; i++; }
            else if (c === 34) break;
          }
          if (hasPrefix) {
            const p = raw.indexOf(prefix, start);
            if (p !== -1 && p < i) abort();
          }
          if (esc && hasEsc) {
            const tok = raw.slice(start, i);
            if (escCheck.test(tok) && JSON.parse(tok).includes(prefix)) abort();
          }
        } else if (ch === 45 || (ch >= 48 && ch <= 57)) {
          const start = i++;
          let hasDotOrExp = false;
          while (i < len) {
            const c = raw.charCodeAt(i);
            if (c >= 48 && c <= 57) i++;
            else if (c === 46 || c === 101 || c === 69 || c === 43 || c === 45) { hasDotOrExp = true; i++; }
            else break;
          }
          if (i - start >= 16 || hasDotOrExp) {
            const token = raw.slice(start, i);
            const num = Number(token);
            if (!Number.isFinite(num)) abort();
            if (!hasDotOrExp && !Number.isSafeInteger(num)) {
              let next = i;
              while (next < len) {
                const w = raw.charCodeAt(next);
                if (w === 32 || w === 9 || w === 10 || w === 13) next++;
                else break;
              }
              if (next < len && raw.charCodeAt(next) === 58) abort();
              parts.push(raw.slice(last, start), '"' + prefix + (integers.push(token) - 1) + '"');
              last = i;
            }
          }
        } else {
          i++;
        }
      }
      if (last === 0) return JSON.parse(raw);
      parts.push(raw.slice(last));
      return JSON.parse(parts.join(""));
    }
    function stringify(value) {
      if (unsafe) abort();
      const json = JSON.stringify(value);
      if (!integers.length) return json;
      const output = json.replace(/"__SR_INT__(\d+)"/g, (_, idx) => integers[idx] || abort());
      if (output.includes(prefix)) abort();
      return output;
    }
    return { parse, stringify };
  }
  const def = create();
  return { parse: def.parse, stringify: def.stringify, create };
})();
// @lossless:end

/*
 * 小红书信息流、开屏、水印、组件与 UI 统一净化脚本 (Shadowrocket / Surge http-response)
 * 来源参考：RuCu6/Loon Scripts/xiaohongshu.js + 合并原 6 组高频重叠 jq 过滤逻辑（单轮无损 JSC 执行）
 */

(() => {
  const AD_ATTR_RE = /(?:goods|cooperate|pgy)/i;
  const COMMENT_AD_KEY_RE = /^(?:pgy|ads|cooperate)_comment_component$/;
  const HOMEFEED_KEY_HINT_RE = /"(?:live|ads_info"|is_ads"\s*:\s*true\b|card_icon"\s*:\s*(?!null\b|false\b|""|0(?![.0-9eE])|\{\s*\}|\[\s*\])|has_related_goods"\s*:\s*true\b|related_ques"\s*:\s*(?!null\b|false\b|""|0(?![.0-9eE])))/;
  const HOMEFEED_ATTR_HINT_RE = /pgy|cooperate|goods/i;
  const HOMEFEED_WORD_RE = /pgy|cooperate/i;
  const HOMEFEED_ATTR_GOODS_RE = /"note_attributes"\s*:\s*\[[^\]]*goods/i;
  const NON_EMPTY_REC_USERS_RE = /"rec_users"\s*:\s*\[\s*[^\s\]]/;
  const EMPTY_ITEMS_RE = /^"items"\s*:\s*(?:\[\s*\]|null\b)/;

  // 纯过滤路由（无缓存写入/无解锁改写）的无信号快通预检，跳过干净大包的 lossless.parse
  function canSkipParse(route, raw) {
    if (route === "homefeed") {
      if (raw.indexOf('"data"') === -1) return true;
      if (HOMEFEED_KEY_HINT_RE.test(raw)) return false;
      if (HOMEFEED_ATTR_HINT_RE.test(raw)) {
        if (HOMEFEED_WORD_RE.test(raw)) return false;
        if (raw.indexOf('"note_attributes"') !== -1 && HOMEFEED_ATTR_GOODS_RE.test(raw)) return false;
      }
      return true;
    }
    if (route === "followfeed_v4") {
      return raw.indexOf("recommend_user") === -1;
    }
    if (route === "follow_recommend") {
      return raw.indexOf('"rec_users"') === -1 || !NON_EMPTY_REC_USERS_RE.test(raw);
    }
    if (route === "search_notes") {
      const first = raw.indexOf('"items"');
      if (first === -1) return true;
      return first === raw.lastIndexOf('"items"') && EMPTY_ITEMS_RE.test(raw.slice(first));
    }
    return false;
  }
  const SIDEBAR_KEEP = new Set([
    "sidebar_config_cart",
    "sidebar_config_creator_center_profile",
    "sidebar_config_draft",
    "sidebar_config_download_profilepage",
    "sidebar_config_order",
    "sidebar_config_scan",
    "sidebar_config_setting",
    "sidebar_config_wallet",
  ]);
  const WIDGET_DELETE_KEYS = [
    "cooperate_binds",
    "generic",
    "note_next_step",
    "widget_list",
    "widget_summary",
    "widgets_nbb",
    "widgets_ncb",
    "widgets_ndb",
    "goods_card_comment_guide",
    "goods_comment_section_card",
  ];

  function isPlainObj(v) {
    return !!v && typeof v === "object" && !Array.isArray(v);
  }

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function hasAdAttr(attrs) {
    if (!Array.isArray(attrs)) return false;
    for (let i = 0; i < attrs.length; i++) {
      if (typeof attrs[i] === "string" && AD_ATTR_RE.test(attrs[i])) return true;
    }
    return false;
  }

  function isLiveModel(item) {
    if (!item || item.model_type === undefined || item.model_type === null) return false;
    return String(item.model_type).startsWith("live");
  }

  function pruneSidebarList(list) {
    const out = [];
    let sep = false;
    for (let i = 0; i < list.length; i++) {
      const x = list[i];
      if (SIDEBAR_KEEP.has(x)) {
        if (sep) out.push("sidebar_config_divider");
        out.push(x);
        sep = false;
      } else if (x === "sidebar_config_divider") {
        sep = out.length > 0;
      }
    }
    if (out.length === list.length && out.every((v, idx) => v === list[idx])) return null;
    return out;
  }

  function readCache(key) {
    try {
      const raw = $persistentStore.read(key);
      return raw ? lossless.create().parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  function writeCache(key, value) {
    try {
      $persistentStore.write(JSON.stringify(value), key);
    } catch (_) {}
  }

  function embeddedJSON(value) {
    try {
      return typeof value === "string" ? lossless.create().parse(value) : value;
    } catch (_) {
      return null;
    }
  }

  function hasContent(value) {
    if (!value) return false;
    return typeof value !== "object" || Object.keys(value).length > 0;
  }

  function unlockDownloadEntries(item) {
    let changed = false;
    if (Array.isArray(item?.share_info?.function_entries) && item.share_info.function_entries.length > 0) {
      const entries = item.share_info.function_entries;
      const idx = entries.findIndex((i) => i?.type === "video_download");
      if (idx > 0) {
        const entry = entries.splice(idx, 1)[0];
        entries.unshift(entry);
        changed = true;
      } else if (idx === -1) {
        entries.unshift({ type: "video_download" });
        changed = true;
      }
    }
    return changed;
  }

  function unlockFunctionSwitch(item) {
    let changed = false;
    if (Array.isArray(item?.function_switch)) {
      for (const sw of item.function_switch) {
        if (sw?.enable === false) {
          sw.enable = true;
          sw.reason = "";
          changed = true;
        }
      }
    }
    return changed;
  }

  function unlockMediaSaveConfig(item) {
    let changed = false;
    const cfg = item?.media_save_config;
    if (cfg && typeof cfg === "object") {
      if (cfg.disable_save !== false) { cfg.disable_save = false; changed = true; }
      if (cfg.disable_watermark !== true) { cfg.disable_watermark = true; changed = true; }
      if (cfg.disable_weibo_cover !== true) { cfg.disable_weibo_cover = true; changed = true; }
    }
    return changed;
  }

  function deduplicateLivePhotos(livePhotos) {
    const seen = new Set();
    return livePhotos.filter((item) => {
      if (!item || seen.has(item.videId)) return false;
      seen.add(item.videId);
      return true;
    });
  }

  try {
    const url = String($request.url || "").toLowerCase();
    const m = /^https:\/\/(?:edith|rec|so|www)\.xiaohongshu\.com(?::443)?(\/api\/sns\/[^?#]*)/.exec(url);
    if (!m || Number($response.status || $response.statusCode) !== 200
      || typeof $response.body !== "string" || !$response.body) return $done({});
    const path = m[1];

    // 快速路由匹配：6 组高频重叠接口支持任意 v\d+ 版本号，替代原高开销 jq 重复解析
    let route = null;
    if (/^\/api\/sns\/v\d+\/homefeed\/?$/.test(path)) route = "homefeed";
    else if (/^\/api\/sns\/v(\d+)\/note\/videofeed\/?$/.test(path)) route = "videofeed";
    else if (/^\/api\/sns\/v\d+\/search\/notes\/?$/.test(path)) route = "search_notes";
    else if (/^\/api\/sns\/v\d+\/note\/widgets\/?$/.test(path)) route = "widgets";
    else if (/^\/api\/sns\/v\d+\/recommend\/user\/follow_recommend\/?$/.test(path)) route = "follow_recommend";
    else if (/^\/api\/sns\/v\d+\/system\/service\/ui\/config\/?$/.test(path)) route = "ui_config";
    else if (path.startsWith("/api/sns/v1/interaction/comment/video/download")) route = "comment_video_dl";
    else if (path.startsWith("/api/sns/v1/note/imagefeed") || path.startsWith("/api/sns/v2/note/feed")) route = "imagefeed";
    else if (path.startsWith("/api/sns/v1/note/live_photo/save")) route = "live_photo_save";
    else if (path.startsWith("/api/sns/v1/system_service/config")) route = "sys_config";
    else if (path.startsWith("/api/sns/v2/system_service/splash_config")) route = "splash_config";
    else if (path.startsWith("/api/sns/v2/user/followings/followfeed")) route = "followfeed_v2";
    else if (path.startsWith("/api/sns/v4/followfeed")) route = "followfeed_v4";
    else if (path.startsWith("/api/sns/v5/note/comment/list")) route = "comment_list";
    else if (path.startsWith("/api/sns/v10/note/video/save")) route = "video_save";
    else return $done({});

    if (canSkipParse(route, $response.body)) return $done({});

    let obj = lossless.parse($response.body);
    if (!isPlainObj(obj) || obj.success === false) return $done({});
    let changed = false;

    if (route === "comment_video_dl") {
      const commitsCache = readCache("redBookCommentLivePhoto");
      if (Array.isArray(commitsCache?.livePhotos) && obj?.data?.video) {
        for (const item of commitsCache.livePhotos) {
          if (item?.videId === obj.data.video.video_id) {
            if (obj.data.video.video_url !== item.videoUrl) {
              obj.data.video.video_url = item.videoUrl;
              changed = true;
            }
            break;
          }
        }
      }
    } else if (route === "imagefeed") {
      const newDatas = [];
      if (Array.isArray(obj?.data?.[0]?.note_list) && obj.data[0].note_list.length > 0) {
        for (const item of obj.data[0].note_list) {
          if (unlockFunctionSwitch(item)) changed = true;
          if (unlockMediaSaveConfig(item)) changed = true;
          if (unlockDownloadEntries(item)) changed = true;
          if (Array.isArray(item?.images_list)) {
            for (const img of item.images_list) {
              if (img && hasOwn(img, "live_photo_file_id") && hasOwn(img, "live_photo")) {
                const masterUrl = img?.live_photo?.media?.stream?.h265?.[0]?.master_url;
                if (img.live_photo_file_id && img.live_photo?.media?.video_id && masterUrl) {
                  newDatas.push({
                    file_id: img.live_photo_file_id,
                    video_id: img.live_photo.media.video_id,
                    url: masterUrl,
                  });
                }
              }
            }
          }
        }
        if (newDatas.length > 0) writeCache("redBookLivePhoto", newDatas);
      }
    } else if (route === "live_photo_save") {
      const livePhoto = readCache("redBookLivePhoto");
      if (Array.isArray(obj?.data?.datas) && obj.data.datas.length > 0) {
        if (Array.isArray(livePhoto) && livePhoto.length > 0) {
          const byId = new Map();
          for (const b of livePhoto) {
            if (b?.file_id && typeof b.url === "string" && /^https?:\/\//.test(b.url)) {
              byId.set(b.file_id, b.url);
            }
          }
          for (const a of obj.data.datas) {
            if (a?.file_id && a?.url) {
              const rep = byId.get(a.file_id);
              if (rep && a.url !== rep) { a.url = rep; changed = true; }
            }
          }
        }
      } else if (Array.isArray(livePhoto) && livePhoto.length > 0) {
        obj = { code: 0, success: true, msg: "成功", data: { datas: livePhoto } };
        changed = true;
      }
    } else if (route === "ui_config") {
      if (hasContent(obj?.data?.sideConfigHomepage?.componentConfig?.sidebar_config_cny_2025)) {
        obj.data.sideConfigHomepage.componentConfig.sidebar_config_cny_2025 = {};
        changed = true;
      }
      if (hasContent(obj?.data?.sideConfigPersonalPage?.componentConfig?.sidebar_config_cny_2025)) {
        obj.data.sideConfigPersonalPage.componentConfig.sidebar_config_cny_2025 = {};
        changed = true;
      }
      // 合并原 ui/config jq 侧边栏白名单裁剪逻辑
      const personal = obj?.data?.sideConfigPersonalPage;
      if (isPlainObj(personal)) {
        if (isPlainObj(personal.componentConfig)) {
          for (const k of Object.keys(personal.componentConfig)) {
            if (!SIDEBAR_KEEP.has(k) && k !== "sidebar_config_divider") {
              delete personal.componentConfig[k];
              changed = true;
            }
          }
        }
        const struct = personal.hierarchy?.structure;
        if (isPlainObj(struct)) {
          if (Array.isArray(struct.body)) {
            const pruned = pruneSidebarList(struct.body);
            if (pruned) { struct.body = pruned; changed = true; }
          }
          if (Array.isArray(struct.footer)) {
            const pruned = pruneSidebarList(struct.footer);
            if (pruned) { struct.footer = pruned; changed = true; }
          }
        }
      }
    } else if (route === "sys_config") {
      if (isPlainObj(obj.data)) {
        for (const key of ["app_theme", "loading_img", "splash", "store"]) {
          if (hasOwn(obj.data, key)) { delete obj.data[key]; changed = true; }
        }
      }
    } else if (route === "widgets") {
      if (isPlainObj(obj.data)) {
        if (isPlainObj(obj.data.second_jump_bar) && obj.data.second_jump_bar.type === "ads") {
          delete obj.data.second_jump_bar;
          changed = true;
        }
        for (const key of WIDGET_DELETE_KEYS) {
          if (hasOwn(obj.data, key)) { delete obj.data[key]; changed = true; }
        }
        for (const k of Object.keys(obj.data)) {
          if (COMMENT_AD_KEY_RE.test(k)) {
            delete obj.data[k];
            changed = true;
          } else if (isPlainObj(obj.data[k])) {
            const sub = obj.data[k];
            for (const sk of Object.keys(sub)) {
              if (COMMENT_AD_KEY_RE.test(sk)) { delete sub[sk]; changed = true; }
            }
          }
        }
      }
    } else if (route === "splash_config") {
      if (Array.isArray(obj?.data?.ads_groups)) {
        for (const g of obj.data.ads_groups) {
          if (!isPlainObj(g)) continue;
          if (g.start_time !== 3818332800) { g.start_time = 3818332800; changed = true; }
          if (g.end_time !== 3818419199) { g.end_time = 3818419199; changed = true; }
          if (Array.isArray(g.ads)) {
            for (const ad of g.ads) {
              if (!isPlainObj(ad)) continue;
              if (ad.start_time !== 3818332800) { ad.start_time = 3818332800; changed = true; }
              if (ad.end_time !== 3818419199) { ad.end_time = 3818419199; changed = true; }
            }
          }
        }
      }
    } else if (route === "followfeed_v2") {
      if (Array.isArray(obj?.data?.items) && obj.data.items.length > 0) {
        const kept = obj.data.items.filter((i) => i?.recommend_reason === "friend_post");
        if (kept.length !== obj.data.items.length) { obj.data.items = kept; changed = true; }
      }
    } else if (route === "followfeed_v4") {
      if (Array.isArray(obj?.data?.items) && obj.data.items.length > 0) {
        const kept = obj.data.items.filter((i) => i?.recommend_reason !== "recommend_user");
        if (kept.length !== obj.data.items.length) { obj.data.items = kept; changed = true; }
      }
    } else if (route === "videofeed") {
      const isV4 = path.startsWith("/api/sns/v4/");
      const isV3 = path.startsWith("/api/sns/v3/");
      if (Array.isArray(obj.data) && obj.data.length > 0) {
        const modDatas = [];
        const newDatas = [];
        for (const item of obj.data) {
          if (!isPlainObj(item)) {
            if (!isV4) modDatas.push(item);
            else changed = true;
            continue;
          }
          if (isV3) {
            if (unlockMediaSaveConfig(item)) changed = true;
            if (unlockDownloadEntries(item)) changed = true;
          }
          if (isV4) {
            if (unlockFunctionSwitch(item)) changed = true;
          }
          // 统一过滤：直播、ad/order_cooperate、带货/合作/蒲公英属性，以及 v4 非 note 条目
          if (isLiveModel(item) || hasOwn(item, "ad") || hasOwn(item, "order_cooperate") || hasAdAttr(item.note_attributes)) {
            changed = true;
            continue;
          }
          if (isV4 && item.model_type !== "note") {
            changed = true;
            continue;
          }
          if (hasOwn(item, "illegal_info")) { delete item.illegal_info; changed = true; }
          if (hasOwn(item, "note_statement")) { delete item.note_statement; changed = true; }
          if (isV4) {
            const masterUrl = item?.video_info_v2?.media?.stream?.h265?.[0]?.master_url;
            if (item.id && masterUrl) newDatas.push({ id: item.id, url: masterUrl });
            if (unlockDownloadEntries(item)) changed = true;
          }
          modDatas.push(item);
        }
        if (modDatas.length !== obj.data.length) {
          obj.data = modDatas;
          changed = true;
        }
        if (isV4 && newDatas.length > 0) {
          writeCache("redBookVideoFeed", newDatas);
          const videoFeedUnlock = readCache("redBookVideoFeedUnlock");
          if (videoFeedUnlock?.gayhub === "rucu6") {
            writeCache("redBookVideoFeedUnlock", newDatas);
          }
        }
      }
    } else if (route === "comment_list") {
      const livePhotos = [];
      let noteId = "";
      if (Array.isArray(obj?.data?.comments) && obj.data.comments.length > 0) {
        noteId = obj.data.comments[0]?.note_id || "";
        const handleComment = (c) => {
          if (!isPlainObj(c)) return;
          if (c.comment_type === 3) { c.comment_type = 2; changed = true; }
          if (c.media_source_type === 1) { c.media_source_type = 0; changed = true; }
          if (Array.isArray(c.pictures)) {
            for (const pic of c.pictures) {
              if (pic?.video_id) {
                const picObj = embeddedJSON(pic.video_info);
                const masterUrl = picObj?.stream?.h265?.[0]?.master_url;
                if (masterUrl) livePhotos.push({ videId: pic.video_id, videoUrl: masterUrl });
              }
            }
          }
        };
        for (const comment of obj.data.comments) {
          handleComment(comment);
          if (Array.isArray(comment?.sub_comments)) {
            for (const sub of comment.sub_comments) handleComment(sub);
          }
        }
      }
      if (livePhotos.length > 0) {
        const commitsCache = readCache("redBookCommentLivePhoto");
        let commitsRsp;
        if (commitsCache && commitsCache.noteId === noteId && Array.isArray(commitsCache.livePhotos)) {
          commitsRsp = { noteId, livePhotos: deduplicateLivePhotos(commitsCache.livePhotos.concat(livePhotos)) };
        } else {
          commitsRsp = { noteId, livePhotos };
        }
        writeCache("redBookCommentLivePhoto", commitsRsp);
      }
    } else if (route === "follow_recommend") {
      if (isPlainObj(obj.data) && Array.isArray(obj.data.rec_users) && obj.data.rec_users.length > 0) {
        obj.data = {};
        changed = true;
      }
    } else if (route === "homefeed") {
      if (Array.isArray(obj.data) && obj.data.length > 0) {
        const newItems = [];
        for (const item of obj.data) {
          if (!isPlainObj(item)) { newItems.push(item); continue; }
          const trackId = item.recommend?.track_id;
          if (
            isLiveModel(item)
            || hasOwn(item, "ads_info")
            || item.is_ads === true
            || hasContent(item.card_icon)
            || item.has_related_goods === true
            || (typeof trackId === "string" && /pgy/i.test(trackId))
            || hasAdAttr(item.note_attributes)
          ) {
            changed = true;
            continue;
          }
          if (item.related_ques) { delete item.related_ques; changed = true; }
          newItems.push(item);
        }
        if (newItems.length !== obj.data.length) {
          obj.data = newItems;
          changed = true;
        }
      }
    } else if (route === "video_save") {
      const videoFeed = readCache("redBookVideoFeed");
      const videoFeedUnlock = readCache("redBookVideoFeedUnlock");
      if (obj?.data?.note_id && Array.isArray(videoFeed) && videoFeed.length > 0) {
        for (const item of videoFeed) {
          if (item?.id === obj.data.note_id && obj.data.download_url !== item.url) {
            obj.data.download_url = item.url;
            changed = true;
          }
        }
      }
      if (obj?.data?.note_id && Array.isArray(videoFeedUnlock) && videoFeedUnlock.length > 0) {
        if (obj.data.disable === true && obj.data.msg) {
          delete obj.data.disable;
          delete obj.data.msg;
          obj.data.download_url = "";
          obj.data.status = 2;
          changed = true;
          for (const item of videoFeedUnlock) {
            if (item?.id === obj.data.note_id) obj.data.download_url = item.url;
          }
        }
      }
      writeCache("redBookVideoFeedUnlock", { gayhub: "rucu6" });
    } else if (route === "search_notes") {
      if (Array.isArray(obj?.data?.items) && obj.data.items.length > 0) {
        const kept = obj.data.items.filter(
          (i) => isPlainObj(i) && i.model_type === "note" && !hasAdAttr(i.note?.note_attributes)
        );
        if (kept.length !== obj.data.items.length) {
          obj.data.items = kept;
          changed = true;
        }
      }
    }

    return $done(changed ? { body: lossless.stringify(obj) } : {});
  } catch (_) {
    return $done({});
  }
})();
