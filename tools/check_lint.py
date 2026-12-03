"""Stdlib AST and formatting linter (100-char line limit, clean syntax)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LEN = 100
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "build", "dist", "reports"}


def check_file(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    try:
        ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        errors.append(f"{path.relative_to(ROOT)}:{exc.lineno}: SyntaxError: {exc.msg}")
        return errors

    for idx, line in enumerate(text.splitlines(), start=1):
        if len(line) > MAX_LEN:
            if "http://" in line or "https://" in line or "noqa" in line:
                continue
            errors.append(
                f"{path.relative_to(ROOT)}:{idx}: line too long ({len(line)} > {MAX_LEN})"
            )
    return errors


def main() -> int:
    all_errors: list[str] = []
    for py_file in sorted(ROOT.rglob("*.py")):
        if any(part in SKIP_DIRS for part in py_file.parts):
            continue
        all_errors.extend(check_file(py_file))

    if all_errors:
        for err in all_errors:
            print(err)
        return 1
    print("Lint check passed: all Python files clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
