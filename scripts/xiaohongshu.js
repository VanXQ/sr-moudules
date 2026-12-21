// Standalone Shadowrocket scripts cannot import a shared codec.
// Consume whole strings (including escapes) before considering numeric tokens.
// A reserved marker in decoded input, even via Unicode escapes, aborts the rewrite.
const lossless = (() => {
  const prefix = "__SR_INT__";
  const integers = [];
  let unsafe = false;
  function abort() {
    unsafe = true;
    throw new Error("unsafe JSON round trip");
  }
  function parse(raw) {
    if (!/\d{16}|[eE][+-]?\d{3}/.test(raw) && !raw.includes(prefix) && !/\\u00/i.test(raw)) {
      return JSON.parse(raw);
    }
    const tokens = /"(?:[^"\\]|\\.)*"|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    const protectedText = raw.replace(tokens, (token, offset) => {
      if (token[0] === '"') {
        if (token.includes(prefix) || (/\\u00/i.test(token) && JSON.parse(token).includes(prefix))) abort();
        return token;
      }
      if (!Number.isFinite(Number(token))) abort();
      if (/[.eE]/.test(token) || Number.isSafeInteger(Number(token))) return token;
      // A bare numeric object key must never become valid JSON after quoting.
      let next = offset + token.length;
      while (next < raw.length && (raw[next] === " " || raw[next] === "\t" || raw[next] === "\n" || raw[next] === "\r")) next++;
      if (raw[next] === ":") abort();
      return '"' + prefix + (integers.push(token) - 1) + '"';
    });
    return JSON.parse(protectedText);
  }
  function stringify(value) {
    if (unsafe) abort();
    const json = JSON.stringify(value);
    if (!integers.length) return json;
    const output = json.replace(/"__SR_INT__(\d+)"/g, (_, i) => integers[i] || abort());
    if (output.includes(prefix)) abort();
    return output;
  }
  return { parse, stringify };
})();

/*
引用地址 https://raw.githubusercontent.com/RuCu6/Loon/main/Scripts/xiaohongshu.js
*/
// 2026-02-14 15:00

(() => {
  try {
    const url = String($request.url || "").toLowerCase();
    if (!/^https:\/\/(?:edith|rec|so|www)\.xiaohongshu\.com(?::443)?\//.test(url)
      || Number($response.status || $response.statusCode) !== 200 || typeof $response.body !== "string" || !$response.body) return $done({});
    const knownRoutes = [
      "/v1/interaction/comment/video/download",
      "/v1/note/imagefeed",
      "/v2/note/feed",
      "/v1/note/live_photo/save",
      "/v1/system/service/ui/config",
      "/v1/system_service/config",
      "/v2/note/widgets",
      "/v2/system_service/splash_config",
      "/v2/user/followings/followfeed",
      "/v3/note/videofeed",
      "/v4/followfeed",
      "/v4/note/videofeed",
      "/v5/note/comment/list",
      "/v5/recommend/user/follow_recommend",
      "/v6/homefeed",
      "/v10/note/video/save",
      "/v10/search/notes",
    ];
    if (!knownRoutes.some((route) => url.includes(route))) return $done({});
    let obj = lossless.parse($response.body);
    if (!obj || typeof obj !== "object" || Array.isArray(obj) || obj.success === false) return $done({});
    let changed = false;
    function readCache(key) {
      try { return lossless.parse($persistentStore.read(key) || "null"); } catch (_) { return null; }
    }
    function embeddedJSON(value) {
      try { return typeof value === "string" ? lossless.parse(value) : value; } catch (_) { return null; }
    }
    function hasContent(value) {
      if (!value) return false;
      return typeof value !== "object" || Object.keys(value).length > 0;
    }

    if (url.includes("/v1/interaction/comment/video/download")) {
      // 评论区实况照片保存请求
      let commitsCache = readCache("redBookCommentLivePhoto"); // 读取持久化存储
      if (commitsCache) {
        let commitsRsp = commitsCache;
        if (commitsRsp?.livePhotos?.length > 0 && obj?.data?.video) {
          for (const item of commitsRsp.livePhotos) {
            if (item?.videId === obj?.data?.video?.video_id) {
              if (obj.data.video.video_url !== item.videoUrl) {
                obj.data.video.video_url = item.videoUrl;
                changed = true;
              }
              break;
            }
          }
        }
      }
    } else if (url.includes("/v1/note/imagefeed") || url.includes("/v2/note/feed")) {
      // 信息流 图片
      let newDatas = [];
      if (obj?.data?.[0]?.note_list?.length > 0) {
        for (let item of obj.data[0].note_list) {
          if (Array.isArray(item?.function_switch)) {
            // 新的保存按钮配置
            for (let i of item.function_switch) {
              if (i?.enable === false) {
                i.enable = true;
                i.reason = "";
                changed = true;
              }
            }
          }
          if (item?.media_save_config) {
            // 水印开关
            if (item.media_save_config.disable_save !== false) { item.media_save_config.disable_save = false; changed = true; }
            if (item.media_save_config.disable_watermark !== true) { item.media_save_config.disable_watermark = true; changed = true; }
            if (item.media_save_config.disable_weibo_cover !== true) { item.media_save_config.disable_weibo_cover = true; changed = true; }
          }
          if (Array.isArray(item?.share_info?.function_entries) && item.share_info.function_entries.length > 0) {
            // 视频下载限制
            const additem = { type: "video_download" };
            // 检查是否存在 video_download 并获取其索引
            let videoDownloadIndex = item.share_info.function_entries.findIndex((i) => i?.type === "video_download");
            if (videoDownloadIndex > 0) {
              // 如果存在且不在首位，将其移动到数组的第一个位置
              let videoDownloadEntry = item.share_info.function_entries.splice(videoDownloadIndex, 1)[0];
              item.share_info.function_entries.splice(0, 0, videoDownloadEntry);
              changed = true;
            } else if (videoDownloadIndex === -1) {
              // 如果不存在，在数组开头添加一个新的 video_download 对象
              item.share_info.function_entries.splice(0, 0, additem);
              changed = true;
            }
          }
          if (item?.images_list?.length > 0) {
            for (let i of item.images_list) {
              if (i.hasOwnProperty("live_photo_file_id") && i.hasOwnProperty("live_photo")) {
                if (
                  i?.live_photo_file_id &&
                  i?.live_photo?.media?.video_id &&
                  i?.live_photo?.media?.stream?.h265?.[0]?.master_url
                ) {
                  let myData = {
                    file_id: i.live_photo_file_id,
                    video_id: i.live_photo.media.video_id,
                    url: i.live_photo.media.stream.h265[0].master_url
                  };
                  newDatas.push(myData);
                }
              }
            }
          }
        }
        if (newDatas.length > 0) {
          // 批量写入一次持久化存储，避免循环内高频落盘
          $persistentStore.write(lossless.stringify(newDatas), "redBookLivePhoto");
        }
      }
    } else if (url.includes("/v1/note/live_photo/save")) {
      // 实况照片保存请求
      let livePhoto = readCache("redBookLivePhoto"); // 读取持久化存储
      if (obj?.data?.datas?.length > 0) {
        // 原始数据没问题 交换url数据
        if (livePhoto?.length > 0) {
          obj.data.datas.forEach((itemA) => {
            livePhoto.forEach((itemB) => {
              if (itemB?.file_id === itemA?.file_id && itemA?.url &&
                typeof itemB?.url === "string" && /^https?:\/\//.test(itemB.url) && itemA.url !== itemB.url) {
                // CDN signatures belong to the complete URL. Keeping the old
                // query after a signed replacement produces two '?' and a 403.
                itemA.url = itemB.url;
                changed = true;
              }
            });
          });
        }
      } else if (Array.isArray(livePhoto) && livePhoto.length) {
        // 仅在缓存中确有资源时补全保存响应
        obj = { code: 0, success: true, msg: "成功", data: { datas: livePhoto } };
        changed = true;
      }
    } else if (url.includes("/v1/system/service/ui/config")) {
      // 整体 ui 配置
      if (hasContent(obj?.data?.sideConfigHomepage?.componentConfig?.sidebar_config_cny_2025)) {
        obj.data.sideConfigHomepage.componentConfig.sidebar_config_cny_2025 = {};
        changed = true;
      }
      if (hasContent(obj?.data?.sideConfigPersonalPage?.componentConfig?.sidebar_config_cny_2025)) {
        obj.data.sideConfigPersonalPage.componentConfig.sidebar_config_cny_2025 = {};
        changed = true;
      }
    } else if (url.includes("/v1/system_service/config")) {
      // 整体配置
      const item = ["app_theme", "loading_img", "splash", "store"];
      if (obj?.data && typeof obj.data === "object") {
        for (let i of item) {
          if (Object.prototype.hasOwnProperty.call(obj.data, i)) {
            delete obj.data[i];
            changed = true;
          }
        }
      }
    } else if (url.includes("/v2/note/widgets")) {
      // 详情页小部件
      const item = ["cooperate_binds", "generic", "note_next_step", "widget_list", "widgets_nbb", "widgets_ncb", "widgets_ndb"];
      // cooperate_binds合作品牌 note_next_step活动 widget_list猜你想搜 widgets_nbb相关搜索
      if (obj?.data && typeof obj.data === "object") {
        for (let i of item) {
          if (Object.prototype.hasOwnProperty.call(obj.data, i)) {
            delete obj.data[i];
            changed = true;
          }
        }
      }
    } else if (url.includes("/v2/system_service/splash_config")) {
      // 开屏广告
      if (Array.isArray(obj?.data?.ads_groups)) {
        for (let i of obj.data.ads_groups) {
          if (!i || typeof i !== "object" || Array.isArray(i)) continue;
          if (i.start_time !== 3818332800) { i.start_time = 3818332800; changed = true; } // Unix 时间戳 2090-12-31 00:00:00
          if (i.end_time !== 3818419199) { i.end_time = 3818419199; changed = true; } // Unix 时间戳 2090-12-31 23:59:59
          if (Array.isArray(i.ads)) {
            for (let ii of i.ads) {
              if (!ii || typeof ii !== "object" || Array.isArray(ii)) continue;
              if (ii.start_time !== 3818332800) { ii.start_time = 3818332800; changed = true; } // Unix 时间戳 2090-12-31 00:00:00
              if (ii.end_time !== 3818419199) { ii.end_time = 3818419199; changed = true; } // Unix 时间戳 2090-12-31 23:59:59
            }
          }
        }
      }
    } else if (url.includes("/v2/user/followings/followfeed")) {
      // 关注页信息流 可能感兴趣的人
      if (obj?.data?.items?.length > 0) {
        // 白名单
        const kept = obj.data.items.filter((i) => i?.recommend_reason === "friend_post");
        if (kept.length !== obj.data.items.length) {
          obj.data.items = kept;
          changed = true;
        }
      }
    } else if (url.includes("/v3/note/videofeed")) {
      // 信息流 视频
      if (obj?.data?.length > 0) {
        for (let item of obj.data) {
          if (item?.media_save_config) {
            // 水印开关
            if (item.media_save_config.disable_save !== false) { item.media_save_config.disable_save = false; changed = true; }
            if (item.media_save_config.disable_watermark !== true) { item.media_save_config.disable_watermark = true; changed = true; }
            if (item.media_save_config.disable_weibo_cover !== true) { item.media_save_config.disable_weibo_cover = true; changed = true; }
          }
          if (Array.isArray(item?.share_info?.function_entries) && item.share_info.function_entries.length > 0) {
            // 视频下载限制
            const additem = { type: "video_download" };
            // 检查是否存在 video_download 并获取其索引
            let videoDownloadIndex = item.share_info.function_entries.findIndex((i) => i?.type === "video_download");
            if (videoDownloadIndex > 0) {
              // 如果存在且不在首位，将其移动到数组的第一个位置
              let videoDownloadEntry = item.share_info.function_entries.splice(videoDownloadIndex, 1)[0];
              item.share_info.function_entries.splice(0, 0, videoDownloadEntry);
              changed = true;
            } else if (videoDownloadIndex === -1) {
              // 如果不存在，在数组开头添加一个新的 video_download 对象
              item.share_info.function_entries.splice(0, 0, additem);
              changed = true;
            }
          }
        }
      }
    } else if (url.includes("/v4/followfeed")) {
      // 关注列表
      if (obj?.data?.items?.length > 0) {
        // recommend_user可能感兴趣的人
        const kept = obj.data.items.filter((i) => !["recommend_user"].includes(i?.recommend_reason));
        if (kept.length !== obj.data.items.length) {
          obj.data.items = kept;
          changed = true;
        }
      }
    } else if (url.includes("/v4/note/videofeed")) {
      // 信息流 视频
      let modDatas = [];
      let newDatas = [];
      let unlockDatas = [];
      if (obj?.data?.length > 0) {
        for (let item of obj.data) {
          if (Array.isArray(item?.function_switch)) {
            // 新的保存按钮配置
            for (let i of item.function_switch) {
              if (i?.enable === false) {
                i.enable = true;
                i.reason = "";
                changed = true;
              }
            }
          }
          if (item?.model_type === "note") {
            if (item?.id && item?.video_info_v2?.media?.stream?.h265?.[0]?.master_url) {
              let myData = {
                id: item.id,
                url: item.video_info_v2.media.stream.h265[0].master_url
              };
              newDatas.push(myData);
            }
            if (Array.isArray(item?.share_info?.function_entries) && item.share_info.function_entries.length > 0) {
              // 视频下载限制
              const additem = { type: "video_download" };
              // 检查是否存在 video_download 并获取其索引
              let videoDownloadIndex = item.share_info.function_entries.findIndex((i) => i?.type === "video_download");
              if (videoDownloadIndex > 0) {
                // 如果存在且不在首位，将其移动到数组的第一个位置
                let videoDownloadEntry = item.share_info.function_entries.splice(videoDownloadIndex, 1)[0];
                item.share_info.function_entries.splice(0, 0, videoDownloadEntry);
                changed = true;
              } else if (videoDownloadIndex === -1) {
                // 如果不存在，在数组开头添加一个新的 video_download 对象
                item.share_info.function_entries.splice(0, 0, additem);
                changed = true;
              }
            }
            if (hasContent(item.ad)) {
              changed = true;
              continue;
            } else {
              modDatas.push(item);
            }
          } else {
            changed = true;
            continue;
          }
        }
        if (modDatas.length !== obj.data.length) {
          obj.data = modDatas;
          changed = true;
        }
        if (newDatas.length > 0) {
          $persistentStore.write(lossless.stringify(newDatas), "redBookVideoFeed"); // 普通视频 写入持久化存储
        }
      }
      let videoFeedUnlock = readCache("redBookVideoFeedUnlock"); // 禁止保存的视频 读取持久化存储
      if (videoFeedUnlock?.gayhub === "rucu6") {
        if (obj?.data?.length > 0) {
          for (let item of obj.data) {
            if (item?.id && item?.video_info_v2?.media?.stream?.h265?.[0]?.master_url) {
              let myData = {
                id: item.id,
                url: item.video_info_v2.media.stream.h265[0].master_url
              };
              unlockDatas.push(myData);
            }
          }
        }
        if (unlockDatas.length > 0) {
          $persistentStore.write(lossless.stringify(unlockDatas), "redBookVideoFeedUnlock"); // 禁止保存的视频 写入持久化存储
        }
      }
    } else if (url.includes("/v5/note/comment/list")) {
      // 处理评论区实况照片；保留正常评论字段。
      let livePhotos = [];
      let note_id = "";
      if (obj?.data?.comments?.length > 0) {
        note_id = obj.data.comments[0].note_id;
        for (const comment of obj.data.comments) {
          // comment_type: 0-文字，2-图片/live，3-表情包
          if (comment?.comment_type === 3) {
            comment.comment_type = 2;
            changed = true;
          }
          if (comment?.media_source_type === 1) {
            comment.media_source_type = 0;
            changed = true;
          }
          if (comment?.pictures?.length > 0) {
            for (const picture of comment.pictures) {
              if (picture?.video_id) {
                const picObj = embeddedJSON(picture.video_info);
                if (picObj?.stream?.h265?.[0]?.master_url) {
                  const videoData = {
                    videId: picture.video_id,
                    videoUrl: picObj.stream.h265[0].master_url
                  };
                  livePhotos.push(videoData);
                }
              }
            }
          }
          if (comment?.sub_comments?.length > 0) {
            for (const sub_comment of comment.sub_comments) {
              if (sub_comment?.comment_type === 3) {
                sub_comment.comment_type = 2;
                changed = true;
              }
              if (sub_comment?.media_source_type === 1) {
                sub_comment.media_source_type = 0;
                changed = true;
              }
              if (sub_comment?.pictures?.length > 0) {
                for (const picture of sub_comment.pictures) {
                  if (picture?.video_id) {
                    const picObj = embeddedJSON(picture.video_info);
                    if (picObj?.stream?.h265?.[0]?.master_url) {
                      const videoData = {
                        videId: picture.video_id,
                        videoUrl: picObj.stream.h265[0].master_url
                      };
                      livePhotos.push(videoData);
                    }
                  }
                }
              }
            }
          }
        }
      }
      if (livePhotos?.length > 0) {
        let commitsRsp;
        let commitsCache = readCache("redBookCommentLivePhoto"); // 读取持久化存储
        if (!commitsCache) {
          commitsRsp = { noteId: note_id, livePhotos: livePhotos };
        } else {
          commitsRsp = commitsCache;
          if (commitsRsp?.noteId === note_id) {
            commitsRsp.livePhotos = deduplicateLivePhotos(commitsRsp.livePhotos.concat(livePhotos));
          } else {
            commitsRsp = { noteId: note_id, livePhotos: livePhotos };
          }
        }
        $persistentStore.write(lossless.stringify(commitsRsp), "redBookCommentLivePhoto"); // 评论区实况照片 写入持久化存储
      }
    } else if (url.includes("/v5/recommend/user/follow_recommend")) {
      // 用户详情页 你可能感兴趣的人
      if (obj?.data?.title === "你可能感兴趣的人" && obj?.data?.rec_users?.length > 0) {
        obj.data = {};
        changed = true;
      }
    } else if (url.includes("/v6/homefeed")) {
      if (Array.isArray(obj?.data) && obj.data.length > 0) {
        // 信息流广告
        let newItems = [];
        for (let item of obj.data) {
          if (!item || typeof item !== "object") { newItems.push(item); continue; }
          if (item?.model_type === "live_v2") {
            // 信息流-直播
            changed = true;
            continue;
          } else if (hasContent(item.ads_info)) {
            // 信息流-赞助
            changed = true;
            continue;
          } else if (hasContent(item.card_icon)) {
            // 信息流-带货
            changed = true;
            continue;
          } else if (Array.isArray(item.note_attributes) && item.note_attributes.includes("goods")) {
            // 信息流-商品
            changed = true;
            continue;
          } else if (item?.has_related_goods === true) {
            // 信息流-商品
            changed = true;
            continue;
          } else {
            if (item?.related_ques) {
              delete item.related_ques;
              changed = true;
            }
            newItems.push(item);
          }
        }
        if (newItems.length !== obj.data.length) {
          obj.data = newItems;
          changed = true;
        }
      }
    } else if (url.includes("/v10/note/video/save")) {
      // 视频保存请求
      let videoFeed = readCache("redBookVideoFeed"); // 普通视频 读取持久化存储
      let videoFeedUnlock = readCache("redBookVideoFeedUnlock"); // 禁止保存的视频 读取持久化存储
      if (obj?.data?.note_id && videoFeed?.length > 0) {
        for (let item of videoFeed) {
          if (item.id === obj.data.note_id && obj.data.download_url !== item.url) {
            obj.data.download_url = item.url;
            changed = true;
          }
        }
      }
      if (obj?.data?.note_id && videoFeedUnlock?.length > 0) {
        if (obj?.data?.disable === true && obj?.data?.msg) {
          delete obj.data.disable;
          delete obj.data.msg;
          obj.data.download_url = "";
          obj.data.status = 2;
          changed = true;
          for (let item of videoFeedUnlock) {
            if (item.id === obj.data.note_id) {
              obj.data.download_url = item.url;
            }
          }
        }
      }
      videoFeedUnlock = { gayhub: "rucu6" };
      $persistentStore.write(lossless.stringify(videoFeedUnlock), "redBookVideoFeedUnlock");
    } else if (url.includes("/v10/search/notes")) {
      // 搜索结果
      if (obj?.data?.items?.length > 0) {
        const kept = obj.data.items.filter((i) => i?.model_type === "note");
        if (kept.length !== obj.data.items.length) {
          obj.data.items = kept;
          changed = true;
        }
      }
    } else {
      return $done({});
    }

    return $done(changed ? { body: lossless.stringify(obj) } : {});

    function deduplicateLivePhotos(livePhotos) {
      const seen = new Map();
      livePhotos = livePhotos.filter((item) => {
        if (seen.has(item.videId)) {
          return false;
        }
        seen.set(item.videId, true);
        return true;
      });
      return livePhotos;
    }
  } catch (_) { return $done({}); }
})();
