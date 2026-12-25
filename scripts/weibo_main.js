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
 * 微博信息流与界面净化脚本 (Shadowrocket / Surge http-response)
 *
 * 性能优化：
 * - 显式 dirty 标记：无改动零 stringify，有改动仅 1 次 stringify（消除原双次 stringify 整包开销）
 * - 懒加载 $persistentStore 配置，关闭默认日志刷屏
 * - 默认关闭的功能路由与无广告信号响应在 parse 前短路透传
 */

function readStore(key) {
	try {
		if (typeof $persistentStore !== 'undefined' && typeof $persistentStore.read === 'function') {
			return $persistentStore.read(key);
		}
		if (typeof $prefs !== 'undefined' && typeof $prefs.valueForKey === 'function') {
			return $prefs.valueForKey(key);
		}
	} catch (_) {}
	return null;
}

function safeParseConfig(raw, fallback) {
	if (!raw || typeof raw !== 'string') return fallback;
	try {
		const parsed = JSON.parse(raw);
		return (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) ? parsed : fallback;
	} catch (_) {
		return fallback;
	}
}

const DEFAULT_MAIN_CONFIG = {
	isDebug: false,
	removeHomeVip: true,
	removeHomeCreatorTask: true,
	removeRelate: true,
	removeGood: true,
	removeFollow: true,
	modifyMenus: true,
	removeRelateItem: false,
	removeRecommendItem: true,
	removeRewardItem: false,
	removeLiveMedia: true,
	removeNextVideo: false,
	removePinedTrending: true,
	removeInterestFriendInTopic: false,
	removeInterestTopic: false,
	removeInterestUser: false,
	removeLvZhou: false,
	profileSkin1: null,
	profileSkin2: null,
	tabIconVersion: 0,
	tabIconPath: '',
};

const DEFAULT_ITEM_MENUS = {
	creator_task: false,
	mblog_menus_custom: false,
	mblog_menus_video_later: true,
	mblog_menus_comment_manager: true,
	mblog_menus_avatar_widget: false,
	mblog_menus_card_bg: false,
	mblog_menus_long_picture: true,
	mblog_menus_delete: true,
	mblog_menus_edit: true,
	mblog_menus_edit_history: true,
	mblog_menus_edit_video: true,
	mblog_menus_sticking: true,
	mblog_menus_open_reward: true,
	mblog_menus_novelty: false,
	mblog_menus_favorite: true,
	mblog_menus_promote: true,
	mblog_menus_modify_visible: true,
	mblog_menus_copy_url: true,
	mblog_menus_follow: true,
	mblog_menus_video_feedback: true,
	mblog_menus_shield: true,
	mblog_menus_report: true,
	mblog_menus_apeal: true,
	mblog_menus_home: true,
};

let mainConfig = DEFAULT_MAIN_CONFIG;
let itemMenusConfig = DEFAULT_ITEM_MENUS;

function loadConfigs(needMenus) {
	mainConfig = safeParseConfig(readStore('mainConfig'), DEFAULT_MAIN_CONFIG);
	if (needMenus) {
		itemMenusConfig = safeParseConfig(readStore('itemMenusConfig'), DEFAULT_ITEM_MENUS);
	}
}

function log(msg) {
	if (mainConfig.isDebug) console.log(msg);
}

const modifyCardsUrls = ['/cardlist', 'video/community_tab'];
const modifyStatusesUrls = ['statuses/friends/timeline', 'statuses/unread_friends_timeline', 'statuses/unread_hot_timeline', 'groups/timeline'];

const otherUrls = [
	['/profile/me', 'removeHome'],
	['/statuses/extend', 'itemExtendHandler'],
	['/video/remind_info', 'removeVideoRemind'],
	['/checkin/show', 'removeCheckin'],
	['/live/media_homelist', 'removeMediaHomelist'],
	['/comments/build_comments', 'removeComments'],
	['/container/get_item', 'containerHandler'],
	['/profile/container_timeline', 'userHandler'],
	['/video/tiny_stream_video_list', 'nextVideoHandler'],
	['/2/statuses/video_mixtimeline', 'nextVideoHandler'],
	['/!/client/light_skin', 'tabSkinHandler'],
	['/littleskin/preview', 'skinPreviewHandler'],
	['/search/finder', 'removeSearchMain'],
	['/search/container_timeline', 'removeSearch'],
	['/search/container_discover', 'removeSearch'],
	['/2/searchall', 'removeSearch'],
	['/2/messageflow', 'removeMsgAd'],
	['/2/page?', 'removePage'],
	['/statuses/container_timeline_topic', 'topicHandler'],
	['/statuses/container_timeline?', 'removeMain'],
	['/statuses/container_timeline_unread', 'removeMain'],
	['/statuses/repost_timeline', 'removeRepost'],
];

const HOME_REMOVE_IDS = new Set([
	'mine_attent_title', '100505_-_meattent_pic', '100505_-_newusertask',
	'100505_-_vipkaitong', '100505_-_hongbao2022', '100505_-_adphoto',
	'100505_-_hongrenjie2022', '100505_-_weibonight2023',
]);

const TOPIC_REMOVE_ANCHORS = new Set([
	'sg_bottom_tab_search_input', 'multi_feed_entrance', 'bottom_mix_activity',
	'cats_top_content', 'chaohua_home_readpost_samecity_title',
	'chaohua_discovery_banner_1', 'chaohua_home_readpost_samecity_content',
]);

function getModifyMethod(url) {
	for (let i = 0; i < modifyCardsUrls.length; i++) {
		if (url.indexOf(modifyCardsUrls[i]) > -1) return 'removeCards';
	}
	for (let i = 0; i < modifyStatusesUrls.length; i++) {
		if (url.indexOf(modifyStatusesUrls[i]) > -1) return 'removeTimeLine';
	}
	for (let i = 0; i < otherUrls.length; i++) {
		if (url.indexOf(otherUrls[i][0]) > -1) return otherUrls[i][1];
	}
	return null;
}

function isAd(data) {
	if (!data || typeof data !== 'object') return false;
	if (data.mblogtypename === '广告' || data.mblogtypename === '热推') return true;
	if (data.promotion && data.promotion.type === 'ad') return true;
	return false;
}

function checkJunkTopic(item) {
	if (!item || item.category !== 'group') return false;
	return item.trend_name === 'super_topic_recommend_card' || item.trend_name === 'recommend_video_card';
}

function removeRepost(data) {
	let changed = false;
	if (Array.isArray(data.reposts)) {
		const next = data.reposts.filter((item) => !isAd(item));
		if (next.length !== data.reposts.length) { data.reposts = next; changed = true; }
	}
	if (Array.isArray(data.hot_reposts)) {
		const next = data.hot_reposts.filter((item) => !isAd(item));
		if (next.length !== data.hot_reposts.length) { data.hot_reposts = next; changed = true; }
	}
	return changed;
}

function removeMain(data) {
	if (!Array.isArray(data.items)) return false;
	const next = [];
	for (const item of data.items) {
		if (checkJunkTopic(item)) continue;
		if (!isAd(item && item.data)) next.push(item);
	}
	if (next.length !== data.items.length) {
		data.items = next;
		return true;
	}
	return false;
}

function topicHandler(data) {
	const items = data.items;
	if (!Array.isArray(items)) return false;
	if (!mainConfig.removeUnfollowTopic && !mainConfig.removeUnusedPart) return false;
	let changed = false;
	const newItems = [];
	for (const c of items) {
		if (!c || typeof c !== 'object') { newItems.push(c); continue; }
		let addFlag = true;
		const category = c.category;
		if (category === 'feed') {
			if (!mainConfig.removeUnfollowTopic) continue;
			const btns = c.data && c.data.buttons;
			if (Array.isArray(btns) && btns.length > 0 && btns[0] && btns[0].type === 'follow') {
				addFlag = false;
			}
		} else {
			if (!mainConfig.removeUnusedPart) continue;
			if (category === 'group') {
				const cc = c.header && c.header.title && c.header.title.content;
				if (typeof cc === 'string' && cc.indexOf('空降发帖') > -1) {
					addFlag = false;
					changed = true;
					continue;
				}
				const subItems = c.items;
				if (!Array.isArray(subItems)) { changed = true; continue; }
				const newSub = subItems.filter((sub) => {
					const anchorId = sub && sub.itemExt && sub.itemExt.anchorId;
					return !anchorId || !TOPIC_REMOVE_ANCHORS.has(anchorId);
				});
				if (newSub.length !== subItems.length) { c.items = newSub; changed = true; }
			} else if (category === 'card') {
				const cData = c.data;
				if (cData && cData.top && cData.top.title === '正在活跃') {
					addFlag = false;
				} else if (typeof cData?.itemid === 'string' && cData.itemid.indexOf('infeed_may_interest_in') > -1) {
					addFlag = false;
				}
			}
		}
		if (addFlag) newItems.push(c);
		else changed = true;
	}
	if (newItems.length !== items.length) { data.items = newItems; changed = true; }
	return changed;
}

function checkSearchWindow(item) {
	if (!mainConfig.removeSearchWindow) return false;
	if (!item || item.category !== 'card') return false;
	const id = item.data && item.data.itemid;
	return id === 'finder_window' || id === 'more_frame';
}

function removeSearch(data) {
	if (!data || !Array.isArray(data.items)) return false;
	const next = [];
	for (const item of data.items) {
		if (item && item.category === 'feed') {
			if (!isAd(item.data)) next.push(item);
		} else if (!checkSearchWindow(item)) {
			next.push(item);
		}
	}
	if (next.length !== data.items.length) {
		data.items = next;
		return true;
	}
	return false;
}

function removeSearchMain(data) {
	const channels = data.channelInfo && data.channelInfo.channels;
	if (!Array.isArray(channels)) return false;
	let changed = false;
	for (const channel of channels) {
		if (channel && channel.payload && removeSearch(channel.payload)) {
			changed = true;
		}
	}
	return changed;
}

function removeMsgAd(data) {
	if (!Array.isArray(data.messages)) return false;
	const next = data.messages.filter((msg) => !(msg && msg.msg_card && msg.msg_card.ad_tag));
	if (next.length !== data.messages.length) {
		data.messages = next;
		return true;
	}
	return false;
}

function removeCards(data) {
	if (!Array.isArray(data.cards)) return false;
	let changed = false;
	const newCards = [];
	for (const card of data.cards) {
		if (!card || typeof card !== 'object') { newCards.push(card); continue; }
		const cardGroup = card.card_group;
		if (Array.isArray(cardGroup) && cardGroup.length > 0) {
			const newGroup = cardGroup.filter((g) => !g || g.card_type !== 118);
			if (newGroup.length !== cardGroup.length) {
				card.card_group = newGroup;
				changed = true;
			}
			newCards.push(card);
		} else if (card.card_type === 9 || card.card_type === 165) {
			if (!isAd(card.mblog)) newCards.push(card);
			else changed = true;
		} else {
			newCards.push(card);
		}
	}
	if (newCards.length !== data.cards.length) {
		data.cards = newCards;
		changed = true;
	}
	return changed;
}

function removePage(data) {
	let changed = removeCards(data);
	if (mainConfig.removePinedTrending && Array.isArray(data.cards) && data.cards.length > 0) {
		const first = data.cards[0];
		if (first && Array.isArray(first.card_group)) {
			const next = first.card_group.filter((c) => !(typeof c?.itemid === 'string' && c.itemid.includes('t:51')));
			if (next.length !== first.card_group.length) {
				first.card_group = next;
				changed = true;
			}
		}
	}
	return changed;
}

function lvZhouHandler(data) {
	if (!mainConfig.removeLvZhou || !data || !Array.isArray(data.common_struct)) return false;
	const next = data.common_struct.filter((s) => !s || s.name !== '绿洲');
	if (next.length !== data.common_struct.length) {
		data.common_struct = next;
		return true;
	}
	return false;
}

function isBlock(data, blockIds) {
	if (!blockIds || blockIds.length === 0) return false;
	const uid = data && data.user && data.user.id;
	if (uid === undefined || uid === null) return false;
	for (let i = 0; i < blockIds.length; i++) {
		if (blockIds[i] == uid) return true;
	}
	return false;
}

function removeTimeLine(data) {
	let changed = false;
	for (const s of ['ad', 'advertises', 'trends']) {
		if (data[s]) {
			delete data[s];
			changed = true;
		}
	}
	if (!Array.isArray(data.statuses)) return changed;
	const blockIds = Array.isArray(mainConfig.blockIds) ? mainConfig.blockIds : null;
	const newStatuses = [];
	for (const s of data.statuses) {
		if (!isAd(s)) {
			if (lvZhouHandler(s)) changed = true;
			if (!isBlock(s, blockIds)) newStatuses.push(s);
			else changed = true;
		} else {
			changed = true;
		}
	}
	if (newStatuses.length !== data.statuses.length) {
		data.statuses = newStatuses;
		changed = true;
	}
	return changed;
}

function removeHomeVip(data) {
	if (data && data.header && data.header.vipView) {
		data.header.vipView = null;
		return true;
	}
	return false;
}

function removeVideoRemind(data) {
	let changed = false;
	const fields = [
		['bubble_dismiss_time', 0],
		['exist_remind', false],
		['image_dismiss_time', 0],
		['image', ''],
		['tag_image_english', ''],
		['tag_image_english_dark', ''],
		['tag_image_normal', ''],
		['tag_image_normal_dark', ''],
	];
	for (const [k, v] of fields) {
		if (data[k] !== v) { data[k] = v; changed = true; }
	}
	return changed;
}

function itemExtendHandler(data) {
	let changed = false;
	if ((mainConfig.removeRelate || mainConfig.removeGood) && data.trend && data.trend.titles) {
		const title = data.trend.titles.title;
		if ((mainConfig.removeRelate && title === '相关推荐') || (mainConfig.removeGood && title === '博主好物种草')) {
			delete data.trend;
			changed = true;
		}
	}
	if (mainConfig.removeFollow && data.follow_data) { data.follow_data = null; changed = true; }
	if (mainConfig.removeRewardItem && data.reward_info) { data.reward_info = null; changed = true; }
	if (data.page_alerts) { data.page_alerts = null; changed = true; }
	if (data.head_cards) { data.head_cards = null; changed = true; }

	const picUrl = data.trend?.extra_struct?.extBtnInfo?.btn_picurl;
	if (typeof picUrl === 'string' && picUrl.indexOf('timeline_icon_ad_delete') > -1) {
		delete data.trend;
		changed = true;
	}

	if (mainConfig.modifyMenus && Array.isArray(data.custom_action_list)) {
		const newActions = [];
		for (const item of data.custom_action_list) {
			const t = item && item.type;
			const add = itemMenusConfig[t];
			if (add === undefined) newActions.push(item);
			else if (t === 'mblog_menus_copy_url') newActions.unshift(item);
			else if (add) newActions.push(item);
		}
		if (newActions.length !== data.custom_action_list.length
			|| newActions.some((el, idx) => el !== data.custom_action_list[idx])) {
			data.custom_action_list = newActions;
			changed = true;
		}
	}
	return changed;
}

function updateFollowOrder(item) {
	if (!item || !Array.isArray(item.items)) return false;
	for (const d of item.items) {
		if (d && d.itemId === 'mainnums_friends') {
			const mod = d.click && Array.isArray(d.click.modules) && d.click.modules[0];
			if (mod && typeof mod.scheme === 'string' && mod.scheme.includes('231093_-_selfrecomm')) {
				mod.scheme = mod.scheme.replace('231093_-_selfrecomm', '231093_-_selffollowed');
				return true;
			}
			return false;
		}
	}
	return false;
}

function updateProfileSkin(item, k) {
	const profileSkin = mainConfig[k];
	if (!profileSkin || !item || !Array.isArray(item.items)) return false;
	let changed = false;
	let i = 0;
	for (const d of item.items) {
		if (!d || !d.image) continue;
		if (d.image.style && d.image.style.darkMode !== 'alpha') {
			d.image.style.darkMode = 'alpha';
			changed = true;
		}
		const nextUrl = profileSkin[i++];
		if (d.image.iconUrl !== nextUrl) { d.image.iconUrl = nextUrl; changed = true; }
		if (d.dot && (!Array.isArray(d.dot) || d.dot.length > 0)) { d.dot = []; changed = true; }
	}
	return changed;
}

function removeHome(data) {
	if (!Array.isArray(data.items)) return false;
	let changed = false;
	const newItems = [];
	for (const item of data.items) {
		if (!item || typeof item !== 'object') { newItems.push(item); continue; }
		const itemId = item.itemId;
		if (itemId === 'profileme_mine') {
			if (mainConfig.removeHomeVip && removeHomeVip(item)) changed = true;
			if (updateFollowOrder(item)) changed = true;
			newItems.push(item);
		} else if (itemId === '100505_-_top8') {
			if (updateProfileSkin(item, 'profileSkin1')) changed = true;
			newItems.push(item);
		} else if (itemId === '100505_-_newcreator') {
			if (item.type === 'grid') {
				if (updateProfileSkin(item, 'profileSkin2')) changed = true;
				newItems.push(item);
			} else if (!mainConfig.removeHomeCreatorTask) {
				newItems.push(item);
			} else {
				changed = true;
			}
		} else if (HOME_REMOVE_IDS.has(itemId)) {
			changed = true;
		} else if (itemId === '100505_-_advideo' && item.header?.title?.content === '微博之夜') {
			changed = true;
		} else if (typeof itemId === 'string' && /100505_-_meattent_-_\d+/.test(itemId)) {
			changed = true;
		} else {
			newItems.push(item);
		}
	}
	if (newItems.length !== data.items.length) {
		data.items = newItems;
		changed = true;
	}
	return changed;
}

function removeCheckin(data) {
	if (data.show !== 0) { data.show = 0; return true; }
	return false;
}

function removeMediaHomelist(data) {
	if (!mainConfig.removeLiveMedia) return false;
	if (!data.data || typeof data.data !== 'object' || Object.keys(data.data).length > 0) {
		data.data = {};
		return true;
	}
	return false;
}

function removeComments(data) {
	if (!Array.isArray(data.datas) || data.datas.length === 0) return false;
	const delType = new Set(['广告']);
	if (mainConfig.removeRelateItem) delType.add('相关内容');
	if (mainConfig.removeRecommendItem) { delType.add('推荐'); delType.add('热推'); }
	const next = data.datas.filter((item) => !delType.has(item && item.adType));
	if (next.length !== data.datas.length) {
		data.datas = next;
		return true;
	}
	return false;
}

function containerHandler(data) {
	let changed = false;
	if (mainConfig.removeInterestFriendInTopic && data.card_type_name === '超话里的好友') {
		if (!Array.isArray(data.card_group) || data.card_group.length > 0) {
			data.card_group = [];
			changed = true;
		}
	}
	if (mainConfig.removeInterestTopic && typeof data.itemid === 'string') {
		if (data.itemid.indexOf('infeed_may_interest_in') > -1 || data.itemid.indexOf('infeed_friends_recommend') > -1) {
			if (!Array.isArray(data.card_group) || data.card_group.length > 0) {
				data.card_group = [];
				changed = true;
			}
		}
	}
	return changed;
}

function userHandler(data) {
	let changed = removeMain(data);
	if (!mainConfig.removeInterestUser || !Array.isArray(data.items)) return changed;
	const next = data.items.filter((item) => {
		if (item && item.category === 'group' && item.items?.[0]?.data?.desc === '可能感兴趣的人') {
			return false;
		}
		return true;
	});
	if (next.length !== data.items.length) {
		data.items = next;
		changed = true;
	}
	return changed;
}

function nextVideoHandler(data) {
	if (!mainConfig.removeNextVideo) return false;
	let changed = false;
	if (!Array.isArray(data.statuses) || data.statuses.length > 0) { data.statuses = []; changed = true; }
	if (!Array.isArray(data.tab_list) || data.tab_list.length > 0) { data.tab_list = []; changed = true; }
	return changed;
}

function tabSkinHandler(data) {
	if (!data.data || typeof data.data !== 'object') return false;
	let changed = false;
	if (data.data.canUse !== 1) { data.data.canUse = 1; changed = true; }
	const iconVersion = mainConfig.tabIconVersion;
	if (!iconVersion || !mainConfig.tabIconPath || iconVersion < 100) return changed;
	const skinList = data.data.list;
	if (Array.isArray(skinList)) {
		for (const skin of skinList) {
			if (!skin || typeof skin !== 'object') continue;
			if (skin.version !== iconVersion) { skin.version = iconVersion; changed = true; }
			if (skin.downloadlink !== mainConfig.tabIconPath) { skin.downloadlink = mainConfig.tabIconPath; changed = true; }
		}
	}
	return changed;
}

function skinPreviewHandler(data) {
	if (data.data && data.data.skin_info && data.data.skin_info.status !== 1) {
		data.data.skin_info.status = 1;
		return true;
	}
	return false;
}

const methodHandlers = {
	removeCards,
	removeTimeLine,
	removeHome,
	itemExtendHandler,
	removeVideoRemind,
	removeCheckin,
	removeMediaHomelist,
	removeComments,
	containerHandler,
	userHandler,
	nextVideoHandler,
	tabSkinHandler,
	skinPreviewHandler,
	removeSearchMain,
	removeSearch,
	removeMsgAd,
	removePage,
	topicHandler,
	removeMain,
	removeRepost,
};

// 高频流接口字符串级无广告快通预检（跳过无谓的 JSON.parse）
const TIMELINE_HINT_RE = /"(?:ad|advertises|trends|promotion)"|"广告"|"热推"|\\u5e7f\\u544a|\\u70ed\\u63a8/i;
const CARDS_HINT_RE = /"card_type"\s*:\s*118\b|"promotion"|"广告"|"热推"|\\u5e7f\\u544a|\\u70ed\\u63a8/i;
const COMMENTS_HINT_RE = /"adType"/;
const MSG_HINT_RE = /"ad_tag"/;

function canSkipParse(method, raw) {
	switch (method) {
		case 'nextVideoHandler':
			return !mainConfig.removeNextVideo;
		case 'containerHandler':
			return !mainConfig.removeInterestFriendInTopic && !mainConfig.removeInterestTopic;
		case 'removeMediaHomelist':
			return !mainConfig.removeLiveMedia;
		case 'topicHandler':
			return !mainConfig.removeUnfollowTopic && !mainConfig.removeUnusedPart;
		case 'removeTimeLine':
			return !mainConfig.removeLvZhou && !(mainConfig.blockIds && mainConfig.blockIds.length)
				&& !TIMELINE_HINT_RE.test(raw);
		case 'removeCards':
			return !CARDS_HINT_RE.test(raw);
		case 'removeComments':
			return !COMMENTS_HINT_RE.test(raw);
		case 'removeMsgAd':
			return !MSG_HINT_RE.test(raw);
		default:
			return false;
	}
}

(function runWeiboMain() {
	try {
		if (typeof $response === 'undefined' || !$response) return $done({});
		if (Number($response.status ?? $response.statusCode) !== 200) return $done({});
		const original = $response.body;
		const url = typeof $request !== 'undefined' && typeof $request.url === 'string' ? $request.url : '';
		if (typeof original !== 'string' || !original || !url) return $done({});

		const method = getModifyMethod(url);
		if (!method) return $done({});
		const func = methodHandlers[method];
		if (typeof func !== 'function') return $done({});

		loadConfigs(method === 'itemExtendHandler');
		if (canSkipParse(method, original)) return $done({});

		log(method);
		const data = lossless.parse(original);
		if (!data || typeof data !== 'object' || Array.isArray(data)) return $done({});
		const changed = func(data);
		return $done(changed ? { body: lossless.stringify(data) } : {});
	} catch (err) {
		log('weibo_main fail-open: ' + err);
		return $done({});
	}
})();
