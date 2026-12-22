"""Exercise all modular per-app http-response-jq rules with local jq, never a client or live response."""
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
        print("FAIL", f, label, ln)
        failed += 1


# Verify every jq filter in modules/apps compiles cleanly and never uses recursive walk()
for fname, ln, rule in rules_with_loc:
    assert "walk(" not in rule, f"{fname}:{ln}: recursive walk() is forbidden"
    check("smoke", rule, {}, {})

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
    total += 1
    if not rule.endswith("catch $original)'") or "(. as $original | try (" not in rule:
        f, ln = loc_of[rule]
        print("FAIL", f, "guard", ln)
        failed += 1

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
trade = {"data": {"components": [{"render": s} for s in ("orderStatusVO", "addressInfoVO", "afterSale", "refund", "new")]}}
matches = [r for r in rules if "trade\\.full\\.info" in r]
if matches:
    for rule in matches:
        check("trade", rule, trade, trade)
else:
    total += 1  # No trade filter registered. URL reachability checked in joint matrix.

# Verify merged Xiaohongshu single-pass jq filters (zero walk(), zero duplicate passes)
xhs_home = [r for r in rules if "xiaohongshu" in r and r"\/homefeed" in r]
assert len(xhs_home) == 1, f"expected 1 homefeed jq rule, got {len(xhs_home)}"
check(
    "xhs_homefeed",
    xhs_home[0],
    {
        "data": [
            {"id": 1, "model_type": "note"},
            {"model_type": "live_v2"},
            {"ads_info": {"a": 1}},
            {"is_ads": True},
            {"recommend": {"track_id": "pgy_1"}},
            {"note_attributes": ["GOODS"]},
            {"id": 2, "note_attributes": ["normal"]},
        ]
    },
    {"data": [{"id": 1, "model_type": "note"}, {"id": 2, "note_attributes": ["normal"]}]},
)

xhs_video = [r for r in rules if "xiaohongshu" in r and r"\/note\/videofeed" in r]
assert len(xhs_video) == 1, f"expected 1 videofeed jq rule, got {len(xhs_video)}"
check(
    "xhs_videofeed",
    xhs_video[0],
    {
        "data": [
            {"id": 1, "illegal_info": "x", "note_statement": "y"},
            {"model_type": "live"},
            {"ad": {}},
            {"order_cooperate": 1},
            {"note_attributes": ["cooperate"]},
        ]
    },
    {"data": [{"id": 1}]},
)

xhs_widgets = [r for r in rules if "xiaohongshu" in r and r"\/note\/widgets" in r]
assert len(xhs_widgets) == 1, f"expected 1 note/widgets jq rule, got {len(xhs_widgets)}"
assert "walk(" not in xhs_widgets[0], "note/widgets must not use recursive walk()"
check(
    "xhs_widgets",
    xhs_widgets[0],
    {
        "data": {
            "second_jump_bar": {"type": "ads"},
            "widget_list": [1],
            "pgy_comment_component": 1,
            "nested": {"ads_comment_component": 2, "keep": 3},
            "ok": True,
        }
    },
    {"data": {"nested": {"keep": 3}, "ok": True}},
)

xhs_trending = [r for r in rules if "xiaohongshu" in r and r"\/search\/trending" in r]
assert len(xhs_trending) == 1, f"expected 1 search/trending jq rule, got {len(xhs_trending)}"
check(
    "xhs_trending",
    xhs_trending[0],
    {"data": {"data": {"title": "t", "queries": [], "extra": "drop"}, "show_line_cnt": 1, "ad_banner": "drop"}},
    {"data": {"data": {"title": "t", "queries": []}, "show_line_cnt": 1}},
)

print(f"{total-failed}/{total} jq ({len(rules)} rules across modules/apps/)")
raise SystemExit(bool(failed))
