"""Offline module-first model. Run with Python 3.11+, --trace for all ordered matches."""
import argparse
from collections import Counter, defaultdict
from fnmatch import fnmatchcase
from functools import cache
from ipaddress import ip_address, ip_network
from itertools import product
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
cli = argparse.ArgumentParser(description=__doc__)
for name in ("modules", "scenes"):
    cli.add_argument("--"+name+"-dir", type=Path, default=ROOT)
cli.add_argument("--trace", action="store_true")
args = cli.parse_args()
unknown = Counter()
locations = defaultdict(list)
exits = set("""DOMAIN,ad.12306.cn,DIRECT
DOMAIN-SUFFIX,uve.weibo.com,DIRECT
DOMAIN,dorangesource.alicdn.com,DIRECT""".splitlines())


@cache
def pattern(section, line):
    if section == "Script":
        return re.compile(re.search(r"pattern=(.*?),\s*[\w-]+=", line)[1])
    return re.compile(line.split()[int(section == "Body Rewrite")])


def read(path):
    groups = defaultdict(list)
    section = None
    for n, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            section = line[1:-1]
            continue
        locations[line].append((path.stem, n))
        if section == "MITM":
            groups[section].extend(x.strip() for x in line.split("%APPEND%")[1].split(","))
        elif section == "Rule":
            kind = line.split(",")[0]
            if kind not in atoms | {"AND","FINAL"} or "OR,(" in line or "USER-AGENT" in line:
                unknown[kind if kind != "AND" else "nested OR/UA"] += 1
            if kind == "AND":
                for atom in re.findall(r"\(([^(),]+),[^()]+\)",line):
                    if atom not in atoms:
                        unknown[atom] += 1
            groups[section].append(line)
        elif section == "Script":
            groups[re.search("type=(http-request|http-response)",line)[1]].append(line)
            pattern(section, line)
            source = re.search(r"script-path=([^,\s]+)", line)[1]
            prefix = "https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/scripts/"
            assert source.startswith(prefix), (path.name, n, "unexpected script source")
            assert (args.modules_dir/"scripts"/source.removeprefix(prefix)).is_file(), (path.name,n)
        else:
            if section not in stages and section not in ("Host","General","Proxy Group"):
                unknown[section] += 1
            groups[section].append(line)
    return groups


atoms = {"DOMAIN","DOMAIN-SUFFIX","DOMAIN-KEYWORD","PROTOCOL","IP-CIDR","IP-CIDR6","DST-PORT","DEST-PORT"}
stages = ("URL Rewrite","Header Rewrite","Map Local","Body Rewrite","http-request","http-response")
mods = {name:read(args.modules_dir/f"Van-{name}.sgmodule") for name in
        ("Base","YouTube","Enhance","Enhance-AntiFake","Enhance-UrlClean","WeatherKit")}
app_mod_names = []
apps_dir = args.modules_dir / "modules" / "apps"
assert apps_dir.is_dir(), "modules/apps directory is required"
for app_path in sorted(apps_dir.glob("Van-App-*.sgmodule")):
    key = app_path.stem.removeprefix("Van-")
    mods[key] = read(app_path)
    app_mod_names.append(key)
scenes = {name:read(args.scenes_dir/f"configs/{name}.conf") for name in ("在家","出门","出境")}
granular = ("Base", *app_mod_names, "YouTube")
for name in granular:
    for rule in mods[name]["Rule"]:
        if re.search(r",(?:DIRECT|PROXY)(?:,|$)",rule):
            assert rule in exits, (name,rule)


@cache
def parse(line):
    if line.startswith("AND,"):
        return [a.split(",")[:2] for a in re.findall(r"\(([^()]+)\)",line)], line.rsplit(",",1)[1]
    parts = line.split(",")
    return [parts[:2]], parts[1 if parts[0]=="FINAL" else 2]


@cache
def hits(name, host, proto, port, ip):
    group = mods.get(name) or scenes[name]

    def match(kind, value):
        if kind == "DOMAIN": return host == value
        if kind == "DOMAIN-SUFFIX": return host == value or host.endswith("."+value)
        if kind == "DOMAIN-KEYWORD": return value in host
        if kind == "PROTOCOL": return proto == value or (proto=="QUIC" and value=="UDP")
        if kind in ("DST-PORT","DEST-PORT"): return str(port)==value
        if kind in ("IP-CIDR","IP-CIDR6"): return ip and ip_address(ip) in ip_network(value, strict=False)
        return kind == "FINAL"

    result = []
    for rule in group["Rule"]:
        conditions, policy = parse(rule)
        if "OR,(" not in rule and "USER-AGENT" not in rule and all(match(*c) for c in conditions):
            result.append((policy, rule))
    return result


@cache
def paths(name, url, stage):
    section = "Script" if stage.startswith("http-") else stage
    return [line for line in mods[name][stage] if pattern(section,line).search(url)]


def kv(group, section):
    return {k.strip():v.strip() for k,v in (line.split("=",1) for line in group[section])}


def evaluate(scene, names, switches):
    enhance, weather = switches
    gen = kv(scenes[scene],"General")
    home = scene=="在家"
    abroad = scene=="出境"
    normal = "DIRECT" if abroad else "PROXY"
    hosts = sum((mods[n]["MITM"] for n in names),[])
    snapshot = []
    label = (scene,names,switches)
    enabled = set("Van-"+n for n in names) | {scene}

    def probe(case, target, policy=None, proto="TCP", port=443, ip=None, mitm=None, **expected):
        url = "https://"+target
        host = urlsplit(url).hostname or ""
        route = sum((hits(n,host,proto,port,ip) for n in (*names,scene)),[])
        first = route[0][0]
        decrypt = next((not h.startswith("-") for h in hosts if fnmatchcase(host,h.lstrip("-"))),False)
        matches = {stage:sum((paths(n,url,stage) for n in names),[]) for stage in stages}
        observed = {s:rows[0] for s,rows in matches.items() if rows}
        snapshot.append((case,route[0],decrypt,matches))
        ok = (first==policy if policy else not first.startswith("REJECT"))
        ok &= mitm is None or decrypt==mitm
        if case != "observe":
            # Distinct terminal rewrites are suspect. The MapKit overlap is
            # checked separately by applying its first rewrite to a fixed point.
            if len(matches["URL Rewrite"]) > 1 and case != "A05":
                ok &= len({r.split(maxsplit=1)[1] for r in matches["URL Rewrite"]}) == 1
            ok &= not (matches["Map Local"] and matches["URL Rewrite"])
            ok &= set(observed)==set(expected)
            for stage, token in expected.items():
                ok &= token in observed.get(stage,"")
            if expected:
                ok &= decrypt
        totals[case] += 1
        if not ok:
            errors[case] += 1
        if args.trace or not ok and errors[case] <= 2:
            def refs(lines):
                return [(m,n) for line in lines for m,n in locations[line] if m in enabled]
            print("TRACE" if ok else "FAIL",label,case,host,proto,port,first,decrypt,
                  refs([r for _,r in route]),{s:refs(rows) for s,rows in matches.items() if rows})
        return observed

    host_map = kv(scenes[scene],"Host")
    if abroad:
        assert "*.ls.apple.com" in gen["skip-proxy"]
    doc_nets = (ip_network("192.0.2.0/24"), ip_network("198.51.100.0/24"), ip_network("203.0.113.0/24"))
    for alias_host, alias_ip in host_map.items():
        ip_obj = ip_address(alias_ip)
        assert (alias_host in gen["skip-proxy"]) == home
        probe("NAS",alias_host,"DIRECT" if home else "TAILSCALE",port=18080,mitm=False)
        if not any(ip_obj in net for net in doc_nets):
            excluded = any(ip_obj in ip_network(x.strip()) for x in gen["tun-excluded-routes"].split(","))
            assert excluded == home
            probe("NAS","","DIRECT" if home else "TAILSCALE",port=18081,ip=alias_ip)
    probe("NAS","device.example-tailnet.ts.net","TAILSCALE",port=3000,mitm=False)
    for rule in scenes["在家"]["Rule"]:
        if ",TAILSCALE" in rule and rule.startswith(("DOMAIN,","IP-CIDR")):
            value = rule.split(",")[1].split("/")[0]
            domain = rule.startswith("DOMAIN,")
            probe("NAS",value if domain else "","TAILSCALE",port=18081,ip=None if domain else value,mitm=False)
    probe("NAS","controlplane.tailscale.com","DIRECT",mitm=False)
    ai_policy = "AI" if abroad else "AI-US"
    for host in ("api.openai.com","claude.ai","gemini.google.com",
                 "muse.ai","api.meta.ai","genai-hatch-realtime.facebook.com",
                 "api.x.ai","grok.com","grok.x.com","api.cursor.com","anysphere.co","challenges.cloudflare.com"):
        expected_pol = hits(scene,host,"TCP",443,None)[0][0]
        assert expected_pol == ai_policy, (scene,host,expected_pol,ai_policy)
        probe("AI",host,ai_policy,mitm=False)
    for host,port,policy in [("imap.gmail.com",993,"AI-US"),("smtp.gmail.com",587,"Mail-SMTP")]:
        probe("Mail",host,"DIRECT" if abroad else policy,port=port,mitm=False)
    for host in ("safebrowsing.googleapis.com","proxy.safebrowsing.apple","safebrowsing.g.applimg.com","safebrowsing.urlsec.qq.com"):
        probe("A01",host,hits(scene,host,"TCP",443,None)[0][0],mitm=False)
    for host in ("bsbsb.top","app.tubemaxapp.com"):
        probe("D3",host,hits(scene,host,"TCP",443,None)[0][0],mitm=False)
    for ip_addr in ("8.210.3.170","47.75.72.47"):
        probe("D3","",hits(scene,"","TCP",443,ip_addr)[0][0],ip=ip_addr,mitm=False)
    for host in ("activate.adobe.com","lm.licenses.adobe.com","apd-pcdnwxlogin.teg.tencent-cloud.net","qiyukf.com","yunxinfw.com"):
        probe("D4",host,hits(scene,host,"TCP",443,None)[0][0],mitm=False)
    probe("ads","adimg.uve.weibo.com/splash.jpg","REJECT")
    for host in ("eventflow.citrolabs.ai","o4511212523159552.ingest.us.sentry.io"):
        probe("ads",host,"REJECT",mitm=False)
    for host in ("open.weixin.qq.com","pay.weixin.qq.com","mpay.meituan.com/resource/index.html",
                 "raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/Van-Base.sgmodule",
                 "manga.bilibili.com/twirp/comic.v1.Comic/Flash",
                 "lite.ego.app","api.citrolabs.ai","app.citrolabs.ai","sync.citrolabs.ai",
                 "sentry.io","o999999.ingest.us.sentry.io",
                 "update.citrolabs.ai","variations.ego.app","survey.ego.app"):
        probe("business",host,mitm=False)
    probe("Enhance","weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi",
          mitm=enhance,**({"http-response":"wechat_unblock.js"} if enhance else {}))
    probe("Enhance-AntiFake","www.abbyychina.com/",
          mitm=enhance,**({"URL Rewrite":"302"} if enhance else {}))
    probe("Enhance-UrlClean","www.bilibili.com/video/BV1xx411c7mD?vd_source=abc",
          mitm=enhance,**({"http-request":"link_redirect.js"} if enhance else {}))
    for path in ("openscreen","appstatus"):
        for q in ("ad","ad=1","city=1&ad","ad&x=1","city=1&ad=1","address=1","city=1&addressId=2","admin","k=ad"):
            block = re.search(r"(?:^|&)ad(?:[=&]|$)",q)
            probe("A03","wmapi.meituan.com/api/v7/"+path+"?"+q,**({"URL Rewrite":"reject-200"} if block else {}))
    probe("A04","common.diditaxi.com.cn/common/v1/usercenter/me",**{"Body Rewrite":"catch $original"})
    probe("A04","acs.m.goofish.com/gw/mtop.taobao.idle.trade.full.info/1.0/",mitm=True)
    probe("A10","weatherkit.apple.com/api/v1/other?ids=10,2",normal,mitm=weather)
    probe("A10","weatherkit.apple.com","REJECT-NO-DROP" if weather else normal,"QUIC",mitm=weather)
    for host in ("weather-analytics-events.apple.com","tthr.apple.com","tether.edge.apple"):
        probe("A10",host,"REJECT" if weather else hits(scene,host,"TCP",443,None)[0][0],mitm=False)
    for wk_ver in ("v2","v3"):
        probe("A10",f"weatherkit.apple.com/api/{wk_ver}/weather/zh-CN/39.9/116.4?dataSets=currentWeather",normal,mitm=weather,
              **({"http-response":"WeatherKit.weather.response"} if weather else {}))
    for wk_ver in ("v1","v4"):
        probe("A10",f"weatherkit.apple.com/api/{wk_ver}/weather/zh-CN/39.9/116.4",normal,mitm=weather)
    probe("A10","weatherkit.apple.com/api/v1/availability/39.9/116.4?country=CN",normal,mitm=weather,
          **({"http-response":"WeatherKit.availability.response"} if weather else {}))
    probe("A10","weatherkit.apple.com/api/v1/airQualityScale/en",normal,mitm=weather,
          **({"http-request":"WeatherKit.airQualityScale.request"} if weather else {}))
    probe("QUIC","edith.xiaohongshu.com","REJECT-NO-DROP","QUIC")
    probe("QUIC","api.pinduoduo.com","REJECT-NO-DROP","QUIC")
    for value, kind in [("10,2","api"),("-1.1,-2","api"),("abc-123456789","html"),("",None),("1,2x",None),("x-123456789z",None)]:
        for key in ("ids=","x=1&ids=","otherids="):
            match = weather and kind and key!="otherids="
            probe("A10","weatherkit.apple.com/api/v1/weatherAlerts?"+key+value,normal,mitm=weather,
                  **({"http-request":"weatherAlerts."+kind+"."} if match else {}))
    yt = "youtubei.googleapis.com/youtubei/v1/"
    probe("YT",yt+"player?alt=proto",normal,**{"http-response":"youtube.response"})
    probe("YT",yt+"log_event?alt=proto",normal,**{"http-request":"youtube.request.log_event","http-response":"youtube.response.telemetry"})
    probe("YT",yt+"config?alt=proto",normal,**{"http-response":"max-size=65536"})
    probe("YT","youtubei.googleapis.com","REJECT-NO-DROP","UDP")
    probe("YT","rr1.googlevideo.com","REJECT-NO-DROP","QUIC")
    probe("YT","rr1.googlevideo.com",normal)
    for host in ("video.twimg.com","pbs.twimg.com","prod-fastly-us-west-2.video.pscp.tv","x.com","api.twitter.com"):
        probe("X",host,normal,mitm=False)
        probe("X",host,"DIRECT" if abroad else "REJECT-NO-DROP","QUIC",mitm=False)
    for host in ("syndication.twitter.com","syndication-o.twitter.com"):
        probe("X",host,normal,mitm=False)
    probe("playback","api5-normal-c-hl.amemv.com/aweme/v1/play/",mitm=False)
    probe("subscription","raw.githubusercontent.com/VanXQ/sr-moudules/codex/scene-configs/configs/test.conf",mitm=False)
    for target, script in (
        ("aweme.snssdk.com/aweme/v1/feed/", "douyin-adblock"),
        ("poplayer.template.alibaba.com/a.json", "taobao"),
        ("m.pinduoduo.net/mdkd/package?from_app_scan=1", "pinduoduo"),
        ("bootpreload.uve.weibo.com/v2/ad/preload", "weibo_launch"),
        ("api.weibo.cn/2/statuses/friends/timeline", "weibo_main"),
        ("edith.xiaohongshu.com/api/sns/v6/homefeed", "xiaohongshu"),
        ("api.m.jd.com/client.action?functionId=getSplash", "jd"),
        ("api.m.jd.com/client.action?functionId=startup", "jd"),
    ):
        probe("scripts", target, **{"http-response":"/"+script+".js"})
    probe("JD-boundary","api.m.jd.com/client.action?functionId=start&client=apple",**{"URL Rewrite":"reject-200","http-response":"jd.js"})
    for target in ("edith.xiaohongshu.com/api/sns/v2/system_service/splash_config","wmapi.meituan.com/api/v7/startpicture?fixture=1",
                   "m.ctrip.com/restapi/soa2/13916/scjson/tripAds","bootrealtime.uve.weibo.com/v2/ad/realtime?fixture=1"):
        observed = probe("observe",target)
        if target.startswith("edith."):
            assert "xiaohongshu.js" in observed["http-response"] and "URL Rewrite" not in observed
    return snapshot


totals, errors = Counter(), Counter()
passed = 0
for scene in scenes:
    for switches in product((False,True),repeat=2):
        extra = (("Enhance","Enhance-AntiFake","Enhance-UrlClean") if switches[0] else ()) + (("WeatherKit",) if switches[1] else ())
        before = errors.total()
        evaluate(scene,granular+extra,switches)
        passed += before==errors.total()
print("未覆盖",dict(unknown),"DNS, TLS, client cross-stage order; observe = D6")
for name,total in totals.items():
    print(name, f"{total-errors[name]}/{total}")
print(f"{passed}/12 groups verified (granular modular truth)")
raise SystemExit(bool(errors.total()))
