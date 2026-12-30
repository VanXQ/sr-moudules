#!/usr/bin/env python3
"""Deterministic single-source builder for lossless codec & compiled app modules.

Sources of truth:
  - src/lib/lossless.js                     -> injected into 7 scripts/*.js
  - src/modules/apps/Van-App-*.sgmodule     -> compiled into modules/apps/Van-App-*.sgmodule
    (automatically merges same-host + same-action URL Rewrite / Map Local rules and
     identical-config Script entries into optimal Apple ICU alternation regexes)

Usage:
  python3 -B tools/build_repo.py --build
  python3 -B tools/build_repo.py --check
"""

from __future__ import annotations

import argparse
from collections import OrderedDict
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC_LOSSLESS = ROOT / "src" / "lib" / "lossless.js"
SRC_APPS_DIR = ROOT / "src" / "modules" / "apps"
OUT_APPS_DIR = ROOT / "modules" / "apps"
SCRIPTS_DIR = ROOT / "scripts"

LOSSLESS_SCRIPTS = (
    "douyin-adblock.js",
    "jd.js",
    "pinduoduo.js",
    "taobao.js",
    "weibo_launch.js",
    "weibo_main.js",
    "xiaohongshu.js",
)

START_MARKER = "// @lossless:start"
END_MARKER = "// @lossless:end"

SECTION_ORDER = ("Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "Map Local", "MITM")

# Matches anchored host URL patterns (literal or balanced host pattern): optional (?i), ^https?://HOST(\/... or /...)
ANCHORED_HOST_RE = re.compile(
    r"^(\(\?i\))?\^(https\??:\\?/\\?/(?:[^/\\]|\\[^/])+?)(\\?/.*)$"
)
BACKREF_RE = re.compile(r"\\[1-9]")


def sync_lossless(check_only: bool) -> list[str]:
    drifts: list[str] = []
    codec = SRC_LOSSLESS.read_text(encoding="utf-8").strip()
    assert codec.startswith(START_MARKER) and codec.endswith(END_MARKER), (
        f"{SRC_LOSSLESS}: must be wrapped in {START_MARKER} ... {END_MARKER}"
    )
    for name in LOSSLESS_SCRIPTS:
        path = SCRIPTS_DIR / name
        txt = path.read_text(encoding="utf-8")
        i1 = txt.find(START_MARKER)
        i2 = txt.find(END_MARKER)
        assert i1 != -1 and i2 > i1, f"scripts/{name}: missing lossless markers"
        expected = txt[:i1] + codec + txt[i2 + len(END_MARKER) :]
        if expected != txt:
            if check_only:
                drifts.append(f"scripts/{name}")
            else:
                path.write_text(expected, encoding="utf-8")
    return drifts


def parse_source_module(path: Path) -> tuple[list[str], dict[str, list[str]], list[str]]:
    headers: list[str] = []
    sections: dict[str, list[str]] = {s: [] for s in SECTION_ORDER}
    mitm_lines: list[str] = []
    cur: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s:
            continue
        m = re.fullmatch(r"\[([^\]]+)\]", s)
        if m:
            cur = m.group(1)
            assert cur in sections, f"{path}: unsupported section [{cur}]"
            continue
        if cur is None:
            if s.startswith("#!"):
                headers.append(s)
            continue
        if s.startswith("#"):
            continue
        if cur == "MITM":
            mitm_lines.append(s)
        else:
            sections[cur].append(s)
    return headers, sections, mitm_lines


def _is_balanced_prefix(text: str) -> bool:
    """Return True iff prefix has zero open parens/brackets and no top-level alternation."""
    paren = 0
    in_cc = False
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text):
            i += 2
            continue
        if in_cc:
            if c == "]":
                in_cc = False
        else:
            if c == "[":
                in_cc = True
            elif c == "(":
                paren += 1
            elif c == ")":
                paren -= 1
                if paren < 0:
                    return False
            elif c == "|" and paren == 0:
                return False
        i += 1
    return paren == 0 and not in_cc


def factor_common_prefix(paths: list[str]) -> str:
    """Factor longest balanced literal path prefix across alternation branches."""
    if len(paths) == 1:
        return paths[0]
    split_paths = [re.split(r"(?<=\\/)", p) if r"\/" in p else re.split(r"(?<=/)", p) for p in paths]
    prefix_segs: list[str] = []
    for segs in zip(*split_paths):
        if len(set(segs)) == 1:
            candidate = "".join(prefix_segs) + segs[0]
            if _is_balanced_prefix(candidate):
                prefix_segs.append(segs[0])
            else:
                break
        else:
            break
    common = "".join(prefix_segs)
    if common and all(len(p) > len(common) for p in paths):
        tails = [p[len(common) :] for p in paths]
        return f"{common}(?:{'|'.join(tails)})"
    return f"(?:{'|'.join(paths)})"


def merge_url_or_map(lines: list[str], section: str) -> list[str]:
    """Merge rules with identical (case-flag, literal-host, action) preserving first-seen group order."""
    groups: OrderedDict[tuple[str, str, str], list[str]] = OrderedDict()
    output_slots: list[tuple[str, object]] = []  # ("raw", line) or ("group", key)

    for line in lines:
        parts = line.split(None, 1)
        assert len(parts) == 2, f"Malformed [{section}] line: {line}"
        pat, tail = parts[0], parts[1].strip()

        # Never merge 302 redirects (distinct targets)
        if section == "URL Rewrite" and tail.endswith(" 302"):
            output_slots.append(("raw", line))
            continue

        m = ANCHORED_HOST_RE.fullmatch(pat)
        if not m or not _is_balanced_prefix(m.group(2)) or BACKREF_RE.search(m.group(3)):
            output_slots.append(("raw", line))
            continue

        ci = m.group(1) or ""
        host_prefix = m.group(2)
        path_part = m.group(3)
        # Normalize http/https slash escaping inside merged group
        key = (ci, host_prefix, tail)
        if key not in groups:
            groups[key] = []
            output_slots.append(("group", key))
        groups[key].append(path_part)

    compiled: list[str] = []
    for kind, payload in output_slots:
        if kind == "raw":
            compiled.append(str(payload))
        else:
            ci, host_prefix, tail = payload  # type: ignore[misc]
            paths = groups[(ci, host_prefix, tail)]
            if len(paths) == 1:
                pat = f"{ci}^{host_prefix}{paths[0]}"
            else:
                pat = f"{ci}^{host_prefix}{factor_common_prefix(paths)}"
            re.compile(pat)  # Verify valid regex immediately
            compiled.append(f"{pat} {tail}")
    return compiled


def parse_script_line(line: str) -> tuple[str, str, str, str]:
    """Split script line into (name, pattern, config_key, template_with_placeholder)."""
    name, rhs = [x.strip() for x in line.split("=", 1)]
    pm = re.search(r"pattern=(.*?)(,\s*[\w-]+=)", rhs)
    assert pm, f"Malformed [Script] line: {line}"
    pat = pm.group(1)
    # Build canonical config key ignoring pattern and spacing
    before = rhs[: pm.start()].strip().rstrip(",").strip()
    after = rhs[pm.end(1) :].lstrip(",").strip()
    kv_parts = sorted(p.strip() for p in (before + "," + after).split(",") if p.strip())
    cfg_key = "|".join(kv_parts)
    template = rhs[: pm.start(1)] + "__PAT__" + rhs[pm.end(1) :]
    return name, pat, cfg_key, template


def merge_scripts(lines: list[str]) -> list[str]:
    """Merge multiple [Script] entries sharing identical script config & host family into 1 pattern."""
    if len(lines) <= 1:
        return lines
    groups: OrderedDict[str, list[tuple[str, str, str]]] = OrderedDict()
    for line in lines:
        name, pat, cfg_key, template = parse_script_line(line)
        groups.setdefault(cfg_key, []).append((name, pat, template))

    out: list[str] = []
    for cfg_key, items in groups.items():
        if len(items) == 1:
            name, pat, template = items[0]
            out.append(f"{name} = {template.replace('__PAT__', pat)}")
            continue
        # Only merge if all share identical case-sensitivity prefix and scheme
        # Special fast merge when all patterns share ^(?i)?https://...
        cis = {p.startswith("(?i)") for _, p, _ in items}
        if len(cis) == 1:
            ci = "(?i)" if next(iter(cis)) else ""
            stripped = [p.removeprefix("(?i)").lstrip("^") for _, p, _ in items]
            # Group branches by exact (scheme+host) prefix so we factor common host+path cleanly with ZERO host widening
            by_host: OrderedDict[str, list[str]] = OrderedDict()
            other_branches: list[str] = []
            host_split_re = re.compile(r"^(https\??:\\?/\\?/(?:[^/\\]|\\[^/])+?)(\\?/.*)$")
            for s in stripped:
                hm = host_split_re.match(s)
                if hm:
                    by_host.setdefault(hm.group(1), []).append(hm.group(2))
                else:
                    other_branches.append(s)
            factored: list[str] = []
            for hp, rests in by_host.items():
                if len(rests) == 1:
                    factored.append(f"{hp}{rests[0]}")
                else:
                    factored.append(f"{hp}{factor_common_prefix(rests)}")
            factored.extend(other_branches)
            if len(factored) == 1:
                merged_pat = f"{ci}^{factored[0]}"
            else:
                merged_pat = f"{ci}^(?:{'|'.join(factored)})"
            re.compile(merged_pat)
            # Use clean base name from first entry (or module script basename)
            base_name = items[0][0]
            if any("xiaohongshu.js" in t for _, _, t in items):
                base_name = "小红书全接口净化"
            elif any("taobao.js" in t for _, _, t in items):
                base_name = "移除淘宝开屏广告"
            template = items[0][2]
            out.append(f"{base_name} = {template.replace('__PAT__', merged_pat)}")
        else:
            for name, pat, template in items:
                out.append(f"{name} = {template.replace('__PAT__', pat)}")
    return out


def compile_module(src_path: Path) -> str:
    headers, secs, mitm_lines = parse_source_module(src_path)
    out_lines: list[str] = []
    out_lines.extend(headers)
    out_lines.append(
        f"# Compiled by tools/build_repo.py from {src_path.relative_to(ROOT)} — edit src/ instead."
    )

    for sec in SECTION_ORDER:
        if sec == "MITM":
            if mitm_lines:
                out_lines.append("")
                out_lines.append("[MITM]")
                out_lines.extend(mitm_lines)
            continue
        lines = secs[sec]
        if not lines:
            continue
        if sec in ("URL Rewrite", "Map Local"):
            compiled = merge_url_or_map(lines, sec)
        elif sec == "Script":
            compiled = merge_scripts(lines)
        else:
            compiled = lines
        out_lines.append("")
        out_lines.append(f"[{sec}]")
        out_lines.extend(compiled)

    return "\n".join(out_lines) + "\n"


def build_apps(check_only: bool) -> list[str]:
    drifts: list[str] = []
    src_files = sorted(SRC_APPS_DIR.glob("Van-App-*.sgmodule"))
    assert src_files, f"No source app modules found under {SRC_APPS_DIR}"
    for src in src_files:
        rendered = compile_module(src)
        dest = OUT_APPS_DIR / src.name
        if not dest.exists() or dest.read_text(encoding="utf-8") != rendered:
            if check_only:
                drifts.append(str(dest.relative_to(ROOT)))
            else:
                dest.write_text(rendered, encoding="utf-8")
    return drifts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true", help="Rebuild synced scripts and compiled modules")
    mode.add_argument("--check", action="store_true", help="Verify zero drift without writing files")
    args = parser.parse_args()

    drifts = sync_lossless(args.check) + build_apps(args.check)
    if args.check:
        if drifts:
            print(f"BUILD DRIFT DETECTED ({len(drifts)} files): {drifts}", file=sys.stderr)
            print("Run: python3 -B tools/build_repo.py --build", file=sys.stderr)
            return 1
        print("BUILD CHECK OK: lossless (7 scripts) + compiled apps (13 modules) in sync")
        return 0

    print("BUILD COMPLETE: synced src/lib/lossless.js -> 7 scripts and compiled 13 app modules")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
