/*
 * YouTube 请求头与回退控制脚本（Shadowrocket / Surge http-request，纯零 Body 缓冲）
 *
 * 职责（与 scripts/youtube.response.js 共享 YouTubeConfig 持久化结构）：
 * 1. /youtubei/v1/log_event：剥离 content-encoding，且当前平台无缓存 clientKey 时剥离 x-youtube-hot-hash-data
 * 2. /initplayback：清理当前平台 YouTubeConfig 缓存并返回空 200，促使 App 回退到可净化的 v1/player
 * 3. 全程不读取 request.body，彻底消除 256KB/512KB 请求体缓冲与 43KB 死 Protobuf 运行时开销
 * 4. 任何缺头、缓存损坏或参数畸形均 fail-open 原样放行 $done({})
 */

(() => {
  const CONFIG_KEY = "YouTubeConfig";
  const HEADER_ENCODING = "content-encoding";
  const HEADER_HOT_HASH = "x-youtube-hot-hash-data";

  try {
    if (typeof $request === "undefined" || !$request) return $done({});
    const url = typeof $request.url === "string" ? $request.url : "";
    const reqHeaders = $request.headers;
    if (!url || !reqHeaders || typeof reqHeaders !== "object") return $done({});

    // 校验外部传入的 $argument（忽略未替换模板占位符 {{{...}}}；畸形 JSON 按 fail-open 放行）
    if (typeof $argument === "string" && $argument && !$argument.includes("{{{")) {
      JSON.parse($argument);
    }

    const ua = reqHeaders["user-agent"] ?? reqHeaders["User-Agent"];
    if (typeof ua !== "string") return $done({});
    const platformKey = ua.includes("music") ? "youtubeMusic" : "youtube";

    let config = {};
    if (typeof $persistentStore !== "undefined" && typeof $persistentStore.read === "function") {
      const rawCfg = $persistentStore.read(CONFIG_KEY);
      if (rawCfg) {
        const parsed = JSON.parse(rawCfg);
        if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return $done({});
        config = parsed;
      }
    }

    if (url.includes("log_event")) {
      const hasClientKey = !!(config[platformKey] && config[platformKey].clientKey);
      const headers = { ...reqHeaders };
      for (const k of Object.keys(headers)) {
        const low = k.toLowerCase();
        if (low === HEADER_ENCODING || (!hasClientKey && low === HEADER_HOT_HASH)) {
          delete headers[k];
        }
      }
      return $done({ headers });
    }

    if (url.includes("initplayback")) {
      if (config[platformKey]) {
        delete config[platformKey];
        if (typeof $persistentStore !== "undefined" && typeof $persistentStore.write === "function") {
          $persistentStore.write(JSON.stringify(config), CONFIG_KEY);
        }
      }
      return $done({
        response: {
          status: 200,
          headers: { "Content-Type": "text/plain" },
          body: "",
        },
      });
    }

    return $done({});
  } catch (_) {
    return $done({});
  }
})();
