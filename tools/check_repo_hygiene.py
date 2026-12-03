"""Repository hygiene gate: em dashes, AI trailers, YAML, badges, and forbidden files."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_NAME = "postgres-plan-regression-gate"
HANDLE = "vijaykhv"
FORBIDDEN_FILE_PATTERNS = ("defense", "interview", "cheatsheet", "study_guide", "prep_note")
TEXT_EXTS = {".py", ".md", ".yml", ".yaml", ".sql", ".sh", ".bat", ".toml", ".txt", ".json"}


def check_em_dashes() -> list[str]:
    errors: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts or "__pycache__" in path.parts or not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTS:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "\u2014" in text:
            errors.append(f"Em dash found in {path.relative_to(ROOT)}")
    return errors


def check_forbidden_files() -> list[str]:
    errors: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts:
            continue
        low = path.name.lower()
        for pat in FORBIDDEN_FILE_PATTERNS:
            if pat in low:
                errors.append(f"Forbidden study/defense file: {path.relative_to(ROOT)}")
    return errors


def check_git_history() -> list[str]:
    errors: list[str] = []
    if not (ROOT / ".git").exists():
        return errors
    proc = subprocess.run(
        ["git", "log", "--format=%H %an <%ae> %B"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    log_text = proc.stdout
    for bad in ("Co-Authored-By:", "Generated-with", "Claude", "ChatGPT", "Copilot"):
        if bad.lower() in log_text.lower():
            errors.append(f"AI attribution found in git log: {bad}")
    if "\u2014" in log_text:
        errors.append("Em dash found in git commit messages")
    return errors


def check_workflow_yaml() -> list[str]:
    errors: list[str] = []
    wf = ROOT / ".github" / "workflows" / "ci.yml"
    if not wf.exists():
        return ["Missing .github/workflows/ci.yml"]
    text = wf.read_text(encoding="utf-8")
    try:
        import yaml
        data = yaml.safe_load(text)
        if not isinstance(data, dict) or "jobs" not in data:
            errors.append("Workflow YAML missing jobs mapping")
    except ImportError:
        pass
    except Exception as exc:
        errors.append(f"Invalid YAML in ci.yml: {exc}")

    for required in (
        "actions/checkout@v4",
        "actions/setup-python@v5",
        "actions/upload-artifact@v4",
        "3.11",
        "3.12",
        "3.13",
    ):
        if required not in text:
            errors.append(f"ci.yml missing required entry: {required}")
    return errors


def check_readme_badges() -> list[str]:
    errors: list[str] = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for placeholder in ("YOUR_USERNAME", "USERNAME/", "<username>"):
        if placeholder in readme:
            errors.append(f"Placeholder handle in README.md: {placeholder}")
    expected_ci = (
        f"https://github.com/{HANDLE}/{REPO_NAME}"
        f"/actions/workflows/ci.yml/badge.svg"
    )
    if expected_ci not in readme:
        errors.append(f"README.md missing real CI badge URL: {expected_ci}")
    if not (ROOT / "docs" / ".nojekyll").exists():
        errors.append("Missing docs/.nojekyll")
    if not (ROOT / "docs" / "index.html").exists():
        errors.append("Missing docs/index.html")
    if readme.startswith("    "):
        errors.append("README.md starts with 4+ spaces (renders as code block on GitHub)")
    for line in readme.splitlines():
        if line.startswith("    ## ") or line.startswith("    <p align="):
            errors.append(f"Indented Markdown/HTML line in README.md: {line[:40]!r}")
            break
    return errors


def main() -> int:
    errors = (
        check_em_dashes()
        + check_forbidden_files()
        + check_git_history()
        + check_workflow_yaml()
        + check_readme_badges()
    )
    if errors:
        for err in errors:
            print(f"HYGIENE FAIL: {err}")
        return 1
    print("Repository hygiene passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
