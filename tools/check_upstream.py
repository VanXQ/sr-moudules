#!/usr/bin/env python3
"""Read-only upstream release & commit drift checker for VanXQ/sr-moudules.

Dynamically discovers pinned external versions/commits from the repository's own
single sources of truth (Van-WeatherKit.sgmodule, modules/*.srmodule,
THIRD_PARTY_NOTICES.md, and optionally codex/scene-configs:src/scenes/base.tmpl),
queries the GitHub REST API read-only, and prints a structured review summary.

NEVER modifies any repository file or auto-merges upstream updates.

Usage:
  python3 -B tools/check_upstream.py
  python3 -B tools/check_upstream.py --format json
  python3 -B tools/check_upstream.py --self-test
"""

from __future__ import annotations

import argparse
from collections import OrderedDict
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
API_BASE = "https://api.github.com"

RELEASE_URL_RE = re.compile(
    r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/releases/download/([^/\s]+)/"
)
WEATHERKIT_VER_RE = re.compile(r"scripts/third-party/weatherkit/(v[0-9][A-Za-z0-9._-]*)/")
NOTICE_SECTION_RE = re.compile(r"^###\s+(.+)$")
GITHUB_REPO_RE = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)")
HEX_SHA_RE = re.compile(r"`([0-9a-f]{40})`")
BLACKMATRIX_SHA_RE = re.compile(r"^\s*BLACKMATRIX7_SHA\s*=\s*([0-9a-f]{40})\s*$", re.M)

# Commit-pinned upstreams tracked in THIRD_PARTY_NOTICES.md (excluding release-tracked repos).
TRACKED_COMMIT_REPOS = {
    "blackmatrix7/ios_rule_script": "scene-list / GPL-2.0 reference",
    "privacy-protection-tools/anti-AD": "MIT domain-list reference",
    "Maasea/sgmodule": "Apache-2.0 YouTube upstream",
    "Reukix/ukix": "MIT app-script upstream",
    "dmulle12/surge": "MIT Douyin upstream",
    "TG-Twilight/AWAvenue-Ads-Rule": "GPL-3.0 reference-only",
}


@dataclass(frozen=True)
class Dependency:
    repo: str
    kind: str  # "release" or "commit"
    pinned: str
    role: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class CheckResult:
    repo: str
    kind: str
    pinned: str
    latest: str
    status: str  # UP-TO-DATE | UPDATE-AVAILABLE | ARCHIVED | ERROR
    license: str
    published_at: str
    role: str
    sources: tuple[str, ...]
    link: str
    summary: str


def _read_scene_base(root: Path, scenes_ref: str | None) -> tuple[str | None, str | None]:
    candidates = [scenes_ref] if scenes_ref else ["codex/scene-configs", "origin/codex/scene-configs"]
    for ref in candidates:
        if not ref:
            continue
        try:
            proc = subprocess.run(
                ["git", "show", f"{ref}:src/scenes/base.tmpl"],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            )
            return proc.stdout, f"{ref}:src/scenes/base.tmpl"
        except (subprocess.SubprocessError, FileNotFoundError):
            continue
    return None, None


def discover_dependencies(
    root: Path,
    *,
    scenes_ref: str | None = None,
    scene_base_text: str | None = None,
) -> list[Dependency]:
    release_map: OrderedDict[tuple[str, str], list[str]] = OrderedDict()

    wk_mod = root / "Van-WeatherKit.sgmodule"
    if wk_mod.is_file():
        m = WEATHERKIT_VER_RE.search(wk_mod.read_text(encoding="utf-8"))
        if m:
            release_map.setdefault(("NSRingo/WeatherKit", m.group(1)), []).append("Van-WeatherKit.sgmodule")

    modules_dir = root / "modules"
    if modules_dir.is_dir():
        for mod in sorted(modules_dir.glob("*.srmodule")):
            rel = mod.relative_to(root).as_posix()
            text = mod.read_text(encoding="utf-8")
            for m in RELEASE_URL_RE.finditer(text):
                key = (m.group(1), m.group(2))
                refs = release_map.setdefault(key, [])
                if rel not in refs:
                    refs.append(rel)

    deps: list[Dependency] = [
        Dependency(
            repo=repo,
            kind="release",
            pinned=tag,
            role="pinned release asset",
            sources=tuple(refs),
        )
        for (repo, tag), refs in release_map.items()
    ]

    commit_map: OrderedDict[str, tuple[str, list[str]]] = OrderedDict()

    # Optional cross-branch scene BLACKMATRIX7_SHA check
    if scene_base_text is None:
        scene_base_text, scene_src = _read_scene_base(root, scenes_ref)
    else:
        scene_src = scenes_ref or "src/scenes/base.tmpl"
    if scene_base_text:
        m = BLACKMATRIX_SHA_RE.search(scene_base_text)
        if m:
            commit_map["blackmatrix7/ios_rule_script"] = (m.group(1), [scene_src or "src/scenes/base.tmpl"])

    notices = root / "THIRD_PARTY_NOTICES.md"
    if notices.is_file():
        cur_repo: str | None = None
        for line in notices.read_text(encoding="utf-8").splitlines():
            if NOTICE_SECTION_RE.match(line):
                cur_repo = None
                continue
            rm = GITHUB_REPO_RE.search(line)
            if rm and rm.group(1) in TRACKED_COMMIT_REPOS:
                cur_repo = rm.group(1)
            if cur_repo:
                sm = HEX_SHA_RE.search(line)
                if sm:
                    sha = sm.group(1)
                    if cur_repo in commit_map:
                        prev_sha, refs = commit_map[cur_repo]
                        if "THIRD_PARTY_NOTICES.md" not in refs:
                            refs.append("THIRD_PARTY_NOTICES.md")
                        # Prefer live scene config SHA if both exist; note mismatch in role if any
                        commit_map[cur_repo] = (prev_sha, refs)
                    else:
                        commit_map[cur_repo] = (sha, ["THIRD_PARTY_NOTICES.md"])
                    cur_repo = None

    for repo, (sha, refs) in commit_map.items():
        deps.append(
            Dependency(
                repo=repo,
                kind="commit",
                pinned=sha,
                role=TRACKED_COMMIT_REPOS.get(repo, "pinned commit"),
                sources=tuple(refs),
            )
        )

    return deps


def _github_get_json(path: str, token: str | None, timeout: int) -> dict:
    url = f"{API_BASE}{path}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "sr-moudules-upstream-checker/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _first_summary_line(text: str | None, limit: int = 90) -> str:
    if not text:
        return ""
    for raw in text.splitlines():
        s = re.sub(r"^[#*\-\s]+", "", raw).strip()
        if s:
            return (s[: limit - 1] + "…") if len(s) > limit else s
    return ""


def check_dependency(dep: Dependency, *, token: str | None, timeout: int = 15, fetcher=_github_get_json) -> CheckResult:
    try:
        meta = fetcher(f"/repos/{dep.repo}", token, timeout)
    except urllib.error.HTTPError as exc:
        return CheckResult(
            repo=dep.repo,
            kind=dep.kind,
            pinned=dep.pinned,
            latest="—",
            status="ERROR",
            license="—",
            published_at="—",
            role=dep.role,
            sources=dep.sources,
            link=f"https://github.com/{dep.repo}",
            summary=f"GitHub API HTTP {exc.code}",
        )
    except Exception as exc:
        return CheckResult(
            repo=dep.repo,
            kind=dep.kind,
            pinned=dep.pinned,
            latest="—",
            status="ERROR",
            license="—",
            published_at="—",
            role=dep.role,
            sources=dep.sources,
            link=f"https://github.com/{dep.repo}",
            summary=f"request failed: {type(exc).__name__}",
        )

    lic_info = meta.get("license") or {}
    lic_spdx = lic_info.get("spdx_id") or "NONE"
    archived = bool(meta.get("archived"))
    default_branch = meta.get("default_branch") or "main"

    if dep.kind == "release":
        try:
            rel = fetcher(f"/repos/{dep.repo}/releases/latest", token, timeout)
        except urllib.error.HTTPError as exc:
            return CheckResult(
                repo=dep.repo,
                kind=dep.kind,
                pinned=dep.pinned,
                latest="—",
                status="ARCHIVED" if archived and exc.code == 404 else "ERROR",
                license=lic_spdx,
                published_at="—",
                role=dep.role,
                sources=dep.sources,
                link=f"https://github.com/{dep.repo}/releases",
                summary=f"releases/latest HTTP {exc.code}",
            )
        except Exception as exc:
            return CheckResult(
                repo=dep.repo,
                kind=dep.kind,
                pinned=dep.pinned,
                latest="—",
                status="ERROR",
                license=lic_spdx,
                published_at="—",
                role=dep.role,
                sources=dep.sources,
                link=f"https://github.com/{dep.repo}/releases",
                summary=f"releases/latest failed: {type(exc).__name__}",
            )
        latest_tag = str(rel.get("tag_name") or "")
        pub_date = str(rel.get("published_at") or "")[:10]
        html_url = str(rel.get("html_url") or f"https://github.com/{dep.repo}/releases")
        note = _first_summary_line(rel.get("name") or rel.get("body"))
        if latest_tag == dep.pinned:
            status = "ARCHIVED" if archived else "UP-TO-DATE"
        else:
            status = "UPDATE-AVAILABLE"
        return CheckResult(
            repo=dep.repo,
            kind=dep.kind,
            pinned=dep.pinned,
            latest=latest_tag,
            status=status,
            license=lic_spdx,
            published_at=pub_date or "—",
            role=dep.role,
            sources=dep.sources,
            link=html_url,
            summary=note or ("archived upstream" if archived else "—"),
        )

    # Commit-pinned upstream
    try:
        commit = fetcher(f"/repos/{dep.repo}/commits/{default_branch}", token, timeout)
    except urllib.error.HTTPError as exc:
        return CheckResult(
            repo=dep.repo,
            kind=dep.kind,
            pinned=dep.pinned[:12],
            latest="—",
            status="ERROR",
            license=lic_spdx,
            published_at="—",
            role=dep.role,
            sources=dep.sources,
            link=f"https://github.com/{dep.repo}",
            summary=f"commits/{default_branch} HTTP {exc.code}",
        )
    except Exception as exc:
        return CheckResult(
            repo=dep.repo,
            kind=dep.kind,
            pinned=dep.pinned[:12],
            latest="—",
            status="ERROR",
            license=lic_spdx,
            published_at="—",
            role=dep.role,
            sources=dep.sources,
            link=f"https://github.com/{dep.repo}",
            summary=f"commits failed: {type(exc).__name__}",
        )

    latest_sha = str(commit.get("sha") or "")
    cinfo = commit.get("commit") or {}
    cdate = str(((cinfo.get("committer") or {}).get("date")) or ((cinfo.get("author") or {}).get("date")) or "")[:10]
    cmsg = _first_summary_line(cinfo.get("message"))
    if latest_sha == dep.pinned:
        status = "ARCHIVED" if archived else "UP-TO-DATE"
        link = f"https://github.com/{dep.repo}/commit/{latest_sha[:12]}"
    else:
        status = "ARCHIVED" if archived else "UPDATE-AVAILABLE"
        link = f"https://github.com/{dep.repo}/compare/{dep.pinned[:12]}...{latest_sha[:12]}"
    return CheckResult(
        repo=dep.repo,
        kind=dep.kind,
        pinned=dep.pinned[:12],
        latest=latest_sha[:12] or "—",
        status=status,
        license=lic_spdx,
        published_at=cdate or "—",
        role=dep.role,
        sources=dep.sources,
        link=link,
        summary=cmsg or ("archived upstream" if archived else "—"),
    )


def render_markdown(results: list[CheckResult]) -> str:
    counts = {s: sum(1 for r in results if r.status == s) for s in ("UPDATE-AVAILABLE", "UP-TO-DATE", "ARCHIVED", "ERROR")}
    lines = [
        "## Upstream Dependency Drift Summary (Read-Only)",
        "",
        (
            f"- Total tracked: **{len(results)}** | "
            f"Updates available: **{counts['UPDATE-AVAILABLE']}** | "
            f"Up-to-date: **{counts['UP-TO-DATE']}** | "
            f"Archived: **{counts['ARCHIVED']}** | "
            f"Errors: **{counts['ERROR']}**"
        ),
        "- Policy: manual diff + SHA/version pin + license check required before any PR (GPL/AGPL never merged into MITNC production modules).",
        "",
        "| Upstream | Kind | Pinned | Latest | Status | License | Updated | Sources | Review |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        srcs = ", ".join(f"`{s}`" for s in r.sources)
        summary_escaped = r.summary.replace("|", "\\|")
        lines.append(
            f"| `{r.repo}` | {r.kind} | `{r.pinned}` | `{r.latest}` | **{r.status}** | "
            f"`{r.license}` | {r.published_at} | {srcs} | [link]({r.link}) {summary_escaped} |"
        )
    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    deps = discover_dependencies(ROOT, scene_base_text="BLACKMATRIX7_SHA = 0b6897dc17e0c513d25449c935a9694818e32f0c\n")
    repos = {(d.repo, d.kind) for d in deps}
    for req in (
        ("NSRingo/WeatherKit", "release"),
        ("Biliverse/ADBlock", "release"),
        ("Biliverse/Enhanced", "release"),
        ("Biliverse/Global", "release"),
        ("DualSubs/Netflix", "release"),
        ("DualSubs/Universal", "release"),
        ("NSNanoCat/PreferencePanes", "release"),
        ("blackmatrix7/ios_rule_script", "commit"),
        ("privacy-protection-tools/anti-AD", "commit"),
    ):
        assert req in repos, f"self-test missing expected upstream {req} (got {repos})"

    # Offline mock fetcher covering UP-TO-DATE, UPDATE-AVAILABLE, ARCHIVED, and explicit ERROR
    def fake_fetcher(path: str, _token: str | None, _timeout: int) -> dict:
        if path == "/repos/NSRingo/WeatherKit":
            return {"archived": False, "default_branch": "main", "license": {"spdx_id": "Apache-2.0"}}
        if path == "/repos/NSRingo/WeatherKit/releases/latest":
            return {"tag_name": "v3.4.0", "published_at": "2026-12-29T00:00:00Z", "html_url": "https://github.com/NSRingo/WeatherKit/releases/tag/v3.4.0", "name": "v3.4.0"}
        if path == "/repos/Biliverse/ADBlock":
            return {"archived": False, "default_branch": "main", "license": {"spdx_id": "Apache-2.0"}}
        if path == "/repos/Biliverse/ADBlock/releases/latest":
            return {"tag_name": "v0.7.5", "published_at": "2026-06-01T00:00:00Z", "html_url": "https://github.com/Biliverse/ADBlock/releases/tag/v0.7.5", "name": "v0.7.5"}
        if path == "/repos/blackmatrix7/ios_rule_script":
            return {"archived": True, "default_branch": "master", "license": {"spdx_id": "GPL-2.0"}}
        if path == "/repos/blackmatrix7/ios_rule_script/commits/master":
            return {"sha": "0b6897dc17e0c513d25449c935a9694818e32f0c", "commit": {"committer": {"date": "2026-10-27T00:00:00Z"}, "message": "archive"}}
        raise urllib.error.HTTPError(url=API_BASE + path, code=403, msg="rate limited", hdrs=None, fp=None)

    sample_deps = [
        Dependency("NSRingo/WeatherKit", "release", "v3.3.2", "pinned release asset", ("Van-WeatherKit.sgmodule",)),
        Dependency("Biliverse/ADBlock", "release", "v0.7.5", "pinned release asset", ("modules/BiliBili-Purify.srmodule",)),
        Dependency("blackmatrix7/ios_rule_script", "commit", "0b6897dc17e0c513d25449c935a9694818e32f0c", "scene-list", ("src/scenes/base.tmpl",)),
        Dependency("example/broken", "release", "v1.0.0", "test", ("test.srmodule",)),
    ]
    results = [check_dependency(d, token=None, fetcher=fake_fetcher) for d in sample_deps]
    statuses = {r.repo: r.status for r in results}
    assert statuses == {
        "NSRingo/WeatherKit": "UPDATE-AVAILABLE",
        "Biliverse/ADBlock": "UP-TO-DATE",
        "blackmatrix7/ios_rule_script": "ARCHIVED",
        "example/broken": "ERROR",
    }, statuses
    md = render_markdown(results)
    assert "UPDATE-AVAILABLE" in md and "UP-TO-DATE" in md and "ARCHIVED" in md and "ERROR" in md
    print(f"UPSTREAM CHECKER SELF-TEST OK ({len(deps)} repo dependencies discovered + 4 offline status checks)")
    return 0


def _resolve_token() -> str | None:
    for var in ("GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(var, "").strip()
        if val:
            return val
    try:
        proc = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True, timeout=5)
        tok = proc.stdout.strip()
        if tok:
            return tok
    except (subprocess.SubprocessError, FileNotFoundError):
        pass
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path, default=None, help="Optional file to write summary (e.g. GITHUB_STEP_SUMMARY)")
    parser.add_argument("--scenes-ref", default=None, help="Optional git ref for codex/scene-configs base.tmpl")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout seconds per GitHub API call")
    parser.add_argument("--self-test", action="store_true", help="Run offline discovery & classification self-test")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    deps = discover_dependencies(ROOT, scenes_ref=args.scenes_ref)
    token = _resolve_token()
    results = [check_dependency(d, token=token, timeout=args.timeout) for d in deps]

    if args.format == "json":
        rendered = json.dumps([asdict(r) for r in results], ensure_ascii=False, indent=2) + "\n"
    else:
        rendered = render_markdown(results)

    sys.stdout.write(rendered)
    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8")

    errors = [r for r in results if r.status == "ERROR"]
    if errors:
        print(f"UPSTREAM CHECK COMPLETED WITH {len(errors)} API ERROR(S)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
