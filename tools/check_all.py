#!/usr/bin/env python3
"""Unified Shift-Left verification entrypoint for the dev/v2-rebuild branch.

Usage:
  python3 -B tools/check_all.py
  python3 -B tools/check_all.py --scenes-dir /path/to/codex-scene-configs-dir
"""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run_step(label: str, cmd: list[str]) -> bool:
    print(f"==> [{label}] {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=ROOT)
    if proc.returncode != 0:
        print(f"FAIL [{label}] (exit {proc.returncode})", file=sys.stderr)
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenes-dir",
        type=Path,
        default=None,
        help="Optional path to codex/scene-configs directory to run tests/verify_joint_matrix.py",
    )
    args = parser.parse_args()

    steps: list[tuple[str, list[str]]] = [
        ("build-parity", [sys.executable, "-B", "tools/build_repo.py", "--check"]),
        ("static-gatekeeper", [sys.executable, "-B", "tools/verify_modules.py"]),
        ("third-party-lock-selftest", [sys.executable, "-B", "tools/verify_third_party_lock.py", "--self-test"]),
        ("third-party-lock", [sys.executable, "-B", "tools/verify_third_party_lock.py"]),
        ("regex-equivalence", [sys.executable, "-B", "tests/verify_regex_equiv.py"]),
        ("scripts-bigint", ["node", "tests/verify_scripts_bigint.js"]),
        ("enhance-scripts", ["node", "tests/verify_enhance_scripts.js"]),
        ("jq-filters-fuzz", [sys.executable, "-B", "tests/verify_jq.py"]),
        ("failopen-harness", ["node", "tests/failopen_harness/run.js", "--quiet"]),
        ("iphone-feedback", [sys.executable, "-B", "tests/verify_iphone_feedback.py"]),
        ("feedback-model", [sys.executable, "-B", "tests/verify_feedback_model.py"]),
    ]
    if args.scenes_dir is not None:
        steps.append(
            (
                "joint-matrix",
                [
                    sys.executable,
                    "-B",
                    "tests/verify_joint_matrix.py",
                    "--modules-dir",
                    str(ROOT),
                    "--scenes-dir",
                    str(args.scenes_dir),
                ],
            )
        )

    passed = 0
    for label, cmd in steps:
        if run_step(label, cmd):
            passed += 1
        else:
            print(f"\nSUMMARY: {passed}/{len(steps)} checks passed (stopped at {label})", file=sys.stderr)
            return 1

    print(f"\nALL CHECKS PASSED ({passed}/{len(steps)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
