#!/usr/bin/env python3
"""Shift-Left integrity & license-boundary gatekeeper for scripts/third-party/.

Usage:
  python3 -B tools/verify_third_party_lock.py
  python3 -B tools/verify_third_party_lock.py --self-test

Guarantees:
  1. Every non-metadata file under scripts/third-party/ is registered in
     scripts/third-party/THIRD_PARTY.lock with exact byte-size and SHA-256 parity.
  2. THIRD_PARTY.lock contains zero orphan entries, zero duplicates, valid metadata,
     and forbids GPL/AGPL mirrored production assets.
  3. Every vendor subdirectory under scripts/third-party/ carries a non-empty
     upstream LICENSE or NOTICE file (and every entry's license_file exists).
  4. Root LICENSE explicitly documents the scripts/third-party/** exclusion from
     the repository root MITNC-1.1 license.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
METADATA_NAMES = frozenset({"THIRD_PARTY.lock", "LICENSE", "NOTICE"})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
FORBIDDEN_LICENSE_RE = re.compile(r"\b(?:A?GPL|LPGL|LGPL)\b", re.IGNORECASE)
REQUIRED_STR_FIELDS = (
    "path",
    "vendor_dir",
    "upstream_repo",
    "upstream_ref",
    "upstream_url",
    "license",
    "license_file",
    "verified_at",
    "verification_note",
)


def sha256_file(path: Path) -> tuple[int, str]:
    data = path.read_bytes()
    return len(data), hashlib.sha256(data).hexdigest()


def verify_root(repo_root: Path) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    tp_dir = repo_root / "scripts" / "third-party"
    lock_path = tp_dir / "THIRD_PARTY.lock"
    root_license = repo_root / "LICENSE"

    if not tp_dir.is_dir():
        return [f"Missing directory: {tp_dir}"], {"files": 0, "vendors": 0}
    if not lock_path.is_file():
        return [f"Missing lockfile: {lock_path}"], {"files": 0, "vendors": 0}

    # 1. Verify root LICENSE explicitly excludes scripts/third-party/** from MITNC-1.1
    if not root_license.is_file():
        errors.append("Missing root LICENSE file")
    else:
        lic_text = root_license.read_text(encoding="utf-8")
        if "scripts/third-party/**" not in lic_text:
            errors.append(
                "Root LICENSE must explicitly state the exclusion boundary for scripts/third-party/**"
            )

    # 2. Parse THIRD_PARTY.lock
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Failed to parse {lock_path}: {exc}"], {"files": 0, "vendors": 0}

    if not isinstance(lock, dict) or lock.get("schema_version") != 1:
        errors.append("THIRD_PARTY.lock must be a JSON object with schema_version == 1")
    raw_entries = lock.get("files") if isinstance(lock, dict) else None
    if not isinstance(raw_entries, list) or not raw_entries:
        errors.append("THIRD_PARTY.lock must define a non-empty 'files' array")
        return errors, {"files": 0, "vendors": 0}

    # 3. Validate lock entries and map path -> entry
    locked: dict[str, dict] = {}
    for idx, entry in enumerate(raw_entries):
        if not isinstance(entry, dict):
            errors.append(f"THIRD_PARTY.lock files[{idx}] must be an object")
            continue
        for field in REQUIRED_STR_FIELDS:
            val = entry.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"THIRD_PARTY.lock files[{idx}] missing non-empty string '{field}'")
        rel = entry.get("path", "")
        if not isinstance(rel, str) or not rel:
            continue
        if rel.startswith("/") or ".." in Path(rel).parts:
            errors.append(f"THIRD_PARTY.lock invalid relative path: {rel!r}")
            continue
        if Path(rel).name in METADATA_NAMES:
            errors.append(f"THIRD_PARTY.lock must not lock metadata file: {rel}")
            continue
        if rel in locked:
            errors.append(f"THIRD_PARTY.lock duplicate entry: {rel}")
            continue
        locked[rel] = entry

        vendor_dir = entry.get("vendor_dir", "")
        if Path(rel).parts[0] != vendor_dir:
            errors.append(f"{rel}: vendor_dir '{vendor_dir}' does not match top directory '{Path(rel).parts[0]}'")

        lic_spdx = entry.get("license", "")
        if isinstance(lic_spdx, str) and FORBIDDEN_LICENSE_RE.search(lic_spdx):
            errors.append(f"{rel}: forbidden copyleft license in mirrored production asset: {lic_spdx}")

        lic_file_rel = entry.get("license_file", "")
        if isinstance(lic_file_rel, str) and lic_file_rel:
            lic_file_path = tp_dir / lic_file_rel
            if not lic_file_path.is_file() or lic_file_path.stat().st_size == 0:
                errors.append(f"{rel}: referenced license_file missing or empty: scripts/third-party/{lic_file_rel}")

        expected_sha = entry.get("sha256", "")
        if not isinstance(expected_sha, str) or not SHA256_RE.match(expected_sha):
            errors.append(f"{rel}: invalid sha256 format in THIRD_PARTY.lock")

        expected_bytes = entry.get("bytes")
        if not isinstance(expected_bytes, int) or expected_bytes <= 0:
            errors.append(f"{rel}: 'bytes' must be a positive integer")

    # 4. Walk disk under scripts/third-party/
    disk_mirrored: set[str] = set()
    vendor_dirs: set[Path] = set()
    for p in sorted(tp_dir.rglob("*")):
        if not p.is_file():
            continue
        rel_path = p.relative_to(tp_dir)
        rel_str = rel_path.as_posix()
        if rel_path.name == "THIRD_PARTY.lock" and len(rel_path.parts) == 1:
            continue
        if len(rel_path.parts) < 2:
            errors.append(f"Unexpected top-level file under scripts/third-party/: {rel_str}")
            continue
        vendor_dirs.add(tp_dir / rel_path.parts[0])
        if rel_path.name in ("LICENSE", "NOTICE") and len(rel_path.parts) == 2:
            if p.stat().st_size == 0:
                errors.append(f"Empty upstream license/notice file: scripts/third-party/{rel_str}")
            continue
        disk_mirrored.add(rel_str)

    # 5. Check every vendor subdirectory contains LICENSE or NOTICE
    for vdir in sorted(vendor_dirs):
        has_lic = (vdir / "LICENSE").is_file() and (vdir / "LICENSE").stat().st_size > 0
        has_notice = (vdir / "NOTICE").is_file() and (vdir / "NOTICE").stat().st_size > 0
        if not (has_lic or has_notice):
            errors.append(
                f"Vendor directory scripts/third-party/{vdir.name}/ missing upstream LICENSE or NOTICE"
            )

    # 6. Check unregistered disk files & orphan lock entries
    unregistered = sorted(disk_mirrored - set(locked))
    for rel in unregistered:
        errors.append(f"Unregistered third-party file (missing from THIRD_PARTY.lock): scripts/third-party/{rel}")

    orphans = sorted(set(locked) - disk_mirrored)
    for rel in orphans:
        errors.append(f"Orphan THIRD_PARTY.lock entry (file missing on disk): scripts/third-party/{rel}")

    # 7. Verify byte-size & SHA-256 for every matched entry
    for rel in sorted(disk_mirrored & set(locked)):
        entry = locked[rel]
        actual_bytes, actual_sha = sha256_file(tp_dir / rel)
        if entry.get("bytes") != actual_bytes:
            errors.append(
                f"Byte-size mismatch for scripts/third-party/{rel}: "
                f"lock={entry.get('bytes')} actual={actual_bytes}"
            )
        if entry.get("sha256") != actual_sha:
            errors.append(
                f"SHA-256 mismatch for scripts/third-party/{rel}: "
                f"lock={entry.get('sha256')} actual={actual_sha}"
            )

    return errors, {"files": len(disk_mirrored), "vendors": len(vendor_dirs)}


def _build_fixture(base: Path) -> Path:
    (base / "LICENSE").write_text(
        "MITNC-1.1\n\nExclusion: scripts/third-party/** are governed by upstream licenses.\n",
        encoding="utf-8",
    )
    vendor = base / "scripts" / "third-party" / "demo"
    asset_dir = vendor / "v1"
    asset_dir.mkdir(parents=True, exist_ok=True)
    (vendor / "LICENSE").write_text("Apache License 2.0\n", encoding="utf-8")
    payload = b"console.log('demo');\n"
    asset = asset_dir / "bundle.js"
    asset.write_bytes(payload)
    lock = {
        "schema_version": 1,
        "scope": "scripts/third-party",
        "license_boundary": "scripts/third-party/** excluded from MITNC-1.1",
        "files": [
            {
                "path": "demo/v1/bundle.js",
                "vendor_dir": "demo",
                "upstream_repo": "https://github.com/example/demo",
                "upstream_ref": "v1.0.0",
                "upstream_url": "https://github.com/example/demo/releases/download/v1.0.0/bundle.js",
                "license": "Apache-2.0",
                "license_file": "demo/LICENSE",
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
                "verified_at": "2026-12-31",
                "verification_note": "synthetic fixture",
            }
        ],
    }
    (base / "scripts" / "third-party" / "THIRD_PARTY.lock").write_text(
        json.dumps(lock, indent=2) + "\n", encoding="utf-8"
    )
    return base


def run_self_test() -> int:
    # 1. Valid fixture passes
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        errs, stats = verify_root(root)
        assert not errs, f"Valid fixture failed unexpectedly: {errs}"
        assert stats == {"files": 1, "vendors": 1}, stats

    # 2. Tampered file content MUST fail SHA-256 check
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "scripts/third-party/demo/v1/bundle.js").write_bytes(b"console.log('hacked');\n")
        errs, _ = verify_root(root)
        assert any("SHA-256 mismatch" in e for e in errs), f"Expected SHA-256 failure, got: {errs}"

    # 3. Unregistered extra file MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "scripts/third-party/demo/v1/sneaky.js").write_bytes(b"// sneaky\n")
        errs, _ = verify_root(root)
        assert any("Unregistered third-party file" in e for e in errs), f"Expected unregistered failure, got: {errs}"

    # 4. Orphan lock entry (file deleted from disk) MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "scripts/third-party/demo/v1/bundle.js").unlink()
        errs, _ = verify_root(root)
        assert any("Orphan THIRD_PARTY.lock entry" in e for e in errs), f"Expected orphan failure, got: {errs}"

    # 5. Missing vendor LICENSE / NOTICE MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "scripts/third-party/demo/LICENSE").unlink()
        errs, _ = verify_root(root)
        assert any("missing upstream LICENSE or NOTICE" in e for e in errs), f"Expected license failure, got: {errs}"

    # 6. Missing scripts/third-party/** exclusion in root LICENSE MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "LICENSE").write_text("MITNC-1.1 without third-party exclusion\n", encoding="utf-8")
        errs, _ = verify_root(root)
        assert any("Root LICENSE must explicitly state" in e for e in errs), f"Expected boundary failure, got: {errs}"

    print("THIRD-PARTY LOCK SELF-TEST OK (6/6: valid + tamper + unregistered + orphan + missing-license + root-boundary)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run anti-tamper and boundary unit tests")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()

    errors, stats = verify_root(ROOT)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(
        f"THIRD-PARTY LOCK OK: {stats['files']} mirrored files across "
        f"{stats['vendors']} vendor dirs verified (SHA-256 + bytes + upstream LICENSE + root boundary)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
