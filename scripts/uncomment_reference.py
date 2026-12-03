"""Activate reference implementations by removing one comment level inside REFERENCE blocks.

Usage:
    uv run python scripts/uncomment_reference.py <file> [<file> ...] [--no-backup]

For every file, each line between
    # ===== REFERENCE IMPLEMENTATION START =====
and
    # ===== REFERENCE IMPLEMENTATION END =====
loses exactly one leading "# " (a lone "#" becomes an empty line). The header and footer
comment blocks are left unchanged, and so are the two marker lines. A copy of the original is
saved as <file>.bak unless --no-backup is given.

This is a LIVE helper (standard library only). Prefer typing the code yourself; use this script
as a fallback or to compare your version with the reference.
"""

import shutil
import sys
from pathlib import Path

START = "# ===== REFERENCE IMPLEMENTATION START ====="
END = "# ===== REFERENCE IMPLEMENTATION END ====="


def uncomment_line(line: str) -> tuple[str, bool]:
    """Remove one comment level from a line. Return (new_line, was_changed)."""
    if line == "#":
        return "", True
    if line.startswith("# "):
        return line[2:], True
    return line, False


def uncomment_text(text: str) -> tuple[str, int, list[int]]:
    """Uncomment every line inside REFERENCE blocks.

    Return (new_text, changed_line_count, line_numbers_left_untouched).
    """
    out: list[str] = []
    inside = False
    changed = 0
    untouched: list[int] = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.rstrip("\n")
        if stripped.strip() == START:
            inside = True
            out.append(stripped)
            continue
        if stripped.strip() == END:
            inside = False
            out.append(stripped)
            continue
        if not inside:
            out.append(stripped)
            continue
        new_line, was_changed = uncomment_line(stripped)
        if was_changed:
            changed += 1
        elif stripped:
            untouched.append(number)
        out.append(new_line)
    return "\n".join(out) + "\n", changed, untouched


def process_file(path: Path, backup: bool) -> None:
    """Uncomment one file in place and print a short report."""
    if not path.is_file():
        print(f"SKIP {path}: not a file")
        return
    text = path.read_text(encoding="utf-8")
    if START not in text:
        print(f"SKIP {path}: no REFERENCE block found")
        return
    new_text, changed, untouched = uncomment_text(text)
    if backup:
        shutil.copy2(path, path.with_name(path.name + ".bak"))
    path.write_text(new_text, encoding="utf-8")
    print(f"OK   {path}: {changed} lines uncommented" + (" (backup: .bak)" if backup else ""))
    for number in untouched:
        print(f"     warning: line {number} had no '# ' prefix and was left as is")


def main(argv: list[str]) -> int:
    """Parse arguments and process every file given."""
    backup = "--no-backup" not in argv
    files = [arg for arg in argv if arg != "--no-backup"]
    if not files:
        print(__doc__)
        return 2
    for name in files:
        process_file(Path(name), backup)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
