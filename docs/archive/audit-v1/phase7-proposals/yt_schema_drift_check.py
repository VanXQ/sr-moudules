#!/usr/bin/env python3
"""YouTube Protobuf schema drift check (read-only, no login, no secrets).

Purpose
-------
``scripts/youtube.response.js`` is a Maasea build frozen on 2026/7/19
(phase 6 audit, S1). YouTube can change its Innertube schema at any time
and the script will fail silently. This tool is an *early-warning smoke
detector*, not a proof of correctness: it fetches public, unauthenticated
YouTube responses and compares the shapes the frozen script depends on
against a recorded baseline.

What it CAN check (no Van device, no login state needed)
--------------------------------------------------------
* Local integrity: SHA-256 and ``// Build:`` date of
  ``scripts/youtube.response.js`` against the pinned values.
* Upstream movement: whether Maasea/sgmodule HEAD has moved past the
  pinned commit 65075cdb388fc5e3094afd7e7314c67b243f3525 (public GitHub API).
* Player shape (public watch page, no login): ``ytInitialPlayerResponse``
  for a public video -- ``playabilityStatus.status``, ``streamingData``,
  ``playbackTracking`` keys, ``captions``. ``adPlacements`` presence is
  recorded but is NOT a drift signal: the same video returned it once and
  not once minutes later (ad auction, verified 2026-12-10).
* Browse shape (public Innertube, no login): ``FEwhat_to_watch`` still
  returns ``twoColumnBrowseResultsRenderer`` with tabs and
  ``richItemRenderer`` entries somewhere in the tree.
* Search shape (public Innertube, no login): a query still returns
  ``twoColumnSearchResultsRenderer`` / ``sectionListRenderer``.

What it CANNOT check -- stated honestly, do not over-read a PASS
------------------------------------------------------------------
* Protobuf field numbers / wire types. The public responses used here are
  JSON (watch page) or JSON Innertube; field numbers such as
  ``pictureInPictureRender`` = 21, ``backgroundPlayerRender`` = 11,
  ``pictureInPictureAbility`` = 151635310, ``backgroundAbility`` =
  64657230, ``mediaHotConfig`` = 138536474 are invisible in JSON. A PASS
  here does NOT prove the frozen binary schema still decodes.
* Field *semantics*. ``isAd`` / ``eml`` / ``pagead`` could change meaning
  while keeping their names; this tool only sees key presence.
* ``get_setting`` (``categoryId`` 10135 / ``item`` 151), Shorts
  ``reel_watch_sequence`` (``isAd``), ``get_watch``, ``config`` /
  ``log_event`` (onesie hot config) -- all need an app client and/or a
  logged-in session. Not probed, reported as NOT CHECKABLE.
* Whether the script actually removes ads or whether background playback
  works on a real device. That needs true-device verification.
* The direct Innertube ``player`` endpoint is probed but treated as
  informational only: from datacenter egress it returns
  ``UNPLAYABLE / "The page needs to be reloaded"`` for every video
  (verified 2026-12-10), so it cannot distinguish drift from egress
  filtering. It is never a FAIL by itself.

Usage
-----
    python3 yt_schema_drift_check.py --help
    python3 yt_schema_drift_check.py --dry-run        # plan only, no network
    python3 yt_schema_drift_check.py --live           # run all checks
    python3 yt_schema_drift_check.py --live --json    # machine-readable output
    python3 yt_schema_drift_check.py --live --save-baseline baseline.json
    python3 yt_schema_drift_check.py --live --compare-baseline baseline.json

Exit codes: 0 = all checks PASS (or INFO-only deviations), 1 = DRIFT/FAIL
found, 2 = infrastructure error (network / unexpected exception),
3 = usage error.

Stdlib only. No credentials, no cookies, no tokens, no device data.
Respects the ``HTTPS_PROXY``/``HTTP_PROXY`` environment (urllib default).
Default video is the public Rick Astley video ``dQw4w9WgXcQ``; override
with ``--video-id``. Do not point it at age-restricted, private or
region-locked videos: the baseline expects a plain public video.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# Pinned ground truth (phase 6 audit, verified 2026-12-10)
# ---------------------------------------------------------------------------
PINNED_SCRIPT_SHA256 = (
    "f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12"
)
PINNED_BUILD_DATE = "2026/7/19"
PINNED_UPSTREAM_COMMIT = "65075cdb388fc5e3094afd7e7314c67b243f3525"
PINNED_UPSTREAM_DATE = "2026-07-19T08:33:52Z"
DEFAULT_VIDEO_ID = "dQw4w9WgXcQ"

# Public, unauthenticated Innertube WEB client key (the key shipped in
# YouTube's own web client; not a secret, not Van's credential).
INNERTUBE_KEY = "AIzaSyAO_FJ2SlqU8Q4STEHLGCilw"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

TIMEOUT_S = 30

NOT_CHECKABLE = [
    "protobuf field numbers / wire types (invisible in JSON responses)",
    "field semantics: isAd / eml / pagead meaning changes",
    "get_setting: categoryId 10135 / clientSettingEnum item 151 (needs app client)",
    "reel_watch_sequence: Shorts isAd (needs app client)",
    "get_watch / config / log_event: onesie hot config (needs app client)",
    "actual ad removal or background playback on a real device",
    "direct Innertube player endpoint as a drift signal (datacenter egress "
    "returns UNPLAYABLE for every video; informational only)",
]


# ---------------------------------------------------------------------------
# Small check framework
# ---------------------------------------------------------------------------
class Check:
    """One named check: status is PASS, WARN, FAIL, INFO or SKIP."""

    def __init__(self, name: str):
        self.name = name
        self.status = "SKIP"
        self.detail = ""

    def set(self, status: str, detail: str = "") -> "Check":
        assert status in ("PASS", "WARN", "FAIL", "INFO", "SKIP")
        self.status = status
        self.detail = detail
        return self

    def as_dict(self) -> dict:
        return {"name": self.name, "status": self.status, "detail": self.detail}


def http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return resp.read()


def http_post_json(url: str, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_key(node, wanted: str, depth: int = 0, max_depth: int = 12) -> bool:
    """Recursively look for a dict key anywhere in a JSON tree."""
    if depth > max_depth:
        return False
    if isinstance(node, dict):
        if wanted in node:
            return True
        return any(find_key(v, wanted, depth + 1, max_depth) for v in node.values())
    if isinstance(node, list):
        return any(find_key(v, wanted, depth + 1, max_depth) for v in node)
    return False


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def check_local_integrity(module_root: Path) -> Check:
    c = Check("local-integrity")
    script = module_root / "scripts" / "youtube.response.js"
    if not script.is_file():
        return c.set("FAIL", f"missing file: {script}")
    data = script.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    head = data[:200].decode("utf-8", "ignore")
    m = re.search(r"// Build:\s*([0-9/ :]+)", head)
    build = m.group(1).strip() if m else "?"
    if sha != PINNED_SCRIPT_SHA256:
        return c.set(
            "FAIL",
            f"SHA256 mismatch: got {sha[:16]}..., expected "
            f"{PINNED_SCRIPT_SHA256[:16]}... (build {build}); script changed "
            "since the phase 6 audit -- re-audit before trusting S1 state",
        )
    if not build.startswith(PINNED_BUILD_DATE):
        return c.set(
            "WARN",
            f"SHA matches but Build comment says {build!r}, expected "
            f"{PINNED_BUILD_DATE} prefix",
        )
    return c.set("PASS", f"SHA256 matches pinned value; Build {build}")


def check_upstream() -> Check:
    c = Check("upstream-maasea")
    url = "https://api.github.com/repos/Maasea/sgmodule/commits?per_page=1"
    try:
        raw = http_get(url)
    except urllib.error.HTTPError as e:
        return c.set("FAIL", f"GitHub API HTTP {e.code} (rate limit? try later)")
    except Exception as e:  # network down etc.
        return c.set("FAIL", f"GitHub API unreachable: {type(e).__name__}: {e}")
    try:
        commits = json.loads(raw.decode("utf-8"))
        head = commits[0]
        sha = head["sha"]
        date = head["commit"]["committer"]["date"]
    except Exception as e:
        return c.set("FAIL", f"unexpected GitHub API payload: {e}")
    if sha == PINNED_UPSTREAM_COMMIT:
        return c.set("PASS", f"HEAD still {sha[:12]} ({date}); no upstream movement")
    return c.set(
        "WARN",
        f"upstream moved: HEAD {sha[:12]} ({date}), pinned "
        f"{PINNED_UPSTREAM_COMMIT[:12]} ({PINNED_UPSTREAM_DATE}); upstream "
        "may carry a schema update -- fetch, pin, audit, do NOT auto-merge",
    )


def check_watch_page(video_id: str) -> Check:
    c = Check("player-shape:watch-page")
    url = f"https://www.youtube.com/watch?v={video_id}"
    try:
        html = http_get(url).decode("utf-8", "ignore")
    except Exception as e:
        return c.set("FAIL", f"watch page fetch failed: {type(e).__name__}: {e}")
    m = re.search(r"var ytInitialPlayerResponse\s*=\s*(\{.*?\});</script>", html, re.S)
    if not m:
        return c.set(
            "FAIL",
            "ytInitialPlayerResponse not found in watch page HTML; page "
            "structure changed or video unavailable",
        )
    try:
        player = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        return c.set("FAIL", f"ytInitialPlayerResponse is not valid JSON: {e}")
    ps = player.get("playabilityStatus", {})
    status = ps.get("status")
    notes = []
    if status != "OK":
        return c.set(
            "WARN",
            f"playabilityStatus.status={status!r} (reason: "
            f"{str(ps.get('reason'))[:80]}); video may be restricted -- "
            "re-run with another public --video-id before concluding drift",
        )
    for key in ("adPlacements", "streamingData", "playbackTracking", "captions"):
        notes.append(f"{key}={'present' if key in player else 'ABSENT'}")
    # adPlacements presence is NOT a drift signal: whether an ad is served
    # for a given view depends on the ad auction. Verified 2026-12-10: the
    # same video (dQw4w9WgXcQ) returned adPlacements (1 entry) in one fetch
    # and no adPlacements key minutes later. Presence confirms the field
    # still exists; absence proves nothing. Only the stable keys can WARN.
    missing = [k for k in ("streamingData", "playbackTracking", "captions") if k not in player]
    if missing:
        return c.set("WARN", f"missing keys: {missing}; " + "; ".join(notes))
    return c.set(
        "PASS",
        f"status OK; adPlacements={'present (' + str(len(player.get('adPlacements') or [])) + ' entries)' if 'adPlacements' in player else 'absent (no ad served for this view -- not a drift signal)'}; "
        + "; ".join(notes),
    )


def check_browse() -> Check:
    c = Check("browse-shape:innertube")
    url = f"https://www.youtube.com/youtubei/v1/browse?key={INNERTUBE_KEY}"
    payload = {
        "context": {"client": {"clientName": "WEB", "clientVersion": "2.20240101.00.00"}},
        "browseId": "FEwhat_to_watch",
    }
    try:
        data = http_post_json(url, payload)
    except Exception as e:
        return c.set("FAIL", f"browse request failed: {type(e).__name__}: {e}")
    contents = data.get("contents", {})
    if "twoColumnBrowseResultsRenderer" not in contents:
        return c.set(
            "FAIL",
            "twoColumnBrowseResultsRenderer missing from browse response; "
            "browse structure changed",
        )
    has_rich_item = find_key(contents, "richItemRenderer")
    has_rich_section = find_key(contents, "richSectionRenderer")
    if not (has_rich_item or has_rich_section):
        return c.set(
            "WARN",
            "browse shell present but no richItemRenderer/richSectionRenderer "
            "found in tree; feed item structure may have changed",
        )
    return c.set(
        "PASS",
        "twoColumnBrowseResultsRenderer present; "
        f"richItemRenderer={has_rich_item}, richSectionRenderer={has_rich_section}",
    )


def check_search() -> Check:
    c = Check("search-shape:innertube")
    url = f"https://www.youtube.com/youtubei/v1/search?key={INNERTUBE_KEY}"
    payload = {
        "context": {"client": {"clientName": "WEB", "clientVersion": "2.20240101.00.00"}},
        "query": "rick astley",
    }
    try:
        data = http_post_json(url, payload)
    except Exception as e:
        return c.set("FAIL", f"search request failed: {type(e).__name__}: {e}")
    contents = data.get("contents", {})
    if "twoColumnSearchResultsRenderer" not in contents:
        return c.set(
            "FAIL",
            "twoColumnSearchResultsRenderer missing from search response; "
            "search structure changed",
        )
    has_section = find_key(contents, "sectionListRenderer")
    if not has_section:
        return c.set("WARN", "search shell present but no sectionListRenderer found")
    return c.set("PASS", "twoColumnSearchResultsRenderer + sectionListRenderer present")


def check_player_innertube(video_id: str) -> Check:
    """Informational only -- see module docstring. Never FAILs on its own."""
    c = Check("player-shape:innertube-direct (INFO only)")
    url = f"https://www.youtube.com/youtubei/v1/player?key={INNERTUBE_KEY}"
    payload = {
        "context": {"client": {"clientName": "WEB", "clientVersion": "2.20240101.00.00"}},
        "videoId": video_id,
        "racyCheckOk": True,
        "contentCheckOk": True,
    }
    try:
        data = http_post_json(url, payload)
    except urllib.error.HTTPError as e:
        return c.set("INFO", f"innertube player HTTP {e.code}; not a drift signal")
    except Exception as e:
        return c.set("INFO", f"innertube player unreachable: {type(e).__name__}: {e}")
    status = (data.get("playabilityStatus") or {}).get("status")
    if status == "OK":
        return c.set(
            "PASS",
            "direct innertube player returned status OK "
            f"(adPlacements={'present' if 'adPlacements' in data else 'absent'})",
        )
    return c.set(
        "INFO",
        f"direct innertube player status={status!r} -- expected from "
        "datacenter egress (UNPLAYABLE for every video, verified "
        "2026-12-10); use the watch-page check instead, not a drift signal",
    )


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------
def run_live(module_root: Path, video_id: str) -> list[Check]:
    checks = [
        check_local_integrity(module_root),
        check_upstream(),
        check_watch_page(video_id),
        check_browse(),
        check_search(),
        check_player_innertube(video_id),
    ]
    return checks


def summarise(checks: list[Check]) -> int:
    """Return exit code: 1 if any FAIL, else 0. WARN/INFO/SKIP do not fail."""
    return 1 if any(ch.status == "FAIL" for ch in checks) else 0


def baseline_from(checks: list[Check]) -> dict:
    return {
        "tool": "yt_schema_drift_check.py",
        "version": VERSION,
        "pinned": {
            "script_sha256": PINNED_SCRIPT_SHA256,
            "build_date": PINNED_BUILD_DATE,
            "upstream_commit": PINNED_UPSTREAM_COMMIT,
        },
        "checks": {ch.name: {"status": ch.status, "detail": ch.detail} for ch in checks},
    }


def compare_baseline(checks: list[Check], path: Path) -> list[str]:
    try:
        old = json.loads(path.read_text())
    except Exception as e:
        return [f"cannot read baseline {path}: {e}"]
    diffs = []
    old_checks = old.get("checks", {})
    for ch in checks:
        prev = old_checks.get(ch.name)
        if prev is None:
            diffs.append(f"{ch.name}: new check (no baseline entry)")
        elif prev.get("detail") != ch.detail:
            diffs.append(
                f"{ch.name}: changed\n  baseline: {prev.get('status')} -- "
                f"{prev.get('detail')}\n  now:      {ch.status} -- {ch.detail}"
            )
    return diffs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="YouTube schema drift smoke check for the frozen "
        "youtube.response.js build (2026/7/19). Read-only; no login.",
    )
    ap.add_argument("--live", action="store_true", help="run all checks (network)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the check plan only; no network, no files")
    ap.add_argument("--json", action="store_true", help="emit JSON report")
    ap.add_argument("--video-id", default=DEFAULT_VIDEO_ID,
                    help=f"public video to probe (default {DEFAULT_VIDEO_ID})")
    ap.add_argument("--module-root", default=None,
                    help="shadowrocket-module root (default: parent of this file's "
                    "parent dir, or cwd)")
    ap.add_argument("--save-baseline", default=None, metavar="PATH",
                    help="write baseline JSON after a --live run")
    ap.add_argument("--compare-baseline", default=None, metavar="PATH",
                    help="compare a --live run against a saved baseline JSON")
    ap.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = ap.parse_args(argv)

    if args.dry_run and args.live:
        print("error: --dry-run and --live are mutually exclusive", file=sys.stderr)
        return 3
    if not args.dry_run and not args.live:
        ap.print_help()
        print("\nNothing to do: pass --live to run checks or --dry-run to preview.",
              file=sys.stderr)
        return 3

    plan = [
        "local-integrity: SHA256 + Build date of scripts/youtube.response.js",
        "upstream-maasea: GitHub API HEAD vs pinned 65075cd",
        "player-shape:watch-page: ytInitialPlayerResponse for --video-id",
        "browse-shape:innertube: FEwhat_to_watch structure",
        "search-shape:innertube: search structure",
        "player-shape:innertube-direct: informational only, never FAILs",
    ]
    if args.dry_run:
        print("yt_schema_drift_check.py -- DRY RUN (no network, no files)")
        print(f"video-id: {args.video_id}")
        for i, step in enumerate(plan, 1):
            print(f"  {i}. {step}")
        print("NOT CHECKABLE (by design, no login / no device):")
        for item in NOT_CHECKABLE:
            print(f"  - {item}")
        return 0

    if args.module_root:
        module_root = Path(args.module_root).expanduser()
    else:
        here = Path(__file__).resolve()
        # <root>/Audit/phase7-proposals/<script> -> <root>
        module_root = here.parent.parent.parent if here.parent.name == "phase7-proposals" \
            else Path.cwd()

    try:
        checks = run_live(module_root, args.video_id)
    except Exception as e:  # pragma: no cover - safety net
        print(f"infrastructure error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2

    code = summarise(checks)
    report = {
        "tool": "yt_schema_drift_check.py",
        "version": VERSION,
        "video_id": args.video_id,
        "result": "DRIFT" if code == 1 else "OK",
        "checks": [ch.as_dict() for ch in checks],
        "not_checkable": NOT_CHECKABLE,
    }

    if args.save_baseline:
        Path(args.save_baseline).write_text(
            json.dumps(baseline_from(checks), indent=2, ensure_ascii=False) + "\n"
        )
        print(f"baseline saved to {args.save_baseline}", file=sys.stderr)

    diffs = []
    if args.compare_baseline:
        diffs = compare_baseline(checks, Path(args.compare_baseline))

    if args.json:
        out = dict(report)
        if diffs:
            out["baseline_diffs"] = diffs
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(f"yt_schema_drift_check.py v{VERSION} -- result: {report['result']}")
        for ch in checks:
            print(f"  [{ch.status:4}] {ch.name}: {ch.detail}")
        if diffs:
            print("baseline diffs:")
            for d in diffs:
                print(f"  - {d}")
        print("NOT CHECKABLE (a PASS here does not prove the frozen schema "
              "still decodes):")
        for item in NOT_CHECKABLE:
            print(f"  - {item}")

    return code


if __name__ == "__main__":
    raise SystemExit(main())
