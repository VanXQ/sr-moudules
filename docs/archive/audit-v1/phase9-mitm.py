#!/usr/bin/env python3
"""Phase 9 item 3: MITM dead-host re-check, independent implementation.
Method mirrors build.py/check.py Phase 8 token matching (canonical copy there):
extract https-scheme host tokens from all non-MITM lines, then test each MITM
host for coverage. Also: how many MITM hosts are masked by a [Rule] REJECT
(connection-level block makes MITM moot at runtime -- dedup §5 claimed 62).
Read-only.
"""
import json, os, re
from collections import defaultdict

WS = os.path.expanduser("~/workspace/shadowrocket-module")
DOMAIN_RE = re.compile(r"[a-z0-9\-]+(?:\.[a-z0-9\-]+)+")

def expand_alternation(s):
    m = re.search(r"\((?:\?:)?([^()]*\|[^()]*)\)", s)
    if not m:
        return [s]
    out = []
    for alt in m.group(1).split("|"):
        out.extend(expand_alternation(s[:m.start()] + alt + s[m.end():]))
    return out

def hosts_from_line(line):
    s = line.replace("\\.", ".").replace("\\/", "/")
    m = re.search(r"(https?)\??://", s)
    if not m:
        return []
    scheme = m.group(1)
    rest = s[m.end():]
    hostpart = re.split(r"[/\s\'\",#]", rest, 1)[0].lstrip("^")
    if "?" in hostpart:
        ms = list(DOMAIN_RE.finditer(hostpart.lower()))
        if ms and ms[-1].end() <= hostpart.index("?"):
            hostpart = hostpart[:hostpart.index("?")]
    out = []
    for h in expand_alternation(hostpart):
        matches = list(DOMAIN_RE.finditer(h.lower()))
        if not matches:
            continue
        tail = matches[-1].group(0)
        prefix = h[:matches[-1].start()]
        plabels = re.findall(r"[a-z0-9]+", prefix)
        regex_junk = bool(re.search(r"[\.\*\?\+\[\]\(\)\{\}\|\\]", prefix))
        if not regex_junk and plabels:
            out.append(("".join(plabels) + "." + tail, False, scheme))
            out.append((tail, False, scheme))
        elif regex_junk:
            out.append(("*. " + tail, True, scheme))
        else:
            out.append((tail, False, scheme))
    seen, res = set(), []
    for t, w, sc in out:
        t = t.replace("*. ", "*.")
        if (t, w) not in seen:
            seen.add((t, w))
            res.append((t, w, sc))
    return res

def mitm_covers(mitm, token, token_wild):
    m = mitm.lstrip("-").lower()
    t = token.lower()
    if token_wild:
        s = t.lstrip("*.")
        if "*" not in m:
            return m == s or m.endswith("." + s)
        ms = m.lstrip("*.")
        return ms == s or ms.endswith("." + s) or s.endswith("." + ms)
    if "*" not in m:
        return t == m
    pat = re.escape(m).replace(r"\*", ".*")
    return re.fullmatch(pat, t) is not None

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

def mitm_hosts(secs):
    hosts = []
    for ln in secs.get("MITM", []):
        s = ln.strip()
        if s.lower().startswith("hostname"):
            rhs = s.split("=", 1)[1]
            rhs = re.sub(r"%APPEND%", "", rhs)  # %APPEND% is a directive, not a host
            hosts += [h.strip() for h in rhs.split(",") if h.strip()]
    return hosts

FILES = {"Collection": "Van-ADBlock.sgmodule", "Base": "Van-Base.sgmodule",
         "AppCleanup": "Van-AppCleanup.sgmodule", "YouTube": "Van-YouTube.sgmodule"}

result = {}
for name, fn in FILES.items():
    secs = parse_sections(os.path.join(WS, fn))
    hosts = mitm_hosts(secs)
    # usage tokens from all non-MITM sections, https only
    toks = set()
    token_sources = defaultdict(list)  # (token, wild) -> example lines
    for sec, lines in secs.items():
        if sec == "MITM":
            continue
        for l in lines:
            for t, w, sc in hosts_from_line(l):
                if sc == "https":
                    toks.add((t.lower(), w))
                    if len(token_sources[(t.lower(), w)]) < 2:
                        token_sources[(t.lower(), w)].append(f"[{sec}] {l[:100]}")
    dead = []
    live = {}
    for h in hosts:
        if h.startswith("-"):
            live[h] = "exclusion entry (not a host)"
            continue
        covering = [(t, w) for (t, w) in toks if mitm_covers(h, t, w)]
        if covering:
            live[h] = covering
        else:
            dead.append(h)
    # Rule-REJECT masking: MITM host covered by a REJECT Rule (DOMAIN/SUFFIX)
    reject_domains = []
    for l in secs.get("Rule", []):
        p = [x.strip() for x in l.split(",")]
        if len(p) >= 3 and p[0] in ("DOMAIN", "DOMAIN-SUFFIX") and p[-1] == "REJECT":
            reject_domains.append((p[0], p[1].lower()))
    masked = []
    for h in hosts:
        if h.startswith("-"):
            continue
        hl = h.lower()
        for typ, dom in reject_domains:
            if typ == "DOMAIN" and hl == dom:
                masked.append((h, f"DOMAIN,{dom}"))
                break
            if typ == "DOMAIN-SUFFIX" and (hl == dom or hl.endswith("." + dom)):
                masked.append((h, f"DOMAIN-SUFFIX,{dom}"))
                break
            if "*" in hl:
                # wildcard MITM vs suffix rule: rule covers all subdomains the wildcard covers
                base = hl.lstrip("*.")
                if base == dom or base.endswith("." + dom):
                    masked.append((h, f"DOMAIN-SUFFIX,{dom} (wildcard fully inside)"))
                    break
    # cross-module masking: which module's Rule masks this module's MITM host
    # (only meaningful for split modules; collection is the union)
    result[name] = {
        "mitm_total": len(hosts),
        "exclusions": [h for h in hosts if h.startswith("-")],
        "dead": dead,
        "masked_by_rule_reject": masked,
        "live_count": len(live),
    }
    print(f"== {name}: MITM total={len(hosts)} exclusions={result[name]['exclusions']} "
          f"dead={len(dead)} masked_by_REJECT={len(masked)}")
    for h in dead:
        print(f"   DEAD: {h}")
    print(f"   masked list ({len(masked)}):")
    for h, r in masked:
        print(f"     {h}  <- {r}")

json.dump(result, open(os.path.join(WS, "Audit/phase9-mitm.json"), "w"),
          ensure_ascii=False, indent=1)
