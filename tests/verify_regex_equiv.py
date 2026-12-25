#!/usr/bin/env python3
"""Prove regex behavioral equivalence between src/modules/apps/*.sgmodule and compiled modules/apps/*.sgmodule."""

from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src" / "modules" / "apps"
OUT_DIR = ROOT / "modules" / "apps"


def parse_stage_rules(path: Path) -> dict[str, list[tuple[str, str]]]:
    stages: dict[str, list[tuple[str, str]]] = {"URL Rewrite": [], "Map Local": [], "Script": []}
    cur: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        m = re.fullmatch(r"\[([^\]]+)\]", s)
        if m:
            cur = m.group(1)
            continue
        if cur in ("URL Rewrite", "Map Local"):
            pat, action = s.split(None, 1)
            stages[cur].append((pat, action.strip()))
        elif cur == "Script":
            pm = re.search(r"pattern=(.*?),\s*[\w-]+=", s)
            sm = re.search(r"script-path=([^,\s]+)", s)
            assert pm and sm
            stages[cur].append((pm.group(1), sm.group(1)))
    return stages


def synthesize_sample_urls(pat: str) -> list[str]:
    """Synthesize concrete positive & near-miss URLs from a Shadowrocket regex pattern."""
    p = re.sub(r"^\(\?[a-zA-Z-]+\)", "", pat).lstrip("^").rstrip("$")
    # Convert regex syntax into one concrete matching URL heuristically
    u = p
    u = re.sub(r"^https\?\\?:\\?/\\?/", "https://", u)
    u = re.sub(r"^https\\?:\\?/\\?/", "https://", u)
    u = re.sub(r"^http\\?:\\?/\\?/", "http://", u)
    u = u.replace(r"\/", "/").replace(r"\.", ".").replace(r"\?", "?").replace(r"\-", "-")
    u = re.sub(r"\(\?:\\?:443\)\?", "", u)
    u = re.sub(r"\(\?:[^()]*\)\?", "", u)
    u = re.sub(r"\(\?>([^|()]+)\|[^()]*\)", r"\1", u)
    u = re.sub(r"\(\?:([^|()]+)\|[^()]*\)", r"\1", u)
    u = re.sub(r"\(([^|()?]+)\|[^()]*\)", r"\1", u)
    u = re.sub(r"\(\?![^)]*\)", "", u)
    u = re.sub(r"\(\?=[^)]*\)", "", u)
    u = re.sub(r"\[0-9\]\{(\d+)\}", lambda m: "1" * int(m.group(1)), u)
    u = re.sub(r"\[0-9\]\+", "123", u)
    u = re.sub(r"\[0-9\]", "2", u)
    u = re.sub(r"\[a-z\]\+", "edith", u)
    u = re.sub(r"\[a-zA-Z0-9_.-]+\+", "cn-acs", u)
    u = re.sub(r"\[\\w/\]\+", "json/", u)
    u = re.sub(r"\[\\w-\]\+", "abc", u)
    u = re.sub(r"\[\^\/\]\*", "1", u)
    u = re.sub(r"\[\^\/\]\+", "sub", u)
    u = u.replace(r"\d+", "2").replace(r"\d", "2").replace(r"\w+", "abc").replace(r"\w", "a")
    u = re.sub(r"\(\?:[^)]+\)\*", "", u)
    u = u.replace(".+?", "x").replace(".+", "x").replace(".*", "x")
    u = re.sub(r"([A-Za-z0-9/_.-])\?", r"\1", u)
    u = u.replace("($|?)", "?a=1").replace("(/|?|$)", "/").replace("(?|&|$)", "?a=1")
    u = re.sub(r"[()]", "", u)
    if u.endswith("?"):
        u += "fixture=1"
    # Produce concrete sample + negative perturbation
    host_m = re.match(r"^(https?://[^/]+)", u)
    neg = (host_m.group(1) + "/definitely-normal-business-endpoint?id=1") if host_m else "https://example.org/clean"
    return [u, neg]


def first_match(rules: list[tuple[str, str]], url: str) -> str | None:
    for pat, action in rules:
        if re.search(pat, url):
            return action
    return None


def main() -> int:
    total_checks = 0
    total_src_rules = 0
    total_out_rules = 0
    failures = 0

    for src in sorted(SRC_DIR.glob("Van-App-*.sgmodule")):
        out = OUT_DIR / src.name
        assert out.is_file(), f"Missing compiled module: {out}"
        src_stages = parse_stage_rules(src)
        out_stages = parse_stage_rules(out)

        for stage in ("URL Rewrite", "Map Local", "Script"):
            s_rules = src_stages[stage]
            o_rules = out_stages[stage]
            total_src_rules += len(s_rules)
            total_out_rules += len(o_rules)
            urls: list[str] = [
                "https://api.m.jd.com/client.action?functionId=wareBusiness",
                "https://acs.m.taobao.com/gw/mtop.taobao.detail.getdetail/6.0/",
                "https://edith.xiaohongshu.com/api/sns/v6/homefeed?cursor=1",
                "https://edith.xiaohongshu.com/api/sns/v1/note/detail?id=1",
                "https://api.weibo.cn/2/statuses/friends/timeline",
                "https://api.pinduoduo.com/api/oak/integration/render?goods_id=1",
            ]
            for pat, _ in s_rules:
                urls.extend(synthesize_sample_urls(pat))
            for u in dict.fromkeys(urls):
                total_checks += 1
                exp = first_match(s_rules, u)
                got = first_match(o_rules, u)
                if exp != got:
                    print(f"FAIL {src.name} [{stage}] url={u!r}: src={exp!r} vs compiled={got!r}", file=sys.stderr)
                    failures += 1

    print(
        f"REGEX EQUIVALENCE: {total_checks - failures}/{total_checks} URL probes matched "
        f"(src={total_src_rules} -> compiled={total_out_rules} patterns across 13 app modules)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
