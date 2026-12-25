#!/usr/bin/env python3
"""Phase 9 item 4: regex cost audit.
Extracts URL Rewrite patterns, Rule DOMAIN-KEYWORD values, and regex literals
from scripts; flags arbitrary-host regex, unanchored patterns, nested quantifiers.
Outputs Audit/phase9-regex.json + human summary. Read-only.
"""
import json, os, re
from collections import defaultdict, Counter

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

def urlrw_split(line):
    if " - " in line:
        i = line.index(" - ")
        return line[:i], line[i:]
    m = re.search(r"\s+https?://\S+", line)
    if m:
        return line[:m.start()], line[m.start():]
    return line, ""

def host_part(pat):
    """Host portion of a URL Rewrite pattern (between :// and next / or end)."""
    s = pat
    s = re.sub(r"^\(\?i\)", "", s)
    s = re.sub(r"^\^", "", s)
    m = re.search(r"https?\?://", s)
    if not m:
        m2 = re.search(r"https?://", s)
        if not m2:
            return None
        rest = s[m2.end():]
    else:
        rest = s[m.end():]
    host = re.split(r"[/\?#]", rest, 1)[0]
    return host

def has_nested_quantifier(pat):
    """Heuristic nested-quantifier detector: (?:...)+ / (...)* where the group
    body itself contains an unbounded quantifier over a class that can match
    the same chars as the group's continuation, or (x+)+ / (x*)* forms."""
    hits = []
    # group with quantifier whose body contains + or * on a token
    for m in re.finditer(r"\((?:\?:)?([^()]*)\)([+*])", pat):
        body, q = m.group(1), m.group(2)
        if re.search(r"[+*]", body):
            hits.append(f"group-quant {m.group(0)[:60]}")
    # (X+)+ / (X*)* direct nesting
    for m in re.finditer(r"\([^()]*[+*][^()]*\)[+*]", pat):
        hits.append(f"nested {m.group(0)[:60]}")
    # {n,m} on a quantified group, e.g. (...){1,4} where body has +/*
    for m in re.finditer(r"\((?:\?:)?([^()]*)\)\{(\d+),(\d*)\}", pat):
        body = m.group(1)
        if re.search(r"[+*?]", body):
            hits.append(f"bounded-repeat {m.group(0)[:60]}")
    # (?:[^X]+&)* style: quantified group with inner + and literal delimiter
    for m in re.finditer(r"\(\?:\[\^[^\]]+\]\+[^()]*\)\*", pat):
        hits.append(f"segment-repeat {m.group(0)[:60]}")
    return hits

def audit_patterns(lines, label):
    stats = Counter()
    flagged = {"arbitrary_host": [], "unanchored": [], "nested_quant": [],
               "http_plain": [], "long_pattern": []}
    for l in lines:
        pat, _ = urlrw_split(l)
        stats["total"] += 1
        hp = host_part(pat)
        if hp and re.search(r"(\.\*|\.\+|\.\+\?|\.\*\?)", hp):
            flagged["arbitrary_host"].append(l)
            stats["arbitrary_host"] += 1
        core = re.sub(r"^\(\?i\)", "", pat)
        if not core.startswith("^"):
            flagged["unanchored"].append(l)
            stats["unanchored"] += 1
        nq = has_nested_quantifier(pat)
        if nq:
            flagged["nested_quant"].append((l, nq))
            stats["nested_quant"] += 1
        if re.search(r"^\(\?i\)?\^?http://", pat):
            flagged["http_plain"].append(l)
            stats["http_plain"] += 1
        if len(pat) > 300:
            flagged["long_pattern"].append((l, len(pat)))
            stats["long_pattern"] += 1
    return stats, flagged

out = {}
for name, fn in {"Collection": "Van-ADBlock.sgmodule", "Base": "Van-Base.sgmodule",
                 "AppCleanup": "Van-AppCleanup.sgmodule",
                 "YouTube": "Van-YouTube.sgmodule"}.items():
    secs = parse_sections(os.path.join(WS, fn))
    stats, flagged = audit_patterns(secs.get("URL Rewrite", []), name)
    # DOMAIN-KEYWORD audit
    kw = []
    for l in secs.get("Rule", []):
        p = [x.strip() for x in l.split(",")]
        if len(p) >= 3 and p[0] == "DOMAIN-KEYWORD":
            kw.append(p[1])
    out[name] = {
        "urlrw_stats": dict(stats),
        "keyword_count": len(kw),
        "arbitrary_host_lines": flagged["arbitrary_host"],
        "unanchored_lines": flagged["unanchored"],
        "nested_quant_lines": [f[0] for f in flagged["nested_quant"]],
        "nested_quant_detail": [(f[0][:150], f[1]) for f in flagged["nested_quant"]],
        "http_plain_lines": flagged["http_plain"],
        "long_patterns": [(f[0][:120], f[1]) for f in flagged["long_pattern"]],
        "keywords": kw,
    }
    print(f"== {name}: URL Rewrite {dict(stats)}; DOMAIN-KEYWORD {len(kw)}")

# Script regex extraction
script_res = {}
for fn in sorted(os.listdir(os.path.join(WS, "scripts"))):
    if not fn.endswith(".js"):
        continue
    text = open(os.path.join(WS, "scripts", fn), encoding="utf-8").read()
    # regex literals: /.../flags  (heuristic: / not preceded by identifier-ish / division)
    lits = re.findall(r"(?<![\w$\)\]])/(?:\\.|[^/\\\n]){2,}/[gimsuy]*", text)
    # RegExp constructor
    ctors = re.findall(r"new RegExp\(([^)]{1,200})\)", text)
    # match()/replace()/test() with string patterns
    script_res[fn] = {"regex_literals": sorted(set(lits)), "regexp_ctors": ctors,
                      "bytes": len(text.encode()), "lines": text.count("\n") + 1}
    print(f"== script {fn}: {len(set(lits))} distinct regex literals, "
          f"{len(ctors)} RegExp(), {script_res[fn]['lines']} lines")
    for lit in sorted(set(lits)):
        nq = has_nested_quantifier(lit)
        if nq:
            print(f"   NESTED? {lit[:120]} -> {nq}")

out["scripts"] = script_res
json.dump(out, open(os.path.join(WS, "Audit/phase9-regex.json"), "w"),
          ensure_ascii=False, indent=1)
