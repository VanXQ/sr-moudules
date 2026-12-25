#!/usr/bin/env python3
"""Phase 9 item 2: re-derive order dependencies from build.log drop records
(pre-dedup state) + current module files. Read-only; prints JSON summary.
"""
import json, re, os
from collections import Counter, defaultdict

WS = os.path.expanduser("~/workspace/shadowrocket-module")
LOG = open(os.path.join(WS, "build.log"), encoding="utf-8").read().splitlines()

# --- parse Phase 8 drop records (only the block after '=== Phase 8 build') ---
p8 = LOG[LOG.index(next(l for l in LOG if l.startswith("=== Phase 8 build"))):]

rule_drops = []   # (line, parent_type, parent_val, module)
urlrw_drops = []  # (dropped_line, kept_line)
for l in p8:
    m = re.match(r"\s+- \[Rule\] drop covered: (.+?)  \(parent (\w+) (.+?), same action, module (\w+)\)", l)
    if m:
        rule_drops.append((m.group(1), m.group(2), m.group(3), m.group(4)))
    m2 = re.match(r"\s+- \[URL Rewrite\] drop dup: (.+?)  \(kept first: (.+?)\)$", l)
    if m2:
        urlrw_drops.append((m2.group(1), m2.group(2)))

print(f"Rule drops parsed: {len(rule_drops)}")
print("  parent types:", Counter(d[1] for d in rule_drops))
print("  modules:", Counter(d[3] for d in rule_drops))

# --- reconstruct pre-dedup Rule set per module from current files + drops ---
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

mod_files = {"Base": "Van-Base.sgmodule", "App": "Van-AppCleanup.sgmodule",
             "YouTube": "Van-YouTube.sgmodule"}
cur_rules = {}   # module -> set of rule lines
for mod, fn in mod_files.items():
    cur_rules[mod] = set(parse_sections(os.path.join(WS, fn)).get("Rule", []))

# pre-dedup Rule set per module = current + dropped (module from log)
pre_rules = {m: set(v) for m, v in cur_rules.items()}
for line, pt, pv, mod in rule_drops:
    pre_rules[mod].add(line)

def rule_tva(l):
    p = l.split(",")
    if len(p) < 3 or p[0].strip().upper() not in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
        return None, None, None
    return p[0].strip().upper(), p[1].strip(), p[2].strip().upper()

# Independent coverage check: for each dropped line, is there a same-action,
# same-module parent in the pre-dedup set?
suf, dom, keyd = {}, {}, {}
for mod, lines in pre_rules.items():
    for l in lines:
        t, v, a = rule_tva(l)
        if t == "DOMAIN-SUFFIX":
            suf.setdefault(v, set()).add((a, mod))
        elif t == "DOMAIN":
            dom.setdefault(v, set()).add((a, mod))
        elif t == "DOMAIN-KEYWORD":
            keyd.setdefault(v, set()).add((a, mod))

def parent_of(l, mod):
    t, v, a = rule_tva(l)
    if t == "DOMAIN-SUFFIX":
        for p, pairs in suf.items():
            if p != v and (v == p or v.endswith("." + p)) and (a, mod) in pairs:
                return ("SUFFIX", p)
    elif t == "DOMAIN":
        for p, pairs in suf.items():
            if (v == p or v.endswith("." + p)) and (a, mod) in pairs:
                return ("SUFFIX", p)
    elif t == "DOMAIN-KEYWORD":
        for w, pairs in keyd.items():
            if w != v and w in v and (a, mod) in pairs:
                return ("KEYWORD", w)
    return None

bad = []
for line, pt, pv, mod in rule_drops:
    p = parent_of(line, mod)
    if p is None:
        bad.append(("NO-PARENT", line, mod))
    elif p != (pt, pv):
        bad.append(("PARENT-MISMATCH", line, mod, p, (pt, pv)))
print(f"Rule drops re-verified: {len(rule_drops)-len(bad)}/{len(rule_drops)} OK")
for b in bad:
    print("  !!", b)

# Cross-module check: could any dropped line ALSO be covered by a parent in a
# DIFFERENT module (i.e. would deleting it break the other module)? Check parents
# in other modules with same action.
cross_cover = []
for line, pt, pv, mod in rule_drops:
    t, v, a = rule_tva(line)
    others = set()
    if t in ("DOMAIN-SUFFIX", "DOMAIN"):
        for p, pairs in suf.items():
            if (v == p or v.endswith("." + p)) and any(aa == a and mm != mod for aa, mm in pairs):
                others.add(("SUFFIX", p))
    if t == "DOMAIN-KEYWORD":
        for w, pairs in keyd.items():
            if w != v and w in v and any(aa == a and mm != mod for aa, mm in pairs):
                others.add(("KEYWORD", w))
    if others:
        cross_cover.append((line, mod, sorted(others)))
print(f"Rule drops also covered by a DIFFERENT module parent: {len(cross_cover)}")
for c in cross_cover:
    print("  ", c)

# --- URL Rewrite groups: re-derive from pre-dedup state ---
def urlrw_split(line):
    if " - " in line:
        i = line.index(" - ")
        return line[:i], line[i:]
    m = re.search(r"\s+https?://\S+", line)
    if m:
        return line[:m.start()], line[m.start():]
    return line, ""

def urlrw_norm(pat):
    s = pat
    flag_i = False
    while True:
        if s.startswith("(?i)"):
            flag_i = True
            s = s[4:]
        elif s.startswith("^"):
            s = s[1:]
        else:
            break
    s = s.replace("\\/", "/")
    if s.startswith("https?://"):
        proto = "https?"
    elif s.startswith("https://"):
        proto = "https"
    elif s.startswith("http://"):
        proto = "http"
    else:
        proto = "other"
    key = s.replace("https?://", "https://")
    if flag_i:
        key = key.lower()
    return key, flag_i, proto

def urlrw_action(line):
    pat, rest = urlrw_split(line)
    m = re.search(r"\s+-\s*(reject-200|reject-dict|reject-img|reject-array|reject)\s*$", line)
    if m:
        return m.group(1)
    m2 = re.search(r"\s+(302|307)\s*$", line)
    if m2:
        return m2.group(1)
    return "UNKNOWN:" + line[-40:]

cur_ur = {}
for mod, fn in mod_files.items():
    cur_ur[mod] = parse_sections(os.path.join(WS, fn)).get("URL Rewrite", [])
pre_ur = {m: list(v) for m, v in cur_ur.items()}
# dropped lines' module is not in the log line; recover it: the kept line's module
# is known (kept line is in current files); dropped line shares the group key,
# and build.py groups by (key, module), so dropped line's module == kept line's module.
kept_mod = {}
for mod, lines in cur_ur.items():
    for l in lines:
        kept_mod[l] = mod
unresolved = []
kept_by_prefix = {}
for mod, lines in cur_ur.items():
    for l in lines:
        kept_by_prefix.setdefault(l[:120], []).append((mod, l))
for d, k in urlrw_drops:
    if k in kept_mod:
        pre_ur[kept_mod[k]].append(d)
    else:
        cands = kept_by_prefix.get(k[:120], [])
        if len(cands) == 1:
            pre_ur[cands[0][0]].append(d)
        else:
            unresolved.append((d, k, len(cands)))
print(f"URL Rewrite drops placed into modules: {len(urlrw_drops)-len(unresolved)}/{len(urlrw_drops)}")
for u in unresolved:
    print("  !! unresolved kept line:", u[1][:120])

groups = defaultdict(list)  # (normkey) -> [(module, action, line)]
for mod, lines in pre_ur.items():
    for l in lines:
        pat, _ = urlrw_split(l)
        key, _, _ = urlrw_norm(pat)
        groups[key].append((mod, urlrw_action(l), l))

multi = {k: v for k, v in groups.items() if len(v) > 1}
print(f"Pre-dedup URL Rewrite norm groups with >1 line: {len(multi)}")
diff_action = {k: v for k, v in multi.items() if len({a for _, a, _ in v}) > 1}
same_action = {k: v for k, v in multi.items() if len({a for _, a, _ in v}) == 1}
print(f"  different-action groups: {len(diff_action)}; same-action groups: {len(same_action)}")
cross_mod = {k: v for k, v in multi.items() if len({m for m, _, _ in v}) > 1}
print(f"  cross-module groups: {len(cross_mod)}")
for k, v in cross_mod.items():
    print("  !! CROSS:", k[:100], [(m, a) for m, a, _ in v])

# reject-200-first vs reject-later pattern
r200_first = 0
order_detail = Counter()
for k, v in diff_action.items():
    acts = [a for _, a, _ in v]
    if acts[0] == "reject-200" and "reject" in acts[1:]:
        r200_first += 1
    order_detail[tuple(acts)] += 1
print(f"  groups with first=reject-200 and later reject: {r200_first}")
print("  action sequences:", dict(order_detail))

# Current files: any remaining multi-line norm groups?
cur_groups = defaultdict(list)
for mod, lines in cur_ur.items():
    for l in lines:
        pat, _ = urlrw_split(l)
        key, _, _ = urlrw_norm(pat)
        cur_groups[key].append((mod, urlrw_action(l)))
cur_multi = {k: v for k, v in cur_groups.items() if len(v) > 1}
print(f"Current files: remaining multi-line norm groups: {len(cur_multi)}")
for k, v in list(cur_multi.items())[:10]:
    print("   ", k[:100], v)

# Rule order deps remaining in current files: child with DIFFERENT action than
# covering parent (order-sensitive), per module and cross-module.
order_sensitive = []
for mod, lines in cur_rules.items():
    for l in lines:
        t, v, a = rule_tva(l)
        if t is None:
            continue
        # find any covering parent with different action, same or other module
        parents = []
        if t in ("DOMAIN-SUFFIX", "DOMAIN"):
            for p, pairs in suf.items():
                if (v == p or v.endswith("." + p)):
                    for aa, mm in pairs:
                        if aa != a:
                            parents.append(("SUFFIX", p, aa, mm))
        if t == "DOMAIN-KEYWORD":
            for w, pairs in keyd.items():
                if w != v and w in v:
                    for aa, mm in pairs:
                        if aa != a:
                            parents.append(("KEYWORD", w, aa, mm))
        if parents:
            order_sensitive.append((l, mod, parents))
print(f"Current files: order-sensitive Rule pairs (child action != parent action): {len(order_sensitive)}")
for o in order_sensitive:
    print("   ", o)

json.dump({
    "rule_drops": len(rule_drops),
    "rule_parent_types": dict(Counter(d[1] for d in rule_drops)),
    "rule_drop_modules": dict(Counter(d[3] for d in rule_drops)),
    "rule_reverify_bad": len(bad),
    "rule_cross_cover": len(cross_cover),
    "urlrw_multi_groups_pre": len(multi),
    "urlrw_diff_action_groups": len(diff_action),
    "urlrw_same_action_groups": len(same_action),
    "urlrw_cross_module_groups": len(cross_mod),
    "urlrw_r200_first": r200_first,
    "urlrw_action_sequences": {str(k): v for k, v in order_detail.items()},
    "urlrw_multi_groups_now": len(cur_multi),
    "rule_order_sensitive_now": len(order_sensitive),
}, open(os.path.join(WS, "Audit/phase9-order.json"), "w"), ensure_ascii=False, indent=1)
