"""Exercise all modular per-app http-response-jq rules with local jq, including adversarial fuzzing."""
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
apps_dir = root / "modules" / "apps"
total = failed = 0

rules_with_loc = []
for app_path in sorted(apps_dir.glob("Van-App-*.sgmodule")):
    for lineno, line in enumerate(app_path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("http-response-jq "):
            rules_with_loc.append((app_path.name, lineno, line))

rules = [r for _, _, r in rules_with_loc]
loc_of = {r: (f, ln) for f, ln, r in rules_with_loc}


def check(label, rule, payload, expected):
    global total, failed
    total += 1
    result = subprocess.run(
        ["jq", "-c", rule.split("'")[1]],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
    )
    if result.returncode or result.stdout.count("\n") != 1 or json.loads(result.stdout) != expected:
        f, ln = loc_of[rule]
        print("FAIL", f, label, ln, result.stderr.strip())
        failed += 1


# 1. Every jq filter must avoid walk(), wrap in try...catch $original, and pass adversarial fuzzing!
adversarial_payloads = [
    None,
    [],
    [1, 2, 3],
    "hello",
    42,
    {},
    {"data": None},
    {"data": "error"},
    {"data": [None, 1, "str", {"recommend": {"track_id": 123}, "note_attributes": "not_arr"}]},
    {"data": {"taskDetailList": [{"terminalConfig": "{broken_json"}]}},
    {"data": {"sections": [None, 1, {"template": 123, "data": {"clickParam": None}}]}},
    {"data": {"circleList": [None], "next": "bad"}},
    {"data": {"disorder_cards": {"top_banner_card": {"data": [None]}}}},
    {"data": {"scene_list": [None], "show_data": [None]}},
]

fuzz_total = 0
fuzz_failed = 0
for fname, ln, rule in rules_with_loc:
    assert "walk(" not in rule, f"{fname}:{ln}: recursive walk() is forbidden"
    assert "try (" in rule and "catch $original" in rule, f"{fname}:{ln}: missing try...catch $original fail-open guard"
    check("smoke", rule, {}, {})
    # Batch all 14 adversarial payloads in one jq invocation per rule for speed
    expr = rule.split("'")[1]
    batch_in = "\n".join(json.dumps(p) for p in adversarial_payloads)
    res = subprocess.run(["jq", "-c", expr], input=batch_in, text=True, capture_output=True)
    fuzz_total += len(adversarial_payloads)
    if res.returncode != 0 or len(res.stdout.splitlines()) != len(adversarial_payloads):
        fuzz_failed += 1
        failed += 1
        print(f"FAIL FUZZ {fname}:{ln}: rc={res.returncode} lines={len(res.stdout.splitlines())} err={res.stderr.strip()}")

# 2. Functional checks for Didi (5 rules)
didi = [r for r in rules if "diditaxi" in r or "udache" in r]
assert len(didi) == 5, f"expected 5 Didi jq rules, got {len(didi)}"
for rule in didi:
    for payload in (
        {},
        {"data": 42},
        {
            "data": dict.fromkeys(
                ["cards", "order_cards", "scene_list", "show_data", "disorder_cards", "order_components"], {}
            )
        },
    ):
        check("shape", rule, payload, payload)

wallet = {
    "tag": "wallet",
    "card_type": 4,
    "items": [{"title": s} for s in ("余额", "未知", "优惠券")],
    "bottom_items": [{"title": "新增"}],
}
cards = [{"title": "安全中心"}, wallet, {"title": "新入口"}]
me = next(r for r in didi if "usercenter" in r)
check("wallet", me, {"data": {"cards": cards + [{"title": "天天领福利"}]}}, {"data": {"cards": cards}})


def data(**values):
    return {"data": values}


check(
    "wallet promotion",
    me,
    data(cards=[dict(wallet, items=wallet["items"] + [{"title": "天天领福利"}])]),
    data(cards=[wallet]),
)


def core(nav):
    return data(
        order_cards={"nav_list_card": {"data": nav}},
        disorder_cards={"bottom_nav_list": {"data": [{"id": "home_page"}]}},
    )


nav = [{"nav_id": "bike"}]
check("core", next(r for r in didi if "homepage" in r), core(nav + [{"nav_id": "promo"}]), core(nav))
check(
    "scenes",
    next(r for r in didi if "pGetSceneList" in r),
    data(scene_list=[{"text": "优惠商城"}], show_data=[{"scene_ids": ["scene_coupon_mall", "other"]}]),
    data(scene_list=[], show_data=[{"scene_ids": ["other"]}]),
)


def banners(items):
    return data(disorder_cards={"top_banner_card": {"data": items}})


check(
    "banners",
    next(r for r in didi if "infoList" in r),
    banners([{"T": "yuentu_top_banner"}, {"T": "other"}]),
    banners([{"T": "other"}]),
)
check(
    "layout",
    next(r for r in didi if "pInTripLayout" in r),
    data(order_components=[{"name": "passenger_common_casper"}, {"name": "route"}]),
    data(order_components=[{"name": "route"}]),
)
bad = {"data": {"cards": [{"tag": "wallet", "items": {}}]}}
check("items", me, bad, bad)

# 3. Functional checks for remaining Xiaohongshu jq rules (16 rules; 6 hot overlapping rules migrated to xiaohongshu.js)
xhs_rules = [r for r in rules if "xiaohongshu" in r]
assert len(xhs_rules) == 16, f"expected 16 Xiaohongshu jq rules (6 migrated to JS), got {len(xhs_rules)}"

xhs_trending = next(r for r in xhs_rules if r"\/search\/trending" in r)
check(
    "xhs_trending",
    xhs_trending,
    {"data": {"data": {"title": "t", "queries": [], "extra": "drop"}, "show_line_cnt": 1, "ad_banner": "drop"}},
    {"data": {"data": {"title": "t", "queries": []}, "show_line_cnt": 1}},
)

xhs_local = next(r for r in xhs_rules if r"\/localfeed" in r)
check(
    "xhs_localfeed",
    xhs_local,
    {"data": [{"id": 1}, {"ads_info": {}}, {"is_ads": True}, {"note_attributes": ["pgy"]}]},
    {"data": [{"id": 1}]},
)

xhs_task = next(r for r in xhs_rules if r"\/usergrowth\/task\/query" in r)
check(
    "xhs_task_valid_fromjson",
    xhs_task,
    {"data": {"taskDetailList": [{"terminalConfig": '{"keep":1,"reminder":true}'}]}},
    {"data": {"taskDetailList": [{"terminalConfig": '{"keep":1}'}]}},
)
check(
    "xhs_task_broken_fromjson_failopen",
    xhs_task,
    {"data": {"taskDetailList": [{"terminalConfig": "{broken"}]}},
    {"data": {"taskDetailList": [{"terminalConfig": "{broken"}]}},
)

print(f"{total - failed}/{total} jq functional + {fuzz_total - fuzz_failed}/{fuzz_total} adversarial fuzz ({len(rules)} rules across modules/apps/)")
raise SystemExit(bool(failed))
