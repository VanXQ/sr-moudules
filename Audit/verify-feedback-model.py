"""Regression probes for first route and independent HTTP stages."""
from pathlib import Path
from collections import defaultdict


source = Path(__file__).with_name("verify-iphone-feedback.py")
model = {"__file__": str(source)}
exec(compile(source.read_text().split("raise SystemExit")[0], str(source), "exec"), model)
url = "https://example.org/test"
failed = []
for policy in ("DIRECT","PROXY","REJECT"):
    rules = [f"DOMAIN,example.org,{policy}", "DOMAIN-SUFFIX,example.org,REJECT"]
    if bool(model["block_matches"](url,defaultdict(list,Rule=rules))) != (policy=="REJECT"):
        failed.append(policy)
for stage,line in [("Body Rewrite","http-response-jq ^https://example '[.]'"),
                   ("Header Rewrite","^https://example header-del Test")]:
    if not model["block_matches"](url,defaultdict(list,{stage:[line]})):
        failed.append(stage)
print(f"{5-len(failed)}/5 feedback probes",failed)
raise SystemExit(bool(failed))
