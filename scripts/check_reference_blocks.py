"""Report every code/config file that lacks a REFERENCE IMPLEMENTATION block.

Usage:
    uv run python scripts/check_reference_blocks.py

Checks files ending in .py .yaml .yml .sh plus files named Dockerfile or Makefile. LIVE files
(listed below) are exempt. Exits with status 1 if any file is missing a complete block
(a START marker followed later by an END marker), otherwise prints a summary and exits 0.

This is a LIVE helper (standard library only). Once you start activating files (removing the
"# " prefixes) the markers stay in place, so this check keeps passing.
"""

import sys
from pathlib import Path

START = "# ===== REFERENCE IMPLEMENTATION START ====="
END = "# ===== REFERENCE IMPLEMENTATION END ====="

ROOT = Path(__file__).resolve().parent.parent
CHECKED_SUFFIXES = {".py", ".yaml", ".yml", ".sh"}
CHECKED_NAMES = {"Dockerfile", "Makefile"}
SKIPPED_DIRS = {".venv", ".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
LIVE_FILES = {
    "scripts/uncomment_reference.py",
    "scripts/check_reference_blocks.py",
}


def is_checked(path: Path) -> bool:
    """Return True if this file must contain a REFERENCE block."""
    relative = path.relative_to(ROOT).as_posix()
    if any(part in SKIPPED_DIRS for part in path.relative_to(ROOT).parts):
        return False
    if relative in LIVE_FILES or path.name == "__init__.py":
        return False
    return path.suffix in CHECKED_SUFFIXES or path.name in CHECKED_NAMES


def has_block(path: Path) -> bool:
    """Return True if the file has a START marker followed by an END marker."""
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    if START not in lines:
        return False
    return END in lines[lines.index(START) + 1 :]


def main() -> int:
    """Walk the repository and print every file without a complete block."""
    checked = [p for p in sorted(ROOT.rglob("*")) if p.is_file() and is_checked(p)]
    missing = [p for p in checked if not has_block(p)]
    for path in missing:
        print(f"MISSING REFERENCE BLOCK: {path.relative_to(ROOT).as_posix()}")
    print(f"Checked {len(checked)} files, {len(missing)} missing a REFERENCE block.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
