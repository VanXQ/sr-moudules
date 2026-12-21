#!/usr/bin/env python3
"""Single-source-of-truth builder and verifier for Shadowrocket modular switches.

Source of truth:
  - Van-Base.sgmodule              (pure [Rule] base, zero MITM)
  - modules/apps/Van-App-*.sgmodule (per-App one-tap switches with isolated MITM)
  - Van-YouTube.sgmodule           (YouTube rules, scripts, arguments & MITM)

Generated artifacts (kept 100% in sync):
  - Van-AppCleanup.sgmodule        (union of modules/apps/Van-App-*.sgmodule)
  - Van-ADBlock.sgmodule           (union of Van-Base + Van-AppCleanup + Van-YouTube)

Usage:
  python3 -B tools/build_modules.py --build   # regenerate Van-AppCleanup & Van-ADBlock
  python3 -B tools/build_modules.py --check   # verify zero drift, zero MITM overlap
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
APPS_DIR = ROOT / "modules" / "apps"
SECTIONS = ("Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "Map Local", "MITM")

# Deterministic assembly order for per-App modules
APP_ORDER = [
    ("Van-App-Douyin.sgmodule", "抖音去广告", "抖音、头条与字节系广告拦截及信息流净化"),
    ("Van-App-Weibo.sgmodule", "微博去广告", "微博开屏、信息流、QUIC 回退与新浪广告净化"),
    ("Van-App-Xiaohongshu.sgmodule", "小红书去广告", "小红书开屏、信息流、向晚 jq 与直播推荐净化"),
    ("Van-App-Meituan.sgmodule", "美团点评去广告", "美团与大众点评开屏、弹窗与营销组件净化"),
    ("Van-App-Didi.sgmodule", "滴滴出行去广告", "滴滴与嘀嗒出行开屏及非核心推广卡片净化"),
    ("Van-App-Taobao.sgmodule", "淘宝系去广告", "淘宝、天猫、菜鸟与盒马开屏及推广组件净化"),
    ("Van-App-JD.sgmodule", "京东去广告", "京东开屏、推广接口与营销组件净化"),
    ("Van-App-Pinduoduo.sgmodule", "拼多多去广告", "拼多多开屏、取件页与推广组件净化"),
    ("Van-App-Goofish.sgmodule", "闲鱼去广告", "闲鱼首页、搜索、社区与圈子推广净化"),
    ("Van-App-Ctrip.sgmodule", "携程去广告", "携程与去哪儿开屏及广告接口净化"),
    ("Van-App-Amap.sgmodule", "高德地图去广告", "高德开屏、搜索热词、推荐气泡与 QUIC 回退"),
    ("Van-App-BaiduNetdisk.sgmodule", "百度网盘去广告", "百度网盘开屏、推广活动弹窗、广告横幅与统计净化"),
    ("Van-App-Bilibili.sgmodule", "哔哩哔哩基础去广告", "B 站防 P2P/HTTPDNS 与 B 站漫画开屏净化"),
    ("Van-App-Misc.sgmodule", "其它应用开屏去广告", "零散第三方应用 OSS 开屏广告净化"),
]


def parse_module(path: Path) -> tuple[list[str], dict[str, list[str]], list[str]]:
    headers: list[str] = []
    sections: dict[str, list[str]] = {s: [] for s in SECTIONS}
    mitm_hosts: list[str] = []
    cur: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.fullmatch(r"\[([^\]]+)\]", line)
        if m:
            cur = m.group(1)
            if cur not in sections:
                raise ValueError(f"{path}: unsupported section [{cur}]")
            continue
        if cur is None:
            headers.append(raw)
            continue
        if cur == "MITM":
            if line.startswith("#"):
                continue
            if "%APPEND%" not in line:
                raise ValueError(f"{path}: expected %APPEND% in [MITM]: {line}")
            mitm_hosts.extend(h.strip() for h in line.split("%APPEND%", 1)[1].split(",") if h.strip())
        else:
            sections[cur].append(raw)
    return headers, sections, mitm_hosts


def active_lines(lines: list[str]) -> list[str]:
    return [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]


def render_module(
    headers: list[str],
    sections: dict[str, list[str]],
    mitm_hosts: list[str],
) -> str:
    out: list[str] = list(headers)
    for sec in SECTIONS:
        if sec == "MITM":
            if mitm_hosts:
                uniq = sorted(dict.fromkeys(mitm_hosts))
                out.append("")
                out.append("[MITM]")
                out.append("hostname = %APPEND% " + ", ".join(uniq))
            continue
        body = sections.get(sec, [])
        if any(l.strip() and not l.strip().startswith("#") for l in body):
            out.append("")
            out.append(f"[{sec}]")
            out.extend(body)
    return "\n".join(out) + "\n"


def load_app_modules() -> list[tuple[Path, str, list[str], dict[str, list[str]], list[str]]]:
    expected = [name for name, _, _ in APP_ORDER]
    actual = sorted(p.name for p in APPS_DIR.glob("Van-App-*.sgmodule"))
    if sorted(expected) != actual:
        raise AssertionError(f"App module set mismatch: expected={sorted(expected)}, actual={actual}")
    loaded = []
    for fname, cname, _ in APP_ORDER:
        p = APPS_DIR / fname
        headers, secs, mitm = parse_module(p)
        loaded.append((p, cname, headers, secs, mitm))
    return loaded


def merge_arguments(header_lists: list[list[str]]) -> list[str]:
    arg_pairs: list[str] = []
    seen_keys: set[str] = set()
    descs: list[str] = []
    for headers in header_lists:
        for h in headers:
            if h.startswith("#!arguments="):
                for item in h.split("=", 1)[1].split(","):
                    item = item.strip()
                    if not item:
                        continue
                    key = item.split(":", 1)[0].strip()
                    if key in seen_keys:
                        raise AssertionError(f"Duplicate #!arguments key: {key!r}")
                    seen_keys.add(key)
                    arg_pairs.append(item)
            elif h.startswith("#!arguments-desc="):
                desc = h.split("=", 1)[1].strip()
                if desc:
                    descs.append(desc)
    out: list[str] = []
    if arg_pairs:
        out.append("#!arguments=" + ",".join(arg_pairs))
    if descs:
        out.append("#!arguments-desc=" + "\\n".join(descs))
    return out


def assemble() -> tuple[str, str]:
    base_h, base_s, base_m = parse_module(ROOT / "Van-Base.sgmodule")
    yt_h, yt_s, yt_m = parse_module(ROOT / "Van-YouTube.sgmodule")
    apps = load_app_modules()

    # Guardrail: Van-Base stays pure [Rule] with zero MITM
    assert not base_m, f"Van-Base.sgmodule must have zero MITM hosts, found {base_m}"

    # Guardrail: disjoint MITM across all app modules and YouTube
    seen_mitm: dict[str, str] = {}
    for p, _, _, _, mitm in apps:
        for h in mitm:
            if h in seen_mitm:
                raise AssertionError(f"Duplicate MITM host {h!r} in {p.name} and {seen_mitm[h]}")
            seen_mitm[h] = p.name
    for h in yt_m:
        if h in seen_mitm:
            raise AssertionError(f"Duplicate MITM host {h!r} in Van-YouTube.sgmodule and {seen_mitm[h]}")
        seen_mitm[h] = "Van-YouTube.sgmodule"

    # Assemble Van-AppCleanup.sgmodule from modules/apps/*
    app_arg_headers = merge_arguments([h for _, _, h, _, _ in apps])
    cleanup_headers = [
        "#!name=应用净化",
        "#!desc=主流应用开屏与信息流广告净化（由 modules/apps/ 自动汇总生成）",
        "#!author=VanXQ",
        "#!homepage=https://github.com/VanXQ/sr-moudules",
        "#!category=去广告",
        *app_arg_headers,
    ]
    cleanup_secs: dict[str, list[str]] = {s: [] for s in SECTIONS}
    cleanup_mitm: list[str] = []
    for _, cname, _, secs, mitm in apps:
        for sec in SECTIONS:
            if sec == "MITM":
                continue
            lines = secs[sec]
            if any(l.strip() and not l.strip().startswith("#") for l in lines):
                cleanup_secs[sec].append(f"# ---- {cname} ----")
                cleanup_secs[sec].extend(lines)
        cleanup_mitm.extend(mitm)

    cleanup_text = render_module(cleanup_headers, cleanup_secs, cleanup_mitm)

    # Assemble Van-ADBlock.sgmodule from Base + AppCleanup + YouTube
    all_arg_headers = merge_arguments([yt_h, *(h for _, _, h, _, _ in apps)])
    adblock_headers = [
        "#!name=全局去广告",
        "#!desc=纯域名广告拦截底座与各应用、YouTube 精简净化（由拆分模块自动汇总生成）",
        "#!author=VanXQ",
        "#!homepage=https://github.com/VanXQ/sr-moudules",
        "#!category=去广告",
        *all_arg_headers,
    ]
    adblock_secs: dict[str, list[str]] = {s: [] for s in SECTIONS}
    for sec in SECTIONS:
        if sec == "MITM":
            continue
        adblock_secs[sec].extend(base_s[sec])
        adblock_secs[sec].extend(cleanup_secs[sec])
        adblock_secs[sec].extend(yt_s[sec])
    adblock_mitm = [*base_m, *cleanup_mitm, *yt_m]
    adblock_text = render_module(adblock_headers, adblock_secs, adblock_mitm)
    return cleanup_text, adblock_text


def verify_consistency(cleanup_text: str, adblock_text: str) -> None:
    cur_cleanup = (ROOT / "Van-AppCleanup.sgmodule").read_text(encoding="utf-8")
    cur_adblock = (ROOT / "Van-ADBlock.sgmodule").read_text(encoding="utf-8")
    if cur_cleanup != cleanup_text:
        raise AssertionError("Van-AppCleanup.sgmodule is out of sync with modules/apps/; run tools/build_modules.py --build")
    if cur_adblock != adblock_text:
        raise AssertionError("Van-ADBlock.sgmodule is out of sync with Base + modules/apps/ + YouTube; run tools/build_modules.py --build")

    # Multiset equivalence verification across all 3 forms
    _, base_s, base_m = parse_module(ROOT / "Van-Base.sgmodule")
    _, yt_s, yt_m = parse_module(ROOT / "Van-YouTube.sgmodule")
    _, cl_s, cl_m = parse_module(ROOT / "Van-AppCleanup.sgmodule")
    _, ab_s, ab_m = parse_module(ROOT / "Van-ADBlock.sgmodule")
    apps = load_app_modules()

    for sec in SECTIONS:
        if sec == "MITM":
            app_mitm = [h for _, _, _, _, m in apps for h in m]
            assert Counter(cl_m) == Counter(app_mitm), "AppCleanup MITM != union(apps)"
            assert Counter(ab_m) == Counter(base_m + cl_m + yt_m), "ADBlock MITM != Base+Cleanup+YouTube"
            continue
        app_lines = [l for _, _, _, s, _ in apps for l in active_lines(s[sec])]
        assert Counter(active_lines(cl_s[sec])) == Counter(app_lines), f"AppCleanup [{sec}] mismatch"
        assert Counter(active_lines(ab_s[sec])) == Counter(
            active_lines(base_s[sec]) + active_lines(cl_s[sec]) + active_lines(yt_s[sec])
        ), f"ADBlock [{sec}] mismatch"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", action="store_true", help="Regenerate Van-AppCleanup.sgmodule and Van-ADBlock.sgmodule")
    group.add_argument("--check", action="store_true", help="Verify generated files match modular sources")
    args = parser.parse_args()

    cleanup_text, adblock_text = assemble()
    if args.build:
        (ROOT / "Van-AppCleanup.sgmodule").write_text(cleanup_text, encoding="utf-8")
        (ROOT / "Van-ADBlock.sgmodule").write_text(adblock_text, encoding="utf-8")
        verify_consistency(cleanup_text, adblock_text)
        print(f"BUILD OK: Van-AppCleanup.sgmodule & Van-ADBlock.sgmodule synchronized from {len(APP_ORDER)} app modules + Base + YouTube")
        return 0
    verify_consistency(cleanup_text, adblock_text)
    print(f"CHECK OK: {len(APP_ORDER)} app modules, Van-AppCleanup, and Van-ADBlock are 100% synchronized (zero drift, disjoint MITM)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
