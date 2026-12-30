#!/usr/bin/env python3
"""Reproducible macOS native performance benchmark (Apple JSC + Apple NSRegularExpression/ICU + Apple jq).

Run locally on macOS to verify zero performance regressions after editing scripts or modules:
  python3 -B tools/bench_native.py
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
JSC = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc")

JSC_BENCH = r"""
const SR = arguments[0];
function nowMs() { return typeof preciseTime === "function" ? preciseTime() * 1000 : Date.now(); }
function median(a) { const s = a.slice().sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; }

function runScript(code, env) {
  let doneArg = null;
  const fn = new Function(
    "$request", "$response", "$done", "$persistentStore", "$httpClient", "$notification", "$argument", "console",
    code
  );
  const t0 = nowMs();
  fn(
    env.request, env.response, (a) => { doneArg = a; },
    { read: (k) => (env.store ? (env.store[k] ?? null) : null), write: () => true },
    {}, { post: () => {} }, env.argument || "",
    { log: () => {}, warn: () => {}, error: () => {} }
  );
  return { dt: nowMs() - t0, changed: !!(doneArg && typeof doneArg.body === "string") };
}

function bench(label, file, env, runs = 15) {
  const code = readFile(SR + "/scripts/" + file);
  let last = null;
  for (let i = 0; i < 2; i++) last = runScript(code, env);
  const times = [];
  for (let i = 0; i < runs; i++) { last = runScript(code, env); times.push(last.dt); }
  print("  " + label.padEnd(46) + " | " + median(times).toFixed(2).padStart(6) + " ms | changed=" + (last.changed ? "Y" : "N"));
}

const wbStatuses = Array.from({ length: 400 }, (_, i) => ({
  id: 5012345678901234000, idstr: "50123456789012345" + String(i).padStart(2, "0"),
  text: "Post " + i + " https://example.com/?a=1&b=2 " + "x".repeat(240),
  user: { id: 1000 + i, screen_name: "u" + i }, mblogtypename: "",
}));
const wbClean = JSON.stringify({ statuses: wbStatuses }).replace(/5012345678901234000/g, '"5012345678901234567"').replace(/&b=2/g, "\\u0026b=2");
const wbDirty = JSON.stringify({ statuses: wbStatuses.map((s, i) => i === 5 ? { ...s, mblogtypename: "广告" } : s) }).replace(/5012345678901234000/g, "5012345678901234567").replace(/&b=2/g, "\\u0026b=2");

const xhsData = Array.from({ length: 400 }, (_, i) => ({
  id: "675a1234567890123456" + String(i).padStart(4, "0"), model_type: "note",
  display_title: "Title " + i + " " + "x".repeat(120),
  recommend: { track_id: "normal_1234567890123456_" + i }, note_attributes: ["normal"],
  desc: "Desc & detail ".repeat(30),
}));
const xhsClean = JSON.stringify({ code: 0, success: true, data: xhsData }).replace(/&/g, "\\u0026");
const xhsDirty = JSON.stringify({ code: 0, success: true, data: xhsData.map((d, i) => i === 3 ? { ...d, model_type: "live_v2" } : d) }).replace(/&/g, "\\u0026");

const dyItems = Array.from({ length: 400 }, (_, i) => ({
  aweme_id: "74123456789012345" + String(i).padStart(2, "0"), desc: "d".repeat(250), is_ads: false,
}));
const dyClean = JSON.stringify({ status_code: 0, aweme_list: dyItems });
const dyDirty = JSON.stringify({ status_code: 0, aweme_list: dyItems.map((x, i) => i === 4 ? { ...x, is_ads: true } : x) });

const jdList = Array.from({ length: 800 }, (_, i) => ({ skuId: "10001234567890123" + i, name: "P" + "p".repeat(180) }));
const jdClean = JSON.stringify({ code: "0", data: "plain-token", wareInfo: { list: jdList, url: "https://item.jd.com/?a=1&b=2" } }).replace(/&b=2/g, "\\u0026b=2");
const jdDirty = JSON.stringify({ code: "0", floors: [{ mId: "bannerFloor" }, { mId: "normal", data: { list: jdList.slice(0, 5) } }], wareInfo: { list: jdList } }).replace(/&b=2/g, "\\u0026b=2");

print("=== Apple JavaScriptCore (jsc) Native Benchmark ===");
bench("weibo_main: clean timeline (279KB, \\u0026)", "weibo_main.js", { request: { url: "https://api.weibo.cn/2/statuses/friends/timeline" }, response: { status: 200, body: wbClean } });
bench("weibo_main: dirty timeline (bare 64b int)", "weibo_main.js", { request: { url: "https://api.weibo.cn/2/statuses/friends/timeline" }, response: { status: 200, body: wbDirty } });
bench("xiaohongshu: clean v6/homefeed (313KB)", "xiaohongshu.js", { request: { url: "https://edith.xiaohongshu.com/api/sns/v6/homefeed?c=1" }, response: { status: 200, body: xhsClean } });
bench("xiaohongshu: dirty v6/homefeed (313KB)", "xiaohongshu.js", { request: { url: "https://edith.xiaohongshu.com/api/sns/v6/homefeed?c=1" }, response: { status: 200, body: xhsDirty } });
bench("douyin: clean feed (230KB, is_ads:false)", "douyin-adblock.js", { request: { url: "https://aweme.snssdk.com/aweme/v1/feed/" }, response: { status: 200, body: dyClean } });
bench("douyin: dirty feed (230KB, 1 ad)", "douyin-adblock.js", { request: { url: "https://aweme.snssdk.com/aweme/v1/feed/" }, response: { status: 200, body: dyDirty } });
bench("jd: clean wareBusiness (196KB, \\u0026)", "jd.js", { request: { url: "https://api.m.jd.com/client.action?functionId=wareBusiness" }, response: { status: 200, body: jdClean } });
bench("jd: dirty personinfoBusiness (196KB)", "jd.js", { request: { url: "https://api.m.jd.com/client.action?functionId=personinfoBusiness" }, response: { status: 200, body: jdDirty } });
bench("youtube.request: log_event (0 body)", "youtube.request.js", { request: { url: "https://youtubei.googleapis.com/youtubei/v1/log_event", headers: { "user-agent": "YouTube/19", "content-encoding": "gzip" } }, response: { status: 200 } });
"""

SWIFT_ICU_BENCH = r"""
import Foundation
let sr = CommandLine.arguments[1]
let fm = FileManager.default
var residentMods = ["\(sr)/Van-Base.sgmodule", "\(sr)/Van-YouTube.sgmodule", "\(sr)/Van-Enhance.sgmodule", "\(sr)/Van-WeatherKit.sgmodule"]
if let items = try? fm.contentsOfDirectory(atPath: "\(sr)/modules/apps") {
    for f in items.sorted() where f.hasPrefix("Van-App-") { residentMods.append("\(sr)/modules/apps/\(f)") }
}
let optionalMods = ["\(sr)/Van-Enhance-UrlClean.sgmodule", "\(sr)/Van-Enhance-AntiFake.sgmodule"]
let allMods = residentMods + optionalMods
func loadPatterns(_ paths: [String]) -> [NSRegularExpression] {
    var res: [NSRegularExpression] = []
    for p in paths {
        guard let txt = try? String(contentsOfFile: p, encoding: .utf8) else { continue }
        var cur = ""
        for raw in txt.components(separatedBy: .newlines) {
            let s = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            if s.isEmpty || s.hasPrefix("#") { continue }
            if s.hasPrefix("[") && s.hasSuffix("]") { cur = String(s.dropFirst().dropLast()); continue }
            var pat: String? = nil
            if cur == "URL Rewrite" || cur == "Map Local" { pat = s.split(whereSeparator: { $0.isWhitespace }).first.map(String.init) }
            else if cur == "Body Rewrite" { let a = s.split(whereSeparator: { $0.isWhitespace }); if a.count >= 2 { pat = String(a[1]) } }
            else if cur == "Script" {
                if let r = s.range(of: #"pattern=(.*?),\s*[\w-]+="#, options: .regularExpression) {
                    let sub = String(s[r]).dropFirst("pattern=".count)
                    if let c = sub.lastIndex(of: ",") { pat = String(sub[..<c]) }
                }
            }
            if let pat = pat { res.append(try! NSRegularExpression(pattern: pat, options: [])) }
        }
    }
    return res
}
let urls = [
    "https://api.m.jd.com/client.action?functionId=wareBusiness&client=apple&skuId=100012345678",
    "https://acs.m.taobao.com/gw/mtop.taobao.detail.getdetail/6.0/?data=123",
    "https://edith.xiaohongshu.com/api/sns/v1/note/detail?note_id=675a1234567890123456",
    "https://api.weibo.cn/2/statuses/show?id=5012345678901234",
    "https://api.pinduoduo.com/api/oak/integration/render?goods_id=123456789012",
    "https://www.bilibili.com/video/BV1xx411c7mD?p=1&t=42",
    "https://youtubei.googleapis.com/youtubei/v1/heartbeat?key=AIzaSyTest",
    "https://m5.amap.com/ws/mapapi/poi/info?id=B000A83M61",
    "https://mall.meituan.com/api/c/poi/12345/detail?cityId=1",
    "https://acs.m.goofish.com/gw/mtop.taobao.idle.item.detail/1.0/?data=123",
]
func measure(_ res: [NSRegularExpression]) -> Double {
    let iters = 300
    let t0 = CFAbsoluteTimeGetCurrent()
    for _ in 0..<iters {
        for u in urls {
            let rng = NSRange(location: 0, length: (u as NSString).length)
            for re in res { _ = re.firstMatch(in: u, options: [], range: rng) }
        }
    }
    return (CFAbsoluteTimeGetCurrent() - t0) * 1_000_000.0 / Double(iters * urls.count)
}
let residentRe = loadPatterns(residentMods)
let allRe = loadPatterns(allMods)
let resUs = measure(residentRe)
let allUs = measure(allRe)
print("=== Apple NSRegularExpression (ICU) Native Benchmark ===")
print(String(format: "  Default-resident patterns: %d | Full-scan miss latency: %.2f us/URL (%.3f ms/URL)", residentRe.count, resUs, resUs / 1000.0))
print(String(format: "  All-active (incl. optional): %d | Full-scan miss latency: %.2f us/URL (%.3f ms/URL)", allRe.count, allUs, allUs / 1000.0))
"""


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        if JSC.is_file():
            js_file = Path(td) / "bench.js"
            js_file.write_text(JSC_BENCH, encoding="utf-8")
            subprocess.run([str(JSC), str(js_file), "--", str(ROOT)], check=True)
        else:
            print("SKIP JSC benchmark (Apple jsc helper not found on this host)")
        if shutil.which("swift"):
            sw_file = Path(td) / "bench.swift"
            sw_file.write_text(SWIFT_ICU_BENCH, encoding="utf-8")
            subprocess.run(["swift", str(sw_file), str(ROOT)], check=True)
        else:
            print("SKIP ICU benchmark (swift not found on this host)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
