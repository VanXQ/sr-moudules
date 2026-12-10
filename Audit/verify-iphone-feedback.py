"""Check iPhone feedback URL fixtures against the modules (Python 3.11+).

This is a static match check, not a Shadowrocket runtime or priority test.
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

def matches(url, parsed):
    host = urlsplit(url).hostname
    rule_matches = []
    for line in parsed["Rule"]:
        rule = line.split(",")
        if len(rule) < 3 or not rule[2].startswith("REJECT"):
            continue
        kind, value = rule[:2]
        if (kind == "DOMAIN" and host == value
            or kind == "DOMAIN-SUFFIX" and (host == value or host.endswith("." + value))
            or kind == "DOMAIN-KEYWORD" and value in host):
            rule_matches.append(line)
    for section in ("URL Rewrite", "Map Local"):
        for line in parsed[section]:
            pattern = line.split(maxsplit=1)[0]
            if re.search(pattern, url):
                rule_matches.append(line)
    return rule_matches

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
    "https://aweme.snssdk.com/aweme/v1/feed/",
    "https://aweme.snssdk.com/aweme/v1/screen/ad/other-feature",
    "https://m.ctrip.com/restapi/soa2/13916/json/getAdsListSettings",
    "https://m.ctrip.com/restapi/soa2/13916/json/getOrder",
    "https://bootpreload.uve.weibo.com/v2/ad/preloadSettings?fixture=1",
]
block = [
    "https://s3plus.meituan.net/v1/mss_example/brandcpt-vedio/launch.zip",
    "https://mall.meituan.com/api/c/homepage/splash",
    "https://wmapi.meituan.com/api/v7/startpicture?fixture=1",
    "https://aweme.snssdk.com/aweme/v1/screen/ad/",
    "https://aweme.snssdk.com/aweme/v1/screen/ad/?fixture=1",
    "https://bootpreload.uve.weibo.com/v1/ad/preload",
    "https://bootpreload.uve.weibo.com/v1/ad/preload?fixture=1",
    "https://bootpreload.uve.weibo.com/v2/ad/preload?fixture=1",
    "https://m.ctrip.com/restapi/soa2/13916/json/getAdsList?fixture=1",
    "https://m.ctrip.com/restapi/soa2/13916/scjson/tripAds",
    "https://m.ctrip.com/restapi/soa2/13916/json/tripAds",
]
modules = {n: sections(ROOT / f"Van-{n}.sgmodule") for n in ("ADBlock", "Base", "AppCleanup", "YouTube")}
failed = 0
for app in ("ADBlock", "AppCleanup"):
    parsed = modules[app]
    for expected, urls in ((False, allow),(True, block)):
        for url in urls:
            actual = matches(url, parsed)
            if bool(actual) != expected:
                print(f"{app}: {url}, expected block={expected}, matches={actual}")
                failed += 1
for name in ("Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "Map Local"):
    union = sum((Counter(modules[m][name]) for m in ("Base","AppCleanup","YouTube")), Counter())
    assert Counter(modules["ADBlock"][name]) == union, name
def hosts(parsed):
    return {host.strip() for line in parsed["MITM"] for host in line.split("%APPEND%",1)[1].split(",")}
all_hosts = hosts(modules["ADBlock"])
for hostname in ("awp-assets.meituan.net", "portal-portm.meituan.com", "mpay.meituan.com"):
    assert not any(fnmatchcase(hostname, pattern) for pattern in all_hosts), hostname
for hostname in ("aweme.snssdk.com", "bootpreload.uve.weibo.com", "m.ctrip.com"):
    assert hostname in all_hosts, hostname
parts = [hosts(modules[m]) for m in ("Base","AppCleanup","YouTube")]
assert set.union(*parts) == all_hosts and sum(map(len,parts)) == len(all_hosts)
print(f"{2*(len(allow)+len(block))-failed}/{2*(len(allow)+len(block))} URL cases matched expectations; {len(all_hosts)} MITM entries; section equivalence verified")
raise SystemExit(bool(failed))
