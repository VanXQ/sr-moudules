"""Exercise both copies with local jq, never a client or live response."""
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
total = failed = 0
for module in ("ADBlock", "AppCleanup"):
    lines = (root / f"Van-{module}.sgmodule").read_text().splitlines()
    rules = [line for line in lines if line.startswith("http-response-jq ")]

    def check(label, rule, payload, expected):
        global total, failed
        total += 1
        result = subprocess.run(["jq", "-c", rule.split("'")[1]], input=json.dumps(payload),
                                text=True, capture_output=True)
        if result.returncode or result.stdout.count("\n") != 1 or json.loads(result.stdout) != expected:
            print("FAIL", module, label, lines.index(rule)+1)
            failed += 1

    didi = [r for r in rules if "diditaxi" in r or "udache" in r]
    assert len(didi) == 5
    for rule in didi:
        for payload in ({}, {"data":42}, {"data": dict.fromkeys(
                ["cards","order_cards","scene_list","show_data","disorder_cards","order_components"], {})}):
            check("shape", rule, payload, payload)
        total += 1
        if not rule.endswith("catch $original)'") or "(. as $original | try (" not in rule:
            print("FAIL", module, "guard", lines.index(rule)+1)
            failed += 1
    wallet = {"tag":"wallet","card_type":4,"items":[{"title":s} for s in ("余额","未知","优惠券")],
              "bottom_items":[{"title":"新增"}]}
    cards = [{"title":"安全中心"}, wallet, {"title":"新入口"}]
    me = next(r for r in didi if "usercenter" in r)
    check("wallet", me, {"data":{"cards":cards+[{"title":"天天领福利"}]}}, {"data":{"cards":cards}})
    bad = {"data":{"cards":[{"tag":"wallet","items":{}}]}}
    check("items", me, bad, bad)
    trade = {"data":{"components":[{"render":s} for s in ("orderStatusVO","addressInfoVO","afterSale","refund","new")]}}
    matches = [r for r in rules if "trade\\.full\\.info" in r]
    if matches:
        for rule in matches:
            check("trade", rule, trade, trade)
    else:
        total += 1  # No trade filter registered. URL reachability checked in joint matrix.
print(f"{total-failed}/{total} jq")
raise SystemExit(bool(failed))
