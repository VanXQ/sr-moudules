#!/usr/bin/env python3
"""Shift-Left static gatekeeper for all Shadowrocket modules and hosted scripts.

Enforces structural, security, supply-chain, anti-heat, and consistency invariants:
  1. Inventory: retired modules stay removed; all 17 active modules + 4 standby modules valid.
  2. Anti-heat: zero REJECT-DROP, zero recursive jq walk(), mandatory timeout & positive max-size.
  3. MITM isolation: Van-Base & Van-App-Bilibili strictly 0 MITM; all 17 active modules pairwise
     disjoint; financial/banking/payment/security/Tailscale domains strictly forbidden across ALL modules.
  4. Supply-chain: active script-path must be self-hosted on dev/v2-rebuild and exist locally;
     zero orphan scripts; zero eval()/new Function(); standby external scripts must be version-pinned.
  5. Dedup & hygiene: zero exact duplicate lines, zero cross-section identical regex collisions,
     zero duplicate script names in active modules & BiliBili-Purify, zero manga.bilibili.com rules.
  6. Lossless parity: all 7 self-managed JSON scripts share a byte-identical lossless codec block.

Usage:
  python3 -B tools/verify_modules.py
"""

from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
APPS_DIR = ROOT / "modules" / "apps"
STANDBY_DIR = ROOT / "modules"
SCRIPTS_DIR = ROOT / "scripts"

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
    r"\.ts\.net|van\.hwnas)",
    re.I,
)

# weixin110.qq.com is explicitly opt-in ONLY inside Van-Enhance.sgmodule (banner helper)
ENHANCE_ONLY_MITM = {"weixin110.qq.com"}

SAFE_BROWSING_HOSTS = (
    "safebrowsing.googleapis.com",
    "safebrowsing.apple",
    "safebrowsing.g.applimg.com",
    "safebrowsing.urlsec.qq.com",
)

# Certificate revocation / PKI endpoints must never be blocked (breaks TLS/OAuth trustd checks)
CERT_REVOCATION_HOSTS = (
    "crl.microsoft.com",
)


def parse_module(path: Path, *, allow_general: bool = False) -> tuple[list[str], dict[str, list[tuple[int, str]]], list[str]]:
    headers: list[str] = []
    allowed = (*SECTIONS, "General") if allow_general else SECTIONS
    sections: dict[str, list[tuple[int, str]]] = {s: [] for s in allowed}
    mitm_hosts: list[str] = []
    cur: str | None = None
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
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
    return line.split()[0]


def verify_all() -> dict[str, int]:
    # 0. Forbid tracked/stray Python bytecode artifacts (may embed local absolute paths)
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
    referenced_scripts: set[str] = set()
    stats = Counter()

    # 3. Validate all 17 active production modules
    for path in active_paths:
        rel = str(path.relative_to(ROOT))
        headers, secs, mitm = parse_module(path)
        check_headers(rel, headers)

        # Zero-MITM invariant for Base & Bilibili foundation
        if rel in ZERO_MITM_MODULES:
            assert not mitm, f"{rel}: must have 0 MITM hosts, found {mitm}"

        # MITM intra-module dedup, global disjointness, and denylist
        mitm_counts = Counter(mitm)
        dups = [h for h, c in mitm_counts.items() if c > 1]
        assert not dups, f"{rel}: duplicate MITM hosts {dups}"
        for host in mitm:
            norm = host.lstrip("-").lower()
            assert not MITM_DENY_RE.search(norm), f"{rel}: forbidden financial/security MITM host {host!r}"
            if norm in ENHANCE_ONLY_MITM:
                assert rel == "Van-Enhance.sgmodule", f"{rel}: {host!r} is only allowed in Van-Enhance.sgmodule"
            assert host != "manga.bilibili.com", f"{rel}: manga.bilibili.com must stay removed"
            assert host not in seen_mitm, f"Duplicate MITM host {host!r} in {rel} and {seen_mitm[host]}"
            seen_mitm[host] = rel
        stats["active_mitm"] += len(mitm)

        # Rule checks: zero REJECT-DROP, no Safe Browsing blocks, no exact duplicates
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
        stats["rules"] += len(secs["Rule"])

        # URL Rewrite / Header Rewrite / Body Rewrite / Map Local hygiene
        url_pats: set[str] = set()
        map_pats: set[str] = set()
        for sec in ("URL Rewrite", "Header Rewrite", "Body Rewrite", "Map Local"):
            seen_sec: set[str] = set()
            for ln, line in secs[sec]:
                assert line not in seen_sec, f"{rel}:{ln}: duplicate [{sec}] line: {line}"
                seen_sec.add(line)
                assert "manga.bilibili.com" not in line, f"{rel}:{ln}: manga.bilibili.com must stay removed"
                if sec == "Body Rewrite":
                    assert "walk(" not in line, f"{rel}:{ln}: recursive jq walk() is forbidden"
                pat = extract_pattern(sec, line)
                try:
                    re.compile(pat)
                except re.error as exc:
                    raise AssertionError(f"{rel}:{ln}: invalid regex {pat!r}: {exc}") from exc
                if sec == "URL Rewrite":
                    url_pats.add(pat)
                elif sec == "Map Local":
                    map_pats.add(pat)
            stats[sec] += len(secs[sec])
        overlap_pats = url_pats & map_pats
        assert not overlap_pats, f"{rel}: identical regex in both [URL Rewrite] and [Map Local]: {sorted(overlap_pats)}"

        # Script checks: self-hosted prefix, file exists, timeout & positive max-size, unique names
        script_names: set[str] = set()
        for ln, line in secs["Script"]:
            assert "=" in line, f"{rel}:{ln}: malformed [Script] line"
            sname = line.split("=", 1)[0].strip()
            assert sname not in script_names, f"{rel}:{ln}: duplicate script name {sname!r}"
            script_names.add(sname)

            pm = re.search(r"pattern=(.*?),\s*[\w-]+=", line)
            assert pm, f"{rel}:{ln}: missing script pattern"
            try:
                re.compile(pm.group(1))
            except re.error as exc:
                raise AssertionError(f"{rel}:{ln}: invalid script regex: {exc}") from exc

            sm = re.search(r"script-path=([^,\s]+)", line)
            assert sm, f"{rel}:{ln}: missing script-path"
            url = sm.group(1)
            assert url.startswith(HOSTED_PREFIX), f"{rel}:{ln}: non-hosted script-path {url!r}"
            rel_script = "scripts/" + url.removeprefix(HOSTED_PREFIX)
            assert (ROOT / rel_script).is_file(), f"{rel}:{ln}: missing local script {rel_script}"
            referenced_scripts.add(rel_script)

            tm = re.search(r"(?:^|,)timeout=(\d+)", line)
            assert tm and int(tm.group(1)) > 0, f"{rel}:{ln}: missing positive timeout="
            if "requires-body=1" in line:
                mm = re.search(r"(?:^|,)max-size=(-?\d+)", line)
                assert mm and int(mm.group(1)) > 0, f"{rel}:{ln}: requires-body=1 requires positive max-size="
        stats["scripts"] += len(secs["Script"])

    # 4. Zero orphan scripts & zero eval()/new Function() across hosted scripts
    scripts_on_disk = {str(p.relative_to(ROOT)) for p in SCRIPTS_DIR.rglob("*.js")}
    orphans = sorted(scripts_on_disk - referenced_scripts)
    assert not orphans, f"Unreferenced orphan scripts on disk: {orphans}"
    for rel_script in sorted(scripts_on_disk):
        content = (ROOT / rel_script).read_text(encoding="utf-8")
        assert not re.search(r"\beval\s*\(", content), f"{rel_script}: eval() is forbidden"
        assert not re.search(r"\bnew\s+Function\s*\(", content), f"{rel_script}: new Function() is forbidden"

    # 5. Byte-identical lossless JSON codec across all 7 self-managed JSON scripts
    lossless_hashes: dict[str, str] = {}
    for sname in LOSSLESS_SCRIPTS:
        txt = (SCRIPTS_DIR / sname).read_text(encoding="utf-8")
        idx1 = txt.find("const lossless =")
        idx2 = txt.find("})();", idx1) + 5 if idx1 != -1 else -1
        assert idx1 != -1 and idx2 > idx1, f"scripts/{sname}: missing lossless codec block"
        block = txt[idx1:idx2]
        lossless_hashes[sname] = hashlib.sha256(block.encode("utf-8")).hexdigest()
    unique_hashes = set(lossless_hashes.values())
    assert len(unique_hashes) == 1, f"lossless codec drift detected across 7 scripts: {lossless_hashes}"

    # 6. Validate all 4 standby modules (version-pinned external URLs, MITM denylist, no manga, unique names in Purify)
    for path in standby_paths:
        rel = str(path.relative_to(ROOT))
        headers, secs, mitm = parse_module(path, allow_general=True)
        check_headers(rel, headers)
        for host in mitm:
            norm = host.lstrip("-").lower()
            assert not MITM_DENY_RE.search(norm), f"{rel}: forbidden financial/security MITM host {host!r}"
            assert host != "manga.bilibili.com", f"{rel}: manga.bilibili.com must stay removed"
        for sec in ("Map Local", "URL Rewrite"):
            for ln, line in secs[sec]:
                assert "manga.bilibili.com" not in line, f"{rel}:{ln}: manga.bilibili.com must stay removed"
        names: set[str] = set()
        for ln, line in secs["Script"]:
            sname = line.split("=", 1)[0].strip()
            if path.name == "BiliBili-Purify.srmodule":
                assert sname not in names, f"{rel}:{ln}: duplicate script name {sname!r}"
            names.add(sname)
            sm = re.search(r"script-path=([^,\s]+)", line)
            assert sm, f"{rel}:{ln}: missing script-path"
            url = sm.group(1)
            assert "/releases/download/v" in url or url.startswith(HOSTED_PREFIX), (
                f"{rel}:{ln}: standby script-path must be version-pinned (/releases/download/v...): {url}"
            )
            assert not re.search(r"/(?:main|master|beta)/", url), (
                f"{rel}:{ln}: floating branch script-path forbidden: {url}"
            )
    stats["standby_modules"] = len(standby_paths)
    stats["active_modules"] = len(active_paths)
    stats["hosted_scripts"] = len(scripts_on_disk)
    return dict(stats)


def main() -> int:
    stats = verify_all()
    print(
        f"VERIFY OK: {stats['active_modules']} active modules + {stats['standby_modules']} standby modules | "
        f"rules={stats['rules']} url_rewrite={stats['URL Rewrite']} body_jq={stats['Body Rewrite']} "
        f"scripts={stats['scripts']} ({stats['hosted_scripts']} files, lossless 7/7 parity) "
        f"map_local={stats['Map Local']} active_mitm={stats['active_mitm']} (0 overlap, 0 denylist, 0 REJECT-DROP)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
