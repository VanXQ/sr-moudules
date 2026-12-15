#!/usr/bin/env python3
"""Phase 9 item 5: script trigger surface.
Parses [Script] entries from all 4 module files; for each script file checks
for response-body size guards (in-file length checks / early returns).
Writes compact tables to Audit/phase9-scripts.txt. Read-only.
"""
import json, os, re
from collections import defaultdict

WS = os.path.expanduser("~/workspace/shadowrocket-module")

def parse_sections(path):
    secs, cur = defaultdict(list), None
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        s = line.strip()
        mm = re.match(r"^\[(.+)\]$", s)
        if mm:
            cur = mm.group(1)
            continue
        if cur and s and not s.startswith("#"):
            secs[cur].append(line)
    return secs

def parse_script_entry(line):
    name, rhs = line.split("=", 1)
    fields = {}
    # split on commas not inside quotes
    parts, buf, inq = [], "", False
    for ch in rhs:
        if ch == '"':
            inq = not inq
        if ch == "," and not inq:
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    parts.append(buf)
    for p in parts:
        p = p.strip()
        if "=" in p:
            k, v = p.split("=", 1)
            fields[k.strip()] = v.strip()
        else:
            fields.setdefault("_bare", []).append(p)
    return name.strip(), fields

out = []
rows = []
for fname in ["Van-ADBlock.sgmodule", "Van-Base.sgmodule",
              "Van-AppCleanup.sgmodule", "Van-YouTube.sgmodule"]:
    secs = parse_sections(os.path.join(WS, fname))
    for l in secs.get("Script", []):
        name, f = parse_script_entry(l)
        typ = f.get("type", "?")
        pat = f.get("pattern", "?")
        rb = f.get("requires-body", "-")
        ms = f.get("max-size", "-")
        to = f.get("timeout", "-")
        sp = f.get("script-path", "?")
        base = os.path.basename(sp)
        rows.append({"module": fname.replace("Van-", "").replace(".sgmodule", ""),
                     "name": name, "type": typ, "pattern": pat,
                     "requires_body": rb, "max_size": ms, "timeout": to,
                     "file": base})
out.append(f"Script entries: {len(rows)} (collection file)")
for r in rows:
    if r["module"] != "ADBlock":
        continue
    out.append(f"- [{r['type']}] {r['name']} | file={r['file']} | "
               f"requires-body={r['requires_body']} max-size={r['max_size']} "
               f"timeout={r['timeout']}")
    out.append(f"    pattern: {r['pattern'][:200]}")

# in-file body-size guards per script
out.append("")
out.append("In-file body-size guards (grep over script source):")
for fn in sorted(os.listdir(os.path.join(WS, "scripts"))):
    if not fn.endswith(".js"):
        continue
    text = open(os.path.join(WS, "scripts", fn), encoding="utf-8").read()
    guards = []
    for pat, label in [
        (r"body.{0,40}\.length\s*(>|>=|<|<=|===|==)", "body.length compare"),
        (r"\.length\s*>\s*[\d_]+", "length > N"),
        (r"MAX\w*\s*=\s*[\d_]+", "MAX const"),
        (r"2097152|1048576|5242880|1000000", "size literal"),
        (r"bodyBytes.{0,30}\.length", "bodyBytes.length"),
        (r"if\s*\(\s*!?\s*\$?response\.body", "empty-body early return"),
        (r"\$response\.body\s*\.length", "$response.body.length"),
        (r"body\.length\s*===?\s*0", "zero-length check"),
    ]:
        for m in re.finditer(pat, text):
            guards.append(f"{label}: …{text[max(0,m.start()-40):m.end()+40].replace(chr(10),' ')}…")
    # JSON.parse safety: try/catch presence
    has_try = "try" in text and "catch" in text
    has_json_parse = "JSON.parse" in text
    out.append(f"--- {fn} ({len(text)} bytes): try/catch={has_try} "
               f"JSON.parse={has_json_parse} guards={len(guards)}")
    for g in guards[:6]:
        out.append(f"    {g[:220]}")

# which scripts can run on large bodies: max-size=-1/0 or no max-size
out.append("")
out.append("Large-body exposure (module-level max-size):")
for r in rows:
    if r["module"] != "ADBlock":
        continue
    ms = r["max_size"]
    flag = ""
    if ms in ("-1", "0", "-"):
        flag = " <-- NO SIZE CAP at module level"
    elif ms.isdigit() and int(ms) > 2097152:
        flag = " <-- cap above 2 MiB"
    out.append(f"- {r['name']} ({r['file']}): max-size={ms}{flag}")

open(os.path.join(WS, "Audit/phase9-scripts.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out[:60]))
print(f"... total {len(out)} lines written to Audit/phase9-scripts.txt")
json.dump(rows, open(os.path.join(WS, "Audit/phase9-scripts.json"), "w"),
          ensure_ascii=False, indent=1)
