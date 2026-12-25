#!/usr/bin/env python3
"""Phase 9 performance measurement — read-only analysis of the 4 module files.
Writes JSON results to Audit/phase9-measure.json for the report.
Does NOT modify any module, build.py or check.py.
"""
import json, re, hashlib, os, sys
from collections import Counter, defaultdict

WS = os.path.expanduser("~/workspace/shadowrocket-module")
FILES = {
    "Base": "Van-Base.sgmodule",
    "AppCleanup": "Van-AppCleanup.sgmodule",
    "YouTube": "Van-YouTube.sgmodule",
    "Collection": "Van-ADBlock.sgmodule",
}

SECTIONS = ["Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite",
            "Script", "Map Local", "MITM", "Argument"]

def parse(path):
    """Return dict section -> list of raw lines (non-empty, non-comment)."""
    secs = defaultdict(list)
    cur = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            m = re.match(r"^\[(.+)\]$", s)
            if m:
                cur = m.group(1)
                continue
            if cur:
                secs[cur].append(line)
    return secs

def section_lines(path):
    """Return dict section -> list of ALL lines incl comments/blank, for exact counts."""
    secs = defaultdict(list)
    cur = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            m = re.match(r"^\[(.+)\]$", line.strip())
            if m:
                cur = m.group(1)
                continue
            if cur is not None:
                secs[cur].append(line)
    return secs

def count_mitm(lines):
    hosts = []
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if s.lower().startswith("hostname"):
            # hostname = a,b,c  (may span? assume single line; check continuation)
            rhs = s.split("=", 1)[1]
            hosts += [h.strip() for h in rhs.split(",") if h.strip()]
    return hosts

def main():
    out = {"modules": {}, "collection": {}}
    all_secs = {}
    for name, fn in FILES.items():
        path = os.path.join(WS, fn)
        data = open(path, "rb").read()
        secs = parse(path)
        secs_all = section_lines(path)
        mitm = count_mitm(secs.get("MITM", []))
        # Rule action breakdown
        rule_actions = Counter()
        rule_types = Counter()
        for ln in secs.get("Rule", []):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            parts = [p.strip() for p in s.split(",")]
            rule_types[parts[0]] += 1
            rule_actions[parts[-1]] += 1
        # URL Rewrite action breakdown: pattern may contain commas; anchor on known tail actions
        UR_ACTIONS = ["reject-200", "reject-dict", "reject-img", "reject-array",
                      "reject", "302", "307"]
        ur_actions = Counter()
        ur_unmatched = []
        for ln in secs.get("URL Rewrite", []):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            m = re.search(r"\s+-\s*(reject-200|reject-dict|reject-img|reject-array|reject)\s*$", s)
            if m:
                ur_actions[m.group(1)] += 1
            else:
                # 302 with target URL: pattern target 302
                m2 = re.search(r"\s+(302|307)\s*$", s)
                if m2:
                    ur_actions[m2.group(1) + " (with target)"] += 1
                else:
                    ur_unmatched.append(s[:120])
        # Script types
        script_types = Counter()
        for ln in secs.get("Script", []):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            parts = [p.strip() for p in s.split(",")]
            # format: name = type,pattern,script-path,...
            if "=" in s:
                rhs = s.split("=", 1)[1]
                script_types[rhs.split(",")[0].strip()] += 1
        out["modules"][name] = {
            "file": fn,
            "lines": data.count(b"\n") + (0 if data.endswith(b"\n") else 1),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "counts": {k: len([l for l in v if l.strip() and not l.strip().startswith("#")])
                       for k, v in secs.items()},
            "counts_raw_incl_comments": {k: len(v) for k, v in secs_all.items()},
            "rule_types": dict(rule_types),
            "rule_actions": dict(rule_actions),
            "urlrewrite_actions": dict(ur_actions),
            "urlrewrite_unmatched": ur_unmatched[:10],
            "script_types": dict(script_types),
            "mitm_count": len(mitm),
            "mitm_hosts": mitm,
        }
        all_secs[name] = secs
    json.dump(out, open(os.path.join(WS, "Audit/phase9-measure.json"), "w"),
              ensure_ascii=False, indent=1)
    # human-readable summary
    for name, m in out["modules"].items():
        print(f"== {name} ({m['file']}) lines={m['lines']} bytes={m['bytes']}")
        print("   counts:", m["counts"])
        print("   rule_types:", m["rule_types"])
        print("   rule_actions:", m["rule_actions"])
        print("   urlrw_actions:", m["urlrewrite_actions"])
        print("   urlrw_unmatched:", len(m.get("urlrewrite_unmatched", [])))
        print("   script_types:", m["script_types"])
        print("   mitm:", m["mitm_count"])

if __name__ == "__main__":
    main()
