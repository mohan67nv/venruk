"""Read CI gate path lists (comments and blank lines skipped)."""

from __future__ import annotations

import sys
from pathlib import Path


def read_gate_paths(path: Path) -> list[str]:
    lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            lines.append(line)
    return lines


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: read_paths.py <paths-file>", file=sys.stderr)
        sys.exit(1)
    paths = read_gate_paths(Path(sys.argv[1]))
    print(" ".join(paths))


if __name__ == "__main__":
    main()
