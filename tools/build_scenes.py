#!/usr/bin/env python3
"""Single-source deterministic compiler for Shadowrocket scene configs.

Compiles src/scenes/base.tmpl + src/scenes/{home,away,abroad}.overlay
into configs/{在家,出门,出境}.conf.

Usage:
  python3 -B tools/build_scenes.py --build   # regenerate configs/*.conf
  python3 -B tools/build_scenes.py --check   # verify zero drift (CI)
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SCENES_SRC = ROOT / "src" / "scenes"
BASE_PATH = SCENES_SRC / "base.tmpl"
OVERLAYS = ("home.overlay", "away.overlay", "abroad.overlay")

VAR_RE = re.compile(r"\$\{([A-Z0-9_]+)\}")


def parse_base(path: Path) -> tuple[dict[str, str], dict[str, list[str]]]:
    variables: dict[str, str] = {}
    blocks: dict[str, list[str]] = {}
    section: str | None = None
    block_name: str | None = None

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = raw.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            header = stripped[1:-1]
            if header == "Vars":
                section = "Vars"
                block_name = None
            elif header.startswith("Block:"):
                section = "Block"
                block_name = header.split(":", 1)[1].strip()
                if not block_name or block_name in blocks:
                    raise ValueError(f"{path}:{lineno}: invalid or duplicate block {header!r}")
                blocks[block_name] = []
            else:
                raise ValueError(f"{path}:{lineno}: unknown section {header!r}")
            continue

        if section is None:
            if not stripped or stripped.startswith("#"):
                continue
            raise ValueError(f"{path}:{lineno}: content outside section: {raw!r}")

        if section == "Vars":
            if not stripped or stripped.startswith("#"):
                continue
            if "=" not in raw:
                raise ValueError(f"{path}:{lineno}: invalid variable assignment: {raw!r}")
            key, value = raw.split("=", 1)
            variables[key.strip()] = value.strip()
        elif section == "Block":
            assert block_name is not None
            blocks[block_name].append(raw)

    # Trim leading/trailing blank lines on each block while preserving internal blanks
    for name, lines in blocks.items():
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()

    return variables, blocks


def expand_vars(line: str, env: dict[str, str], origin: str) -> str:
    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in env:
            raise ValueError(f"{origin}: undefined variable ${{{key}}}")
        return env[key]

    expanded = VAR_RE.sub(repl, line)
    if "${" in expanded:
        raise ValueError(f"{origin}: unresolved placeholder in {expanded!r}")
    return expanded


def render_overlay(
    overlay_path: Path,
    base_vars: dict[str, str],
    blocks: dict[str, list[str]],
) -> tuple[Path, str]:
    env = dict(base_vars)
    output_rel: str | None = None
    out_lines: list[str] = []

    for lineno, raw in enumerate(overlay_path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = raw.strip()
        origin = f"{overlay_path.name}:{lineno}"

        if stripped.startswith("@output "):
            if output_rel is not None:
                raise ValueError(f"{origin}: duplicate @output directive")
            output_rel = stripped[len("@output ") :].strip()
            continue

        if stripped.startswith("@var "):
            assignment = stripped[len("@var ") :]
            if "=" not in assignment:
                raise ValueError(f"{origin}: invalid @var directive: {raw!r}")
            key, val = assignment.split("=", 1)
            env[key.strip()] = val.strip()
            continue

        if stripped.startswith("@include "):
            block_name = stripped[len("@include ") :].strip()
            if block_name not in blocks:
                raise ValueError(f"{origin}: unknown block {block_name!r}")
            for bline in blocks[block_name]:
                out_lines.append(expand_vars(bline, env, f"{origin} -> [Block:{block_name}]"))
            continue

        out_lines.append(expand_vars(raw, env, origin))

    if not output_rel:
        raise ValueError(f"{overlay_path.name}: missing @output directive")

    return ROOT / output_rel, "\n".join(out_lines) + "\n"


def run(mode: str) -> int:
    base_vars, blocks = parse_base(BASE_PATH)
    drift: list[str] = []
    built: list[str] = []

    for name in OVERLAYS:
        overlay_path = SCENES_SRC / name
        target_path, expected = render_overlay(overlay_path, base_vars, blocks)
        rel = target_path.relative_to(ROOT)
        if mode == "build":
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(expected, encoding="utf-8")
            built.append(f"{rel} ({expected.count(chr(10))} lines)")
        else:
            if not target_path.is_file():
                drift.append(f"{rel}: missing generated file")
                continue
            actual = target_path.read_text(encoding="utf-8")
            if actual != expected:
                drift.append(f"{rel}: out of sync with src/scenes/ (run python3 -B tools/build_scenes.py --build)")

    if mode == "build":
        print("BUILD SCENES OK:", ", ".join(built))
        return 0

    if drift:
        for item in drift:
            print(f"DRIFT: {item}", file=sys.stderr)
        return 1

    print(f"BUILD SCENES CHECK OK: {len(OVERLAYS)}/3 scene configs in sync with src/scenes/")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Shadowrocket scene configs from src/scenes/")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", action="store_true", help="Compile src/scenes/ into configs/*.conf")
    group.add_argument("--check", action="store_true", help="Verify configs/*.conf match src/scenes/")
    args = parser.parse_args()
    return run("build" if args.build else "check")


if __name__ == "__main__":
    raise SystemExit(main())
