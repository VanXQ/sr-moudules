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
  3. Zero symlinks anywhere along scripts/third-party/**, THIRD_PARTY.lock, vendor
     LICENSE/NOTICE files, or root LICENSE; every referenced path stays strictly
     confined within its declared vendor directory scripts/third-party/<vendor>/.
  4. Every vendor subdirectory under scripts/third-party/ carries a non-empty
     upstream LICENSE strictly bound via license_file (<vendor>/LICENSE) and
     license_sha256, and any vendor NOTICE on disk is strictly bound via
     notice_file (<vendor>/NOTICE) and notice_sha256 (neither role may alias
     the other); every on-disk LICENSE and NOTICE matches lock SHA-256 byte-for-byte.
  5. Root LICENSE explicitly documents the scripts/third-party/** exclusion from
     the repository root MITNC-1.1 license.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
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
    "license_sha256",
    "verified_at",
    "verification_note",
)


def sha256_file(path: Path) -> tuple[int, str]:
    data = path.read_bytes()
    return len(data), hashlib.sha256(data).hexdigest()


def _has_symlink_component(base: Path, rel_parts: tuple[str, ...]) -> bool:
    cur = base
    for part in rel_parts:
        cur = cur / part
        if cur.is_symlink():
            return True
    return False


def _validate_normalized_rel(rel_str: str, label: str, errors: list[str]) -> tuple[str, ...] | None:
    if not isinstance(rel_str, str) or not rel_str or "\\" in rel_str or rel_str.startswith("/"):
        errors.append(f"{label}: invalid relative path: {rel_str!r}")
        return None
    posix = PurePosixPath(rel_str)
    if posix.is_absolute() or any(part in ("", ".", "..") for part in posix.parts):
        errors.append(f"{label}: path traversal or unnormalized segment forbidden: {rel_str!r}")
        return None
    if posix.as_posix() != rel_str:
        errors.append(f"{label}: non-canonical relative path: {rel_str!r}")
        return None
    return posix.parts


def _validate_confined_file(
    repo_root: Path,
    tp_dir: Path,
    vendor_dir: str,
    rel_str: str,
    label: str,
    errors: list[str],
    *,
    allowed_metadata_names: frozenset[str] | None = None,
) -> Path | None:
    parts = _validate_normalized_rel(rel_str, label, errors)
    if parts is None:
        return None
    if len(parts) < 2 or parts[0] != vendor_dir:
        errors.append(
            f"{label}: '{rel_str}' must reside strictly inside vendor directory '{vendor_dir}/'"
        )
        return None
    if allowed_metadata_names is not None:
        if len(parts) != 2 or parts[1] not in allowed_metadata_names:
            errors.append(
                f"{label}: '{rel_str}' must be directly inside '{vendor_dir}/' "
                f"and named one of {sorted(allowed_metadata_names)}"
            )
            return None

    if _has_symlink_component(repo_root, ("scripts", "third-party", *parts)):
        errors.append(f"{label}: symlink forbidden at scripts/third-party/{rel_str}")
        return None

    target = tp_dir.joinpath(*parts)
    if not target.is_file():
        errors.append(f"{label}: missing regular file: scripts/third-party/{rel_str}")
        return None
    if target.stat().st_size == 0:
        errors.append(f"{label}: empty file: scripts/third-party/{rel_str}")
        return None

    vendor_resolved = (tp_dir / vendor_dir).resolve(strict=True)
    target_resolved = target.resolve(strict=True)
    if not target_resolved.is_relative_to(vendor_resolved):
        errors.append(
            f"{label}: resolved path escapes vendor directory '{vendor_dir}/': {rel_str}"
        )
        return None
    return target


def verify_root(repo_root: Path) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    tp_dir = repo_root / "scripts" / "third-party"
    lock_path = tp_dir / "THIRD_PARTY.lock"
    root_license = repo_root / "LICENSE"

    if _has_symlink_component(repo_root, ("scripts", "third-party")):
        return ["Symlink forbidden along scripts/third-party"], {"files": 0, "vendors": 0}
    if not tp_dir.is_dir():
        return [f"Missing directory: {tp_dir}"], {"files": 0, "vendors": 0}
    if lock_path.is_symlink():
        return ["Symlink forbidden for scripts/third-party/THIRD_PARTY.lock"], {"files": 0, "vendors": 0}
    if not lock_path.is_file():
        return [f"Missing lockfile: {lock_path}"], {"files": 0, "vendors": 0}

    # 1. Verify root LICENSE (non-symlink) explicitly excludes scripts/third-party/** from MITNC-1.1
    if root_license.is_symlink():
        errors.append("Symlink forbidden for root LICENSE")
    elif not root_license.is_file():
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

    if not isinstance(lock, dict) or type(lock.get("schema_version")) is not int or lock.get("schema_version") != 1:
        errors.append("THIRD_PARTY.lock must be a JSON object with schema_version == 1")
    raw_entries = lock.get("files") if isinstance(lock, dict) else None
    if not isinstance(raw_entries, list) or not raw_entries:
        errors.append("THIRD_PARTY.lock must define a non-empty 'files' array")
        return errors, {"files": 0, "vendors": 0}

    # 3. Walk disk under scripts/third-party/ (reject ANY symlink: file, dir, or broken)
    disk_mirrored: set[str] = set()
    vendor_dirs: set[Path] = set()
    vendor_licenses_on_disk: set[str] = set()
    vendor_notices_on_disk: set[str] = set()
    for p in sorted(tp_dir.rglob("*")):
        rel_path = p.relative_to(tp_dir)
        rel_str = rel_path.as_posix()
        if p.is_symlink():
            errors.append(f"Symlink forbidden under scripts/third-party/: scripts/third-party/{rel_str}")
            continue
        if not p.is_file():
            continue
        if rel_path.name == "THIRD_PARTY.lock" and len(rel_path.parts) == 1:
            continue
        if len(rel_path.parts) < 2:
            errors.append(f"Unexpected top-level file under scripts/third-party/: {rel_str}")
            continue
        vendor_name = rel_path.parts[0]
        vendor_dirs.add(tp_dir / vendor_name)
        if rel_path.name in ("LICENSE", "NOTICE") and len(rel_path.parts) == 2:
            if p.stat().st_size == 0:
                errors.append(f"Empty upstream license/notice file: scripts/third-party/{rel_str}")
            if rel_path.name == "LICENSE":
                vendor_licenses_on_disk.add(vendor_name)
            elif rel_path.name == "NOTICE":
                vendor_notices_on_disk.add(vendor_name)
            continue
        disk_mirrored.add(rel_str)

    # 4. Validate lock entries, strict LICENSE/NOTICE role binding, symlinks, and SHA-256
    locked: dict[str, dict] = {}
    bound_vendor_licenses: set[str] = set()
    bound_vendor_notices: set[str] = set()
    for idx, entry in enumerate(raw_entries):
        if not isinstance(entry, dict):
            errors.append(f"THIRD_PARTY.lock files[{idx}] must be an object")
            continue
        for field in REQUIRED_STR_FIELDS:
            val = entry.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"THIRD_PARTY.lock files[{idx}] missing non-empty string '{field}'")

        vendor_dir = entry.get("vendor_dir", "")
        if not isinstance(vendor_dir, str) or not vendor_dir or "/" in vendor_dir or vendor_dir in (".", ".."):
            errors.append(f"THIRD_PARTY.lock files[{idx}] invalid vendor_dir: {vendor_dir!r}")
            continue

        rel = entry.get("path", "")
        rel_parts = _validate_normalized_rel(rel, f"THIRD_PARTY.lock files[{idx}].path", errors)
        if rel_parts is None:
            continue
        if rel_parts[-1] in METADATA_NAMES:
            errors.append(f"THIRD_PARTY.lock must not lock metadata file: {rel}")
            continue
        if rel in locked:
            errors.append(f"THIRD_PARTY.lock duplicate entry: {rel}")
            continue
        locked[rel] = entry

        if rel_parts[0] != vendor_dir:
            errors.append(f"{rel}: vendor_dir '{vendor_dir}' does not match top directory '{rel_parts[0]}'")

        lic_spdx = entry.get("license", "")
        if isinstance(lic_spdx, str) and FORBIDDEN_LICENSE_RE.search(lic_spdx):
            errors.append(f"{rel}: forbidden copyleft license in mirrored production asset: {lic_spdx}")

        # Validate license_file strict role binding (<vendor>/LICENSE) + non-symlink + license_sha256
        lic_file_rel = entry.get("license_file", "")
        expected_lic_sha = entry.get("license_sha256", "")
        if not isinstance(expected_lic_sha, str) or not SHA256_RE.match(expected_lic_sha):
            errors.append(f"{rel}: invalid license_sha256 format in THIRD_PARTY.lock")
        if isinstance(lic_file_rel, str) and lic_file_rel:
            lic_path = _validate_confined_file(
                repo_root,
                tp_dir,
                vendor_dir,
                lic_file_rel,
                f"{rel}: license_file",
                errors,
                allowed_metadata_names=frozenset({"LICENSE"}),
            )
            if lic_path is not None and SHA256_RE.match(str(expected_lic_sha)):
                _, actual_lic_sha = sha256_file(lic_path)
                if actual_lic_sha != expected_lic_sha:
                    errors.append(
                        f"license_sha256 mismatch for scripts/third-party/{lic_file_rel}: "
                        f"lock={expected_lic_sha} actual={actual_lic_sha}"
                    )
                else:
                    bound_vendor_licenses.add(vendor_dir)

        # Validate notice_file strict role binding (<vendor>/NOTICE) whenever declared OR vendor NOTICE exists
        has_notice_field = "notice_file" in entry or "notice_sha256" in entry
        if has_notice_field or vendor_dir in vendor_notices_on_disk:
            notice_file_rel = entry.get("notice_file", "")
            expected_notice_sha = entry.get("notice_sha256", "")
            if not isinstance(notice_file_rel, str) or not notice_file_rel.strip():
                errors.append(f"{rel}: vendor '{vendor_dir}' has NOTICE on disk; 'notice_file' is required")
            if not isinstance(expected_notice_sha, str) or not SHA256_RE.match(expected_notice_sha):
                errors.append(f"{rel}: invalid or missing notice_sha256 in THIRD_PARTY.lock")
            if isinstance(notice_file_rel, str) and notice_file_rel:
                notice_path = _validate_confined_file(
                    repo_root,
                    tp_dir,
                    vendor_dir,
                    notice_file_rel,
                    f"{rel}: notice_file",
                    errors,
                    allowed_metadata_names=frozenset({"NOTICE"}),
                )
                if notice_path is not None and SHA256_RE.match(str(expected_notice_sha)):
                    _, actual_notice_sha = sha256_file(notice_path)
                    if actual_notice_sha != expected_notice_sha:
                        errors.append(
                            f"notice_sha256 mismatch for scripts/third-party/{notice_file_rel}: "
                            f"lock={expected_notice_sha} actual={actual_notice_sha}"
                        )
                    else:
                        bound_vendor_notices.add(vendor_dir)

        expected_sha = entry.get("sha256", "")
        if not isinstance(expected_sha, str) or not SHA256_RE.match(expected_sha):
            errors.append(f"{rel}: invalid sha256 format in THIRD_PARTY.lock")

        expected_bytes = entry.get("bytes")
        if isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int) or expected_bytes <= 0:
            errors.append(f"{rel}: 'bytes' must be a positive integer")

    # 5. Check every vendor subdirectory contains non-symlink LICENSE (and every on-disk LICENSE/NOTICE is bound)
    for vdir in sorted(vendor_dirs):
        lic_p = vdir / "LICENSE"
        has_lic = not lic_p.is_symlink() and lic_p.is_file() and lic_p.stat().st_size > 0
        if not has_lic:
            errors.append(
                f"Vendor directory scripts/third-party/{vdir.name}/ missing upstream LICENSE"
            )
    for unbound_v in sorted(vendor_licenses_on_disk - bound_vendor_licenses):
        errors.append(
            f"Unbound vendor LICENSE on disk (not verified via license_file/license_sha256): "
            f"scripts/third-party/{unbound_v}/LICENSE"
        )
    for unbound_v in sorted(vendor_notices_on_disk - bound_vendor_notices):
        errors.append(
            f"Unbound vendor NOTICE on disk (not verified via notice_file/notice_sha256): "
            f"scripts/third-party/{unbound_v}/NOTICE"
        )

    # 6. Check unregistered disk files & orphan lock entries
    unregistered = sorted(disk_mirrored - set(locked))
    for rel in unregistered:
        errors.append(f"Unregistered third-party file (missing from THIRD_PARTY.lock): scripts/third-party/{rel}")

    orphans = sorted(set(locked) - disk_mirrored)
    for rel in orphans:
        errors.append(f"Orphan THIRD_PARTY.lock entry (file missing on disk): scripts/third-party/{rel}")

    # 7. Verify confinement, non-symlink, byte-size & SHA-256 for every matched entry
    for rel in sorted(disk_mirrored & set(locked)):
        entry = locked[rel]
        vendor_dir = entry.get("vendor_dir", "")
        asset_path = _validate_confined_file(
            repo_root,
            tp_dir,
            vendor_dir,
            rel,
            f"{rel}: asset",
            errors,
        )
        if asset_path is None:
            continue
        actual_bytes, actual_sha = sha256_file(asset_path)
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


def _build_fixture(base: Path, *, with_notice: bool = False) -> Path:
    (base / "LICENSE").write_text(
        "MITNC-1.1\n\nExclusion: scripts/third-party/** are governed by upstream licenses.\n",
        encoding="utf-8",
    )
    vendor = base / "scripts" / "third-party" / "demo"
    asset_dir = vendor / "v1"
    asset_dir.mkdir(parents=True, exist_ok=True)
    lic_bytes = b"Apache License 2.0\n"
    (vendor / "LICENSE").write_bytes(lic_bytes)
    payload = b"console.log('demo');\n"
    asset = asset_dir / "bundle.js"
    asset.write_bytes(payload)
    entry: dict = {
        "path": "demo/v1/bundle.js",
        "vendor_dir": "demo",
        "upstream_repo": "https://github.com/example/demo",
        "upstream_ref": "v1.0.0",
        "upstream_url": "https://github.com/example/demo/releases/download/v1.0.0/bundle.js",
        "license": "Apache-2.0",
        "license_file": "demo/LICENSE",
        "license_sha256": hashlib.sha256(lic_bytes).hexdigest(),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "verified_at": "2026-12-31",
        "verification_note": "synthetic fixture",
    }
    if with_notice:
        notice_bytes = b"Demo upstream provenance notice\n"
        (vendor / "NOTICE").write_bytes(notice_bytes)
        entry["notice_file"] = "demo/NOTICE"
        entry["notice_sha256"] = hashlib.sha256(notice_bytes).hexdigest()

    lock = {
        "schema_version": 1,
        "scope": "scripts/third-party",
        "license_boundary": "scripts/third-party/** excluded from MITNC-1.1",
        "files": [entry],
    }
    (base / "scripts" / "third-party" / "THIRD_PARTY.lock").write_text(
        json.dumps(lock, indent=2) + "\n", encoding="utf-8"
    )
    return base


def run_self_test() -> int:
    # 1. Valid fixture (with LICENSE + NOTICE) passes
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td), with_notice=True)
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

    # 5. Missing vendor LICENSE MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "scripts/third-party/demo/LICENSE").unlink()
        errs, _ = verify_root(root)
        assert any("missing upstream LICENSE" in e for e in errs), f"Expected license failure, got: {errs}"

    # 6. Missing scripts/third-party/** exclusion in root LICENSE MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "LICENSE").write_text("MITNC-1.1 without third-party exclusion\n", encoding="utf-8")
        errs, _ = verify_root(root)
        assert any("Root LICENSE must explicitly state" in e for e in errs), f"Expected boundary failure, got: {errs}"

    # 7. Cross-vendor license_file MUST fail vendor confinement
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        other = root / "scripts/third-party/other"
        other.mkdir(parents=True)
        (other / "LICENSE").write_bytes(b"Apache License 2.0\n")
        lock_p = root / "scripts/third-party/THIRD_PARTY.lock"
        lock = json.loads(lock_p.read_text(encoding="utf-8"))
        lock["files"][0]["license_file"] = "other/LICENSE"
        lock_p.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        errs, _ = verify_root(root)
        assert any("must reside strictly inside vendor directory" in e for e in errs), (
            f"Expected cross-vendor license_file failure, got: {errs}"
        )

    # 8. Path-traversal license_file (../) MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        lock_p = root / "scripts/third-party/THIRD_PARTY.lock"
        lock = json.loads(lock_p.read_text(encoding="utf-8"))
        lock["files"][0]["license_file"] = "demo/../../../LICENSE"
        lock_p.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        errs, _ = verify_root(root)
        assert any("path traversal" in e for e in errs), f"Expected path-traversal failure, got: {errs}"

    # 9. Symlink license_file MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        ext = root / "external_license.txt"
        ext.write_bytes(b"Apache License 2.0\n")
        lic_p = root / "scripts/third-party/demo/LICENSE"
        lic_p.unlink()
        lic_p.symlink_to(ext)
        errs, _ = verify_root(root)
        assert any("symlink forbidden" in e.lower() for e in errs), f"Expected license symlink failure, got: {errs}"

    # 10. Symlink mirrored asset file MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        ext = root / "external_bundle.js"
        ext.write_bytes(b"console.log('demo');\n")
        asset_p = root / "scripts/third-party/demo/v1/bundle.js"
        asset_p.unlink()
        asset_p.symlink_to(ext)
        errs, _ = verify_root(root)
        assert any("symlink forbidden" in e.lower() for e in errs), f"Expected asset symlink failure, got: {errs}"

    # 11. Tampered LICENSE content (license_sha256 mismatch) MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td))
        (root / "scripts/third-party/demo/LICENSE").write_bytes(b"Modified License Text\n")
        errs, _ = verify_root(root)
        assert any("license_sha256 mismatch" in e for e in errs), f"Expected license_sha256 failure, got: {errs}"

    # 12. Tampered NOTICE content (notice_sha256 mismatch) MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td), with_notice=True)
        (root / "scripts/third-party/demo/NOTICE").write_bytes(b"Tampered Notice Text\n")
        errs, _ = verify_root(root)
        assert any("notice_sha256 mismatch" in e for e in errs), f"Expected notice_sha256 failure, got: {errs}"

    # 13. Aliasing license_file to NOTICE while tampering LICENSE MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td), with_notice=True)
        notice_sha = hashlib.sha256((root / "scripts/third-party/demo/NOTICE").read_bytes()).hexdigest()
        (root / "scripts/third-party/demo/LICENSE").write_bytes(b"Tampered License Hidden Behind Alias\n")
        lock_p = root / "scripts/third-party/THIRD_PARTY.lock"
        lock = json.loads(lock_p.read_text(encoding="utf-8"))
        lock["files"][0]["license_file"] = "demo/NOTICE"
        lock["files"][0]["license_sha256"] = notice_sha
        lock_p.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        errs, _ = verify_root(root)
        assert any("license_file" in e and "['LICENSE']" in e for e in errs), (
            f"Expected strict LICENSE role binding failure, got: {errs}"
        )

    # 14. Aliasing notice_file to LICENSE while tampering NOTICE MUST fail
    with tempfile.TemporaryDirectory() as td:
        root = _build_fixture(Path(td), with_notice=True)
        lic_sha = hashlib.sha256((root / "scripts/third-party/demo/LICENSE").read_bytes()).hexdigest()
        (root / "scripts/third-party/demo/NOTICE").write_bytes(b"Tampered Notice Hidden Behind Alias\n")
        lock_p = root / "scripts/third-party/THIRD_PARTY.lock"
        lock = json.loads(lock_p.read_text(encoding="utf-8"))
        lock["files"][0]["notice_file"] = "demo/LICENSE"
        lock["files"][0]["notice_sha256"] = lic_sha
        lock_p.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        errs, _ = verify_root(root)
        assert any("notice_file" in e and "['NOTICE']" in e for e in errs), (
            f"Expected strict NOTICE role binding failure, got: {errs}"
        )

    print(
        "THIRD-PARTY LOCK SELF-TEST OK (14/14: valid + tamper + unregistered + orphan + "
        "missing-license + root-boundary + cross-vendor-license + path-traversal + "
        "license-symlink + asset-symlink + license-sha256 + notice-sha256 + "
        "license-role-alias + notice-role-alias)"
    )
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
        f"{stats['vendors']} vendor dirs verified (SHA-256 + bytes + confined non-symlink LICENSE/NOTICE + root boundary)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
