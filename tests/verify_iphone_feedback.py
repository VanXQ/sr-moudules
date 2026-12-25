"""Check iPhone feedback URL fixtures against the modules (Python 3.11+).

This is a static match check, with first-match host routing, without client runtime semantics.
"""

from collections import Counter, defaultdict
import re
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import urlsplit


def sections(path):
    parsed = defaultdict(list)
    section = None
    for line in path.read_text().splitlines():
        if re.fullmatch(r"\[[^\]]+\]", line):
            section = line[1:-1]
        elif section and line and not line.startswith("#"):
            parsed[section].append(line)
    return parsed


def match_atom(host, kind, value):
    if kind == "DOMAIN":
        return host == value
    if kind == "DOMAIN-SUFFIX":
        return host == value or host.endswith("." + value)
    if kind == "DOMAIN-KEYWORD":
        return value in host
    return False


def match_rule_line(host, line):
    if line.startswith("AND,(("):
        m = re.fullmatch(r"AND,\((.+)\),([A-Z0-9-]+)", line)
        if not m:
            return False
        atoms = re.findall(r"\(([^()]+)\)", m.group(1))
        if not atoms or any("(" in x for x in atoms):
            return False
        # Skip nested OR/non-host AND rules
        if "OR,(" in m.group(1):
            return False
        for atom in atoms:
            parts = [p.strip() for p in atom.split(",")]
            if len(parts) < 2 or parts[0] not in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
                return False
            if not match_atom(host, parts[0], parts[1]):
                return False
        return True
    rule = line.split(",")
    if len(rule) < 3:
        return False
    return match_atom(host, rule[0], rule[1])


def block_matches(url, parsed):
    host = urlsplit(url).hostname
    hits = []
    for line in parsed["Rule"]:
        if match_rule_line(host, line):
            if line.rsplit(",", 1)[-1].startswith("REJECT"):
                hits.append(line)
            break
    for section in ("URL Rewrite", "Map Local", "Body Rewrite", "Header Rewrite"):
        for line in parsed[section]:
            pattern = line.split()[int(section == "Body Rewrite")]
            if re.search(pattern, url):
                hits.append(line)
    return hits


def script_matches(url, parsed):
    hits = []
    for line in parsed["Script"]:
        m = re.search(r"pattern=(.*?),\s*[\w-]+=", line)
        if m and re.search(m.group(1), url):
            hits.append(line)
    return hits


ROOT = Path(__file__).resolve().parents[1]

allow = [
    "https://s3plus.meituan.net/v1/mss_fixture/file/normal.pdf",
    "https://s3plus.meituan.net/ocean-blk-index/index/blk_conf_73.json",
    "https://s3plus.meituan.net/v1/mss_example/waimai-alita/pages.zip",
    "https://awp-assets.meituan.net/hfe/fep/example.json",
    "https://portal-portm.meituan.com/horn_ios/mergeRequest",
    "https://wmapi.meituan.com/api/v7/loadInfo?scene=home",
    "https://mpay.meituan.com/resource/ptp/pages/qdb-user-agreement.html",
    "https://i.meituan.com/awp/hfe/block/example/index.html",
    "https://aweme.snssdk.com/aweme/v1/screen/ad/other-feature",
    "https://m.ctrip.com/restapi/soa2/13916/json/getAdsListSettings",
    "https://m.ctrip.com/restapi/soa2/13916/json/getOrder",
    "https://bootpreload.uve.weibo.com/v2/ad/preloadSettings?fixture=1",
    "https://tnc3-alisc1.snssdk.com/get_domains/v5/",
    "https://vcs.zijieapi.com/config",
    "https://mssdk.zijieapi.com/v1/check",
    "https://p3-dy.byteimg.com/img/normal-cover.jpg",
    "https://m5.amap.com/ws/mapapi/poi/info?id=123",
    "https://free-aos-cdn-image.amap.com/img/normal-icon.png",
]
block = [
    "https://s3plus.meituan.net/v1/mss_example/brandcpt-vedio/launch.zip",
    "https://mall.meituan.com/api/c/homepage/splash",
    "https://wmapi.meituan.com/api/v7/startpicture?fixture=1",
    "https://aweme.snssdk.com/aweme/v1/screen/ad/",
    "https://aweme.snssdk.com/aweme/v1/screen/ad/?fixture=1",
    "https://bootrealtime.uve.weibo.com/v2/ad/realtime?fixture=1",
    "https://adimg.uve.weibo.com/splash.jpg",
    "https://fastimage.uve.weibo.com/splash.jpg",
    "https://adpinpai.video.weibocdn.com/splash.mp4",
    "https://ads5-normal-c-hl.zijieapi.com/api/ad/get",
    "https://p26-ad-sign.byteimg.com/tos-cn-i-xxx/ad.jpg",
    "https://m.ctrip.com/restapi/soa2/13916/json/getAdsList?fixture=1",
    "https://m.ctrip.com/restapi/soa2/13916/scjson/tripAds",
    "https://m.ctrip.com/restapi/soa2/13916/json/tripAds",
    "https://amap-aos-info-nogw.amap.com/ws/aos/alimama/splash_screen_rt",
    "https://m5.amap.com/ws/valueadded/alimama/splash_screen?fixture=1",
    "https://m5.amap.com/ws/shield/dsp/app/startup/init?fixture=1",
    "https://m5.amap.com/ws/shield/search/new_hotword?fixture=1",
    "https://m5.amap.com/ws/shield/search_poi/tips_adv?fixture=1",
    "https://m5.amap.com/ws/mapapi/hint_text/offline_data?fixture=1",
    "https://m5.amap.com/ws/shield/scene/recommend?fixture=1",
    "https://m5.amap.com/ws/message/notice/list?fixture=1",
]
# URLs that MUST reach a [Script] (and MUST NOT be shadowed by Rule REJECT / URL Rewrite / Map Local)
script_intercept = [
    "https://aweme.snssdk.com/aweme/v1/feed/",
    "https://guide-acs.m.taobao.com/gw/mtop.taobao.wireless.home.splash.awesome.get/1.0/",
    "https://bootpreload.uve.weibo.com/v1/ad/preload",
    "https://bootpreload.uve.weibo.com/v1/ad/preload?fixture=1",
    "https://bootpreload.uve.weibo.com/v2/ad/preload?fixture=1",
    "https://sdkapp.uve.weibo.com/interface/sdk/sdkad.php?a=1",
    "https://wbapp.uve.weibo.com/wbapplua/wbpullad.lua?a=1",
    "https://wbapp.uve.weibo.com/preload/get_ad?a=1",
    "https://edith.xiaohongshu.com/api/sns/v2/system_service/splash_config?fixture=1",
    "https://edith.xiaohongshu.com/api/sns/v1/system_service/config?fixture=1",
]

apps_dir = ROOT / "modules" / "apps"
app_paths = sorted(apps_dir.glob("Van-App-*.sgmodule"))
assert len(app_paths) == 13, f"expected 13 app modules, got {len(app_paths)}"

modules = {
    "Base": sections(ROOT / "Van-Base.sgmodule"),
    "YouTube": sections(ROOT / "Van-YouTube.sgmodule"),
}
for p in app_paths:
    modules[p.stem.removeprefix("Van-")] = sections(p)


def merge(names):
    combined = defaultdict(list)
    for n in names:
        for sec, lines in modules[n].items():
            combined[sec].extend(lines)
    return combined


app_names = [p.stem.removeprefix("Van-") for p in app_paths]
views = {
    "ModularAll": merge(["Base", *app_names, "YouTube"]),
    "AppsOnly": merge(app_names),
}

failed = 0
total = 0
for label, parsed in views.items():
    for url in allow:
        total += 1
        b = block_matches(url, parsed)
        s = script_matches(url, parsed)
        if b or s:
            print(f"{label}: {url}, expected allow, got block={b}, script={s}")
            failed += 1
    for url in block:
        total += 1
        b = block_matches(url, parsed)
        if not b:
            print(f"{label}: {url}, expected block=True, got []")
            failed += 1
    for url in script_intercept:
        total += 1
        b = block_matches(url, parsed)
        s = script_matches(url, parsed)
        if b or not s:
            print(f"{label}: {url}, expected script only (no block shadow), got block={b}, script={s}")
            failed += 1


def hosts(parsed):
    return {host.strip() for line in parsed["MITM"] for host in line.split("%APPEND%", 1)[1].split(",")}


all_hosts = hosts(views["ModularAll"])
for hostname in (
    "awp-assets.meituan.net",
    "portal-portm.meituan.com",
    "mpay.meituan.com",
    "api5-normal-c-hl.amemv.com",
    "v1-cold.snssdk.com",
    "p3.pstatp.com",
    "free-aos-cdn-image.amap.com",
    "manga.bilibili.com",
):
    assert not any(fnmatchcase(hostname, pattern) for pattern in all_hosts), hostname
for hostname in (
    "aweme.snssdk.com",
    "bootpreload.uve.weibo.com",
    "bootrealtime.uve.weibo.com",
    "sdkapp.uve.weibo.com",
    "wbapp.uve.weibo.com",
    "m.ctrip.com",
    "m5.amap.com",
):
    assert hostname in all_hosts, hostname
parts = [hosts(modules[m]) for m in ("Base", *app_names, "YouTube")]
assert set.union(*parts) == all_hosts and sum(map(len, parts)) == len(all_hosts)
print(f"{total - failed}/{total} URL cases matched expectations; {len(all_hosts)} MITM entries across {len(modules)} modular sources")
if __name__ == "__main__" or failed:
    raise SystemExit(bool(failed))
