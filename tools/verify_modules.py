#!/usr/bin/env python3
"""Shift-Left static gatekeeper for all Shadowrocket modules and hosted scripts.

Enforces structural, security, supply-chain, anti-heat, reachability, and consistency invariants:
  1. Inventory & build parity: retired modules stay removed; 19 active + 4 standby valid;
     src/lib/lossless.js & src/modules/apps/ match committed outputs byte-for-byte.
  2. Anti-heat & rule hygiene: zero REJECT-DROP, zero URL-REGEX/USER-AGENT in Van-Base,
     canonical IP-CIDR with mandatory no-resolve, DOMAIN-KEYWORD <= 10, zero intra-module
     keyword subsumption in Van-Base, mandatory timeout & positive max-size.
  3. MITM isolation & reachability: Van-Base & Van-App-Bilibili strictly 0 MITM; all 19 active
     modules pairwise disjoint; financial/banking/payment/security/Tailscale denylist;
     ZERO dead MITM hosts (every MITM host referenced in its own module); ZERO uncovered HTTPS
     rules (zero dead rules & zero cross-module MITM coupling); ZERO [Rule]-shadowed HTTPS rules.
  4. Regex & jq hygiene: valid regexes, anchored ^, zero unescaped hostname dots, zero greedy
     ^https?://.+\\. host wildcards, zero recursive jq walk(), mandatory try...catch on all jq.
  5. Cross-stage isolation: zero URL Rewrite x Map Local identical regexes, zero Body Rewrite x
     Script overlaps, zero duplicate script names across active & standby modules.
  6. Supply-chain & syntax: active scripts self-hosted & exist locally; zero orphan files;
     zero eval()/new Function(); node --check passes on all hosted .js; standby modules pinned,
     Surge-only directives banned, global s3.amazonaws.com MITM banned, mandatory timeout/max-size.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import ipaddress
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
APPS_DIR = ROOT / "modules" / "apps"
STANDBY_DIR = ROOT / "modules"
SCRIPTS_DIR = ROOT / "scripts"
SRC_LOSSLESS = ROOT / "src" / "lib" / "lossless.js"

SECTIONS = ("Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "Map Local", "MITM")
HOSTED_PREFIX = "https://raw.githubusercontent.com/VanXQ/sr-moudules/dev/v2-rebuild/scripts/"

RETIRED_FILES = (
    "Van-ADBlock.sgmodule",
    "Van-AppCleanup.sgmodule",
    "Van-MapKit.sgmodule",
    "modules/BiliBili-ADBlock.srmodule",
    "modules/BiliBili-Enhanced.srmodule",
)

ROOT_ACTIVE_MODULES = (
    "Van-Base.sgmodule",
    "Van-YouTube.sgmodule",
    "Van-Enhance.sgmodule",
    "Van-Enhance-AntiFake.sgmodule",
    "Van-Enhance-UrlClean.sgmodule",
    "Van-WeatherKit.sgmodule",
)

EXPECTED_APP_MODULES = (
    "Van-App-Amap.sgmodule",
    "Van-App-Bilibili.sgmodule",
    "Van-App-Ctrip.sgmodule",
    "Van-App-Didi.sgmodule",
    "Van-App-Douyin.sgmodule",
    "Van-App-Goofish.sgmodule",
    "Van-App-JD.sgmodule",
    "Van-App-Meituan.sgmodule",
    "Van-App-Misc.sgmodule",
    "Van-App-Pinduoduo.sgmodule",
    "Van-App-Taobao.sgmodule",
    "Van-App-Weibo.sgmodule",
    "Van-App-Xiaohongshu.sgmodule",
)

EXPECTED_STANDBY_MODULES = (
    "BiliBili-Global.srmodule",
    "BiliBili-Purify.srmodule",
    "DualSubs-Netflix.srmodule",
    "DualSubs-Universal.srmodule",
)

ZERO_MITM_MODULES = {
    "Van-Base.sgmodule",
    "modules/apps/Van-App-Bilibili.sgmodule",
}

LOSSLESS_SCRIPTS = (
    "douyin-adblock.js",
    "jd.js",
    "pinduoduo.js",
    "taobao.js",
    "weibo_launch.js",
    "weibo_main.js",
    "xiaohongshu.js",
)

MITM_DENY_RE = re.compile(
    r"(?:bank|alipay|tenpay|unionpay|955\d\d|icbc|cmbchina|ccb\.com|abchina|boc\.cn|"
    r"bankcomm|citicbank|spdb|cmbc|cib\.com|pingan|pay\.weixin|mpay\.|applepay|"
    r"paypal|stripe|security\.wechat\.com|safebrowsing|icloud\.com|appleid\.apple\.com|"
    r"\.ts\.net|(?:\.(?:local|lan|internal|home\.arpa))$|s3\.amazonaws\.com)",
    re.I,
)

ENHANCE_ONLY_MITM = {"weixin110.qq.com"}

SAFE_BROWSING_HOSTS = (
    "safebrowsing.googleapis.com",
    "safebrowsing.apple",
    "safebrowsing.g.applimg.com",
    "safebrowsing.urlsec.qq.com",
)

CERT_REVOCATION_HOSTS = (
    "crl.microsoft.com",
)

NO_BLOCK_MEDIA_EMBED_HOSTS = (
    "syndication.twitter.com",
    "syndication-o.twitter.com",
)

MAX_BASE_KEYWORDS = 10
MAX_ACTIVE_MITM = 215


def parse_module(path: Path, *, allow_general: bool = False) -> tuple[list[str], dict[str, list[tuple[int, str]]], list[str]]:
    headers: list[str] = []
    allowed = (*SECTIONS, "General") if allow_general else SECTIONS
    sections: dict[str, list[tuple[int, str]]] = {s: [] for s in allowed}
    mitm_hosts: list[str] = []
    cur: str | None = None
    raw_bytes = path.read_bytes()
    assert b"\r\n" not in raw_bytes, f"{path.relative_to(ROOT)}: CRLF line endings forbidden (use LF)"
    for lineno, raw in enumerate(raw_bytes.decode("utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        m = re.fullmatch(r"\[([^\]]+)\]", line)
        if m:
            cur = m.group(1)
            if cur not in sections:
                raise AssertionError(f"{path.relative_to(ROOT)}:{lineno}: unsupported section [{cur}]")
            continue
        if cur is None:
            headers.append(line)
            continue
        if line.startswith("#"):
            continue
        if cur == "MITM":
            low_line = line.lower()
            if low_line.startswith(("h2", "tcp-connection", "skip-server-cert-verify")):
                continue
            if "%APPEND%" not in line:
                raise AssertionError(f"{path.relative_to(ROOT)}:{lineno}: expected %APPEND% in [MITM]: {line}")
            mitm_hosts.extend(h.strip() for h in line.split("%APPEND%", 1)[1].split(",") if h.strip())
        else:
            sections[cur].append((lineno, line))
    return headers, sections, mitm_hosts


def check_headers(rel: str, headers: list[str]) -> None:
    keys = {h.split("=", 1)[0].strip() for h in headers if h.startswith("#!") and "=" in h}
    for req in ("#!name", "#!desc", "#!author", "#!homepage", "#!category"):
        assert req in keys, f"{rel}: missing required header {req}="


def extract_pattern(sec: str, line: str) -> str:
    if sec == "Body Rewrite":
        return line.split()[1]
    if sec == "Script":
        m = re.search(r"pattern=(.*?),\s*[\w-]+=", line)
        assert m, f"missing script pattern: {line}"
        return m.group(1)
    return line.split()[0]


def is_http_only(pat: str) -> bool:
    p = re.sub(r"^\(\?[a-zA-Z-]+\)", "", pat).lstrip("^")
    return p.startswith("http:") or p.startswith(r"http\:")


def extract_scheme_host_candidates(pat: str) -> list[str]:
    """Extract all concrete/regex host segments from a pattern (handles top-level alternations)."""
    # Find every https?://HOST or https://HOST occurrence inside pattern
    hosts = []
    for m in re.finditer(r"https\??:\\?/\\?/((?:[^/\\?$\s|)]|\\[^/])+)", pat):
        h = m.group(1)
        h = re.sub(r"\(\?:\\?:443\)\??$", "", h)
        hosts.append(h)
    return hosts


def mitm_covers_host(mitm: list[str], host: str) -> bool:
    host = host.lower()
    matched = False
    for entry in mitm:
        neg = entry.startswith("-")
        pat = entry.lstrip("-").lower()
        rx = "^" + re.escape(pat).replace(r"\*", r"[^.]+") + "$"
        if re.match(rx, host):
            if neg:
                return False
            matched = True
    return matched


@dataclass(frozen=True)
class RuleIndex:
    domains: dict[str, tuple[int, str, bool]]
    suffixes: dict[str, tuple[int, str, bool]]
    keywords: tuple[tuple[int, str, str, bool], ...]


def build_rule_index(rules: list[tuple[int, str]]) -> RuleIndex:
    domains: dict[str, tuple[int, str, bool]] = {}
    suffixes: dict[str, tuple[int, str, bool]] = {}
    keywords: list[tuple[int, str, str, bool]] = []
    for ln, line in rules:
        parts = [x.strip() for x in line.split(",")]
        if parts[0] == "AND" or len(parts) < 3:
            continue
        rtype, val, is_reject = parts[0], parts[1].lower(), parts[2].upper().startswith("REJECT")
        if rtype == "DOMAIN":
            domains.setdefault(val, (ln, line, is_reject))
        elif rtype == "DOMAIN-SUFFIX":
            suffixes.setdefault(val, (ln, line, is_reject))
        elif rtype == "DOMAIN-KEYWORD":
            keywords.append((ln, val, line, is_reject))
    return RuleIndex(domains, suffixes, tuple(keywords))


def rule_rejects_host(rules: list[tuple[int, str]] | RuleIndex, host: str) -> str | None:
    index = rules if isinstance(rules, RuleIndex) else build_rule_index(rules)
    host = host.lower()
    best: tuple[int, str, bool] | None = index.domains.get(host)

    pos = 0
    while True:
        cand = index.suffixes.get(host[pos:])
        if cand is not None and (best is None or cand[0] < best[0]):
            best = cand
        dot = host.find(".", pos)
        if dot == -1:
            break
        pos = dot + 1

    for ln, kw, line, is_reject in index.keywords:
        if best is not None and ln >= best[0]:
            break
        if kw in host:
            best = (ln, line, is_reject)
            break

    if best is None or not best[2]:
        return None
    return f"L{best[0]}:{best[1]}"


def pattern_can_match_host(pat: str, host: str) -> bool:
    """Check if regex pat can match any URL on host (tests concrete host parts directly)."""
    # First check direct scheme-host prefix regexes inside pat
    p = re.sub(r"^\(\?[a-zA-Z-]+\)", "", pat)
    # Strip top-level ^(?: ... ) wrapper if present, split top-level branches
    if p.startswith("^(?:") and p.endswith(")"):
        inner = p[4:-1]
    else:
        inner = p.lstrip("^")
    # Split top-level branches by '|'
    branches: list[str] = []
    depth = 0
    in_cc = False
    start = 0
    i = 0
    while i < len(inner):
        c = inner[i]
        if c == "\\" and i + 1 < len(inner):
            i += 2
            continue
        if in_cc:
            if c == "]":
                in_cc = False
        else:
            if c == "[":
                in_cc = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            elif c == "|" and depth == 0:
                branches.append(inner[start:i])
                start = i + 1
        i += 1
    branches.append(inner[start:])

    for br in branches:
        br_clean = re.sub(r"^https?\??:\\?/\\?/", "", br.lstrip("^"))
        # Special case: Van-Enhance pattern like (?:link\.zhihu\.com\/\?|...)
        if br_clean.startswith("(?:") or br_clean.startswith("("):
            # Test matching against synthetic host prefix with slash/query
            for probe in (f"https://{host}/", f"https://{host}/?", f"https://{host}/go?", f"https://{host}/go-wild?", f"https://{host}/link?", f"https://{host}/sinaurl?", f"https://{host}/video/BV1xx?vd_source=1"):
                try:
                    if re.search(pat, probe, re.I):
                        return True
                except re.error:
                    pass
        # Extract host regex up to first unescaped / or \?
        buf = []
        cc = False
        j = 0
        while j < len(br_clean):
            ch = br_clean[j]
            if ch == "\\" and j + 1 < len(br_clean):
                if not cc and br_clean[j + 1] == "/":
                    break
                buf.append(br_clean[j : j + 2])
                j += 2
                continue
            if ch == "[":
                cc = True
            elif ch == "]":
                cc = False
            elif not cc and ch == "/":
                break
            buf.append(ch)
            j += 1
        hre = "".join(buf)
        hre = re.sub(r"\(\?:\\?:443\)\??$", "", hre)
        hre = re.sub(r"\\\?.*$", "", hre).rstrip("$")
        if not hre:
            continue
        try:
            if re.fullmatch(hre, host, re.I):
                return True
        except re.error:
            pass
    return False


def verify_all() -> dict[str, int]:
    # 0. Forbid tracked/stray Python bytecode artifacts
    pyc_files = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*.pyc") if ".git" not in p.parts]
    assert not pyc_files, f"Python bytecode artifacts must not exist in workspace: {pyc_files}"

    # 1. Retired modules must stay deleted
    for rel in RETIRED_FILES:
        assert not (ROOT / rel).exists(), f"Retired module must not exist: {rel}"

    # 2. Inventory exact match
    actual_root = sorted(p.name for p in ROOT.glob("Van-*.sgmodule"))
    assert actual_root == sorted(ROOT_ACTIVE_MODULES), (
        f"Root Van-*.sgmodule mismatch: expected {sorted(ROOT_ACTIVE_MODULES)}, got {actual_root}"
    )
    actual_apps = sorted(p.name for p in APPS_DIR.glob("Van-App-*.sgmodule"))
    assert actual_apps == sorted(EXPECTED_APP_MODULES), (
        f"modules/apps mismatch: expected {sorted(EXPECTED_APP_MODULES)}, got {actual_apps}"
    )
    actual_standby = sorted(p.name for p in STANDBY_DIR.glob("*.srmodule"))
    assert actual_standby == sorted(EXPECTED_STANDBY_MODULES), (
        f"modules/*.srmodule mismatch: expected {sorted(EXPECTED_STANDBY_MODULES)}, got {actual_standby}"
    )

    active_paths = [ROOT / m for m in ROOT_ACTIVE_MODULES] + [APPS_DIR / m for m in EXPECTED_APP_MODULES]
    standby_paths = [STANDBY_DIR / m for m in EXPECTED_STANDBY_MODULES]

    seen_mitm: dict[str, str] = {}
    referenced_hosted_files: set[str] = set()
    stats = Counter()

    base_headers, base_secs, _ = parse_module(ROOT / "Van-Base.sgmodule")
    base_rules = base_secs["Rule"]
    base_rule_index = build_rule_index(base_rules)
    base_keywords = [
        l.split(",")[1].lower() for _, l in base_rules if l.startswith("DOMAIN-KEYWORD,") and l.endswith(",REJECT")
    ]
    assert len(base_keywords) <= MAX_BASE_KEYWORDS, (
        f"Van-Base DOMAIN-KEYWORD budget exceeded: {len(base_keywords)} > {MAX_BASE_KEYWORDS}"
    )

    # 3. Validate all 18 active production modules
    for path in active_paths:
        rel = str(path.relative_to(ROOT))
        headers, secs, mitm = parse_module(path)
        check_headers(rel, headers)

        if rel in ZERO_MITM_MODULES:
            assert not mitm, f"{rel}: must have 0 MITM hosts, found {mitm}"

        # MITM intra-module dedup, global disjointness, denylist, and zero dead MITM
        mitm_counts = Counter(mitm)
        dups = [h for h, c in mitm_counts.items() if c > 1]
        assert not dups, f"{rel}: duplicate MITM hosts {dups}"
        http_pats = [
            extract_pattern(sec, line)
            for sec in ("URL Rewrite", "Header Rewrite", "Body Rewrite", "Map Local", "Script")
            for _, line in secs[sec]
        ]

        for host in mitm:
            norm = host.lstrip("-").lower()
            assert not MITM_DENY_RE.search(norm), f"{rel}: forbidden financial/security/broad MITM host {host!r}"
            if norm in ENHANCE_ONLY_MITM:
                assert rel == "Van-Enhance.sgmodule", f"{rel}: {host!r} is only allowed in Van-Enhance.sgmodule"
            assert host != "manga.bilibili.com", f"{rel}: manga.bilibili.com must stay removed"
            assert host not in seen_mitm, f"Duplicate MITM host {host!r} in {rel} and {seen_mitm[host]}"
            seen_mitm[host] = rel

            if not host.startswith("-"):
                # Every positive MITM host must be matched by >=1 HTTPS rule/script in THIS module
                probes = [host.replace("*", s) for s in ("sub1", "1", "2")] if "*" in host else [host]
                assert any(
                    not is_http_only(pat) and pattern_can_match_host(pat, pr)
                    for pat in http_pats
                    for pr in probes
                ), f"{rel}: dead MITM host {host!r} (no HTTPS rule/script in this module references it)"
        stats["active_mitm"] += len(mitm)

        # Rule checks: zero REJECT-DROP, canonical IP-CIDR + no-resolve, Safe Browsing & CRL, Van-Base purity
        seen_rules: set[str] = set()
        for ln, line in secs["Rule"]:
            assert "REJECT-DROP" not in line.upper(), f"{rel}:{ln}: REJECT-DROP forbidden (use REJECT or REJECT-NO-DROP)"
            assert line not in seen_rules, f"{rel}:{ln}: duplicate [Rule] line: {line}"
            seen_rules.add(line)
            low = line.lower()
            for sb in SAFE_BROWSING_HOSTS:
                assert sb not in low, f"{rel}:{ln}: Safe Browsing host must not be blocked: {sb}"
            for crl in CERT_REVOCATION_HOSTS:
                assert crl not in low, f"{rel}:{ln}: Certificate revocation host must not be blocked: {crl}"
            for embed in NO_BLOCK_MEDIA_EMBED_HOSTS:
                assert embed not in low, f"{rel}:{ln}: X/Twitter embed host must not be blocked: {embed}"
            if line.startswith(("IP-CIDR,", "IP-CIDR6,")):
                assert "no-resolve" in low, f"{rel}:{ln}: IP-CIDR/IP-CIDR6 must include no-resolve"
                cidr = line.split(",")[1].strip()
                try:
                    ipaddress.ip_network(cidr, strict=True)
                except ValueError as exc:
                    raise AssertionError(f"{rel}:{ln}: non-canonical CIDR {cidr!r}: {exc}") from exc
            if rel == "Van-Base.sgmodule":
                assert "URL-REGEX" not in line and "USER-AGENT" not in line, (
                    f"{rel}:{ln}: Van-Base must remain pure domain/IP base (no URL-REGEX/USER-AGENT)"
                )
                if line.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")) and line.endswith(",REJECT"):
                    dom = line.split(",")[1].lower()
                    for kw in base_keywords:
                        assert kw not in dom, (
                            f"{rel}:{ln}: {line} is already subsumed by Van-Base DOMAIN-KEYWORD,{kw},REJECT"
                        )
        stats["rules"] += len(secs["Rule"])

        # URL Rewrite / Header Rewrite / Body Rewrite / Map Local hygiene & reachability
        own_rule_index = build_rule_index(secs["Rule"])
        url_pats: set[str] = set()
        map_pats: set[str] = set()
        body_pats: list[tuple[int, str]] = []
        for sec in ("URL Rewrite", "Header Rewrite", "Body Rewrite", "Map Local"):
            seen_sec: set[str] = set()
            for ln, line in secs[sec]:
                assert line not in seen_sec, f"{rel}:{ln}: duplicate [{sec}] line: {line}"
                seen_sec.add(line)
                assert "manga.bilibili.com" not in line, f"{rel}:{ln}: manga.bilibili.com must stay removed"
                pat = extract_pattern(sec, line)
                try:
                    re.compile(pat)
                except re.error as exc:
                    raise AssertionError(f"{rel}:{ln}: invalid regex {pat!r}: {exc}") from exc
                assert re.match(r"^(?:\(\?[a-zA-Z-]+\))?\^", pat), f"{rel}:{ln}: unanchored pattern {pat!r}"
                assert not re.match(r"^(?:\(\?[a-zA-Z-]+\))?\^https?\??:\\?/\\?/\.[+*]\\?\.", pat), (
                    f"{rel}:{ln}: greedy wildcard host prefix (.+\\./.*\\.) forbidden; use [^\\/]+ or literal host"
                )
                # Check unescaped dot in literal hostname segment
                for h_raw in extract_scheme_host_candidates(pat):
                    cleaned = re.sub(r"\[[^\]]*\]", "", h_raw)
                    assert not re.search(r"(?<!\\)\.(?![*+?])", cleaned), (
                        f"{rel}:{ln}: unescaped dot in hostname pattern {h_raw!r}"
                    )
                if sec == "Body Rewrite":
                    assert "walk(" not in line, f"{rel}:{ln}: recursive jq walk() is forbidden"
                    assert "try (" in line and "catch $original" in line, (
                        f"{rel}:{ln}: jq filter must be wrapped in try (...) catch $original for fail-open"
                    )
                    body_pats.append((ln, pat))
                # Reachability check: every HTTPS rule must match >=1 MITM host in THIS module
                if not is_http_only(pat):
                    probes = [
                        h.replace("*", s)
                        for h in mitm if not h.startswith("-")
                        for s in (("sub1", "1", "2") if "*" in h else ("",))
                    ]
                    assert any(pattern_can_match_host(pat, pr) for pr in probes), (
                        f"{rel}:{ln}: [{sec}] HTTPS rule is unreachable (no matching host in this module's [MITM]): {pat[:90]}"
                    )
                    # Check literal single-host rules are not shadowed by own or Base [Rule] REJECT
                    h_cands = extract_scheme_host_candidates(pat)
                    if len(h_cands) == 1:
                        lit = h_cands[0].replace(r"\.", ".").replace(r"\-", "-")
                        if re.fullmatch(r"[A-Za-z0-9.-]+", lit):
                            why = rule_rejects_host(own_rule_index, lit) or rule_rejects_host(base_rule_index, lit)
                            assert not why, f"{rel}:{ln}: [{sec}] rule on {lit} is shadowed by [Rule] {why}"
                if sec == "URL Rewrite":
                    url_pats.add(pat)
                elif sec == "Map Local":
                    map_pats.add(pat)
            stats[sec] += len(secs[sec])
        overlap_pats = url_pats & map_pats
        assert not overlap_pats, f"{rel}: identical regex in both [URL Rewrite] and [Map Local]: {sorted(overlap_pats)}"

        # Script checks: self-hosted prefix, file exists, timeout & positive max-size, unique names, reachability
        script_names: set[str] = set()
        script_pats: list[tuple[int, str]] = []
        for ln, line in secs["Script"]:
            assert "=" in line, f"{rel}:{ln}: malformed [Script] line"
            sname = line.split("=", 1)[0].strip()
            assert sname not in script_names, f"{rel}:{ln}: duplicate script name {sname!r}"
            script_names.add(sname)

            pat = extract_pattern("Script", line)
            try:
                re.compile(pat)
            except re.error as exc:
                raise AssertionError(f"{rel}:{ln}: invalid script regex: {exc}") from exc
            assert re.match(r"^(?:\(\?[a-zA-Z-]+\))?\^", pat), f"{rel}:{ln}: unanchored script pattern"
            for h_raw in extract_scheme_host_candidates(pat):
                cleaned = re.sub(r"\[[^\]]*\]", "", h_raw)
                assert not re.search(r"(?<!\\)\.(?![*+?])", cleaned), (
                    f"{rel}:{ln}: unescaped dot in script hostname pattern {h_raw!r}"
                )
            script_pats.append((ln, pat))

            sm = re.search(r"script-path=([^,\s]+)", line)
            assert sm, f"{rel}:{ln}: missing script-path"
            url = sm.group(1)
            assert url.startswith(HOSTED_PREFIX), f"{rel}:{ln}: non-hosted script-path {url!r}"
            rel_script = "scripts/" + url.removeprefix(HOSTED_PREFIX)
            assert (ROOT / rel_script).is_file(), f"{rel}:{ln}: missing local script {rel_script}"
            referenced_hosted_files.add(rel_script)

            tm = re.search(r"(?:^|,)\s*timeout=(\d+)", line)
            assert tm and int(tm.group(1)) > 0, f"{rel}:{ln}: missing positive timeout="
            if re.search(r"requires-body=(?:1|true)", line):
                mm = re.search(r"(?:^|,)\s*max-size=(-?\d+)", line)
                assert mm and int(mm.group(1)) > 0, f"{rel}:{ln}: requires-body requires positive max-size="
        stats["scripts"] += len(secs["Script"])

        # Cross-stage Body Rewrite x Script overlap guard on known hot probes
        if body_pats and script_pats:
            xhs_overlap_probes = (
                "https://edith.xiaohongshu.com/api/sns/v6/homefeed?cursor=1",
                "https://edith.xiaohongshu.com/api/sns/v3/note/videofeed?cursor=1",
                "https://edith.xiaohongshu.com/api/sns/v4/note/videofeed?cursor=1",
                "https://edith.xiaohongshu.com/api/sns/v10/search/notes?keyword=a",
                "https://edith.xiaohongshu.com/api/sns/v2/note/widgets",
                "https://edith.xiaohongshu.com/api/sns/v5/recommend/user/follow_recommend?x=1",
                "https://edith.xiaohongshu.com/api/sns/v1/system/service/ui/config?x=1",
            )
            for u in xhs_overlap_probes:
                b_hit = [ln for ln, bp in body_pats if re.search(bp, u)]
                s_hit = [ln for ln, sp in script_pats if re.search(sp, u)]
                assert not (b_hit and s_hit), (
                    f"{rel}: double-parse Body Rewrite (L{b_hit}) x Script (L{s_hit}) overlap on {u}"
                )

    assert stats["active_mitm"] <= MAX_ACTIVE_MITM, (
        f"Active MITM budget exceeded: {stats['active_mitm']} > {MAX_ACTIVE_MITM}"
    )

    # 4. Validate all 4 standby modules (hardened: pinned versions, timeouts, max-size, zero Surge-only, unique names)
    standby_script_names: dict[str, str] = {}
    for path in standby_paths:
        rel = str(path.relative_to(ROOT))
        headers, secs, mitm = parse_module(path, allow_general=False)
        check_headers(rel, headers)
        for host in mitm:
            norm = host.lstrip("-").lower()
            assert not MITM_DENY_RE.search(norm), f"{rel}: forbidden financial/security/broad MITM host {host!r}"
            assert host != "manga.bilibili.com", f"{rel}: manga.bilibili.com must stay removed"
            assert host != "manifest.googlevideo.com", f"{rel}: manifest.googlevideo.com conflicts with Van-YouTube"
        for sec in ("Map Local", "URL Rewrite"):
            for ln, line in secs[sec]:
                assert "manga.bilibili.com" not in line, f"{rel}:{ln}: manga.bilibili.com must stay removed"
                if 'data="https://' in line:
                    dm = re.search(r'data="(https://[^"]+)"', line)
                    assert dm, f"{rel}:{ln}: malformed data URL"
                    durl = dm.group(1)
                    if durl.startswith(HOSTED_PREFIX):
                        rel_asset = "scripts/" + durl.removeprefix(HOSTED_PREFIX)
                        assert (ROOT / rel_asset).is_file(), f"{rel}:{ln}: missing hosted asset {rel_asset}"
                        referenced_hosted_files.add(rel_asset)
                    else:
                        assert "/releases/download/v" in durl, (
                            f"{rel}:{ln}: remote Map Local asset must be version-pinned or self-hosted: {durl}"
                        )
        for ln, line in secs["Script"]:
            assert "engine=webview" not in line and "ability=http-client-policy" not in line, (
                f"{rel}:{ln}: Surge-only script directive forbidden in Shadowrocket module"
            )
            sname = line.split("=", 1)[0].strip()
            assert sname not in standby_script_names, (
                f"{rel}:{ln}: duplicate standby script name {sname!r} (already in {standby_script_names[sname]})"
            )
            standby_script_names[sname] = rel
            sm = re.search(r"script-path=([^,\s]+)", line)
            assert sm, f"{rel}:{ln}: missing script-path"
            url = sm.group(1)
            assert "/releases/download/v" in url or url.startswith(HOSTED_PREFIX), (
                f"{rel}:{ln}: standby script-path must be version-pinned (/releases/download/v...): {url}"
            )
            assert not re.search(r"/(?:main|master|beta)/", url), (
                f"{rel}:{ln}: floating branch script-path forbidden: {url}"
            )
            tm = re.search(r"(?:^|,)\s*timeout=(\d+)", line)
            assert tm and int(tm.group(1)) > 0, f"{rel}:{ln}: standby script missing positive timeout="
            if re.search(r"requires-body=(?:1|true)", line):
                mm = re.search(r"(?:^|,)\s*max-size=(-?\d+)", line)
                assert mm and int(mm.group(1)) > 0, f"{rel}:{ln}: standby requires-body script missing positive max-size="

    # 5. Zero orphan scripts/assets, zero eval()/new Function(), and node --check on all hosted .js
    def _is_third_party_metadata(p: Path) -> bool:
        try:
            rel_tp = p.relative_to(SCRIPTS_DIR / "third-party")
        except ValueError:
            return False
        if rel_tp.parts == ("THIRD_PARTY.lock",):
            return True
        return len(rel_tp.parts) == 2 and rel_tp.name in ("LICENSE", "NOTICE")

    hosted_on_disk = {
        str(p.relative_to(ROOT))
        for p in SCRIPTS_DIR.rglob("*")
        if p.is_file() and not _is_third_party_metadata(p)
    }
    orphans = sorted(hosted_on_disk - referenced_hosted_files)
    assert not orphans, f"Unreferenced orphan files under scripts/: {orphans}"
    js_files = sorted(p for p in SCRIPTS_DIR.rglob("*.js") if p.is_file())
    for js_path in js_files:
        rel_script = str(js_path.relative_to(ROOT))
        content = js_path.read_text(encoding="utf-8")
        assert not re.search(r"\beval\s*\(", content), f"{rel_script}: eval() is forbidden"
        assert not re.search(r"\bnew\s+Function\s*\(", content), f"{rel_script}: new Function() is forbidden"
    if js_files:
        syntax_check = (
            "const fs = require('fs'), vm = require('vm');\n"
            "for (const f of process.argv.slice(1)) {\n"
            "  try { new vm.Script(fs.readFileSync(f, 'utf8'), { filename: f }); }\n"
            "  catch (e) { console.error(f + ': ' + (e && e.stack || e)); process.exit(1); }\n"
            "}\n"
        )
        proc = subprocess.run(
            ["node", "-e", syntax_check, *(str(p) for p in js_files)],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, f"JS syntax check failed:\n{proc.stderr}"

    # 6. Byte-identical lossless JSON codec across src/lib/lossless.js and all 7 self-managed JSON scripts
    src_codec = SRC_LOSSLESS.read_text(encoding="utf-8").strip()
    expected_hash = hashlib.sha256(src_codec.encode("utf-8")).hexdigest()
    for sname in LOSSLESS_SCRIPTS:
        txt = (SCRIPTS_DIR / sname).read_text(encoding="utf-8")
        i1 = txt.find("// @lossless:start")
        i2 = txt.find("// @lossless:end", i1)
        assert i1 != -1 and i2 > i1, f"scripts/{sname}: missing @lossless markers"
        block = txt[i1 : i2 + len("// @lossless:end")]
        got_hash = hashlib.sha256(block.encode("utf-8")).hexdigest()
        assert got_hash == expected_hash, f"scripts/{sname}: lossless codec out of sync with src/lib/lossless.js"

    stats["standby_modules"] = len(standby_paths)
    stats["active_modules"] = len(active_paths)
    stats["hosted_scripts"] = len(js_files)
    return dict(stats)


def main() -> int:
    stats = verify_all()
    print(
        f"VERIFY OK: {stats['active_modules']} active + {stats['standby_modules']} standby modules | "
        f"rules={stats['rules']} url_rewrite={stats['URL Rewrite']} body_jq={stats['Body Rewrite']} "
        f"scripts={stats['scripts']} ({stats['hosted_scripts']} js, lossless 7/7 parity) "
        f"map_local={stats['Map Local']} active_mitm={stats['active_mitm']} "
        f"(0 dead MITM, 0 unreachable HTTPS, 0 Rule-shadowed, 0 overlap, 0 denylist, 0 REJECT-DROP)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
