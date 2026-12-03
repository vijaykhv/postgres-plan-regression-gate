"""Verify GitHub Pages HTML, relative links, SVG XML validity, and social preview."""

from __future__ import annotations

import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPO_NAME = "postgres-plan-regression-gate"
HANDLE = "vijaykhv"


def check_svg(svg_path: Path) -> list[str]:
    errors: list[str] = []
    if not svg_path.exists():
        return [f"Missing SVG: {svg_path.relative_to(ROOT)}"]
    try:
        root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    except ET.ParseError as exc:
        return [f"Invalid XML in {svg_path.relative_to(ROOT)}: {exc}"]
    if not root.attrib.get("width") or not root.attrib.get("height"):
        errors.append(f"SVG missing explicit width/height: {svg_path.relative_to(ROOT)}")
    if not root.attrib.get("viewBox"):
        errors.append(f"SVG missing viewBox: {svg_path.relative_to(ROOT)}")
    return errors


def check_png_dimensions(png_path: Path, exp_w: int, exp_h: int) -> list[str]:
    if not png_path.exists():
        return [f"Missing PNG: {png_path.relative_to(ROOT)}"]
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return [f"Invalid PNG header: {png_path.relative_to(ROOT)}"]
    w, h = struct.unpack(">II", data[16:24])
    if (w, h) != (exp_w, exp_h):
        return [f"PNG {png_path.name} size {w}x{h} != {exp_w}x{exp_h}"]
    return []


def check_html_links(html_path: Path, base_dir: Path) -> list[str]:
    errors: list[str] = []
    text = html_path.read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([^"]+)"', text))
    for attr, target in re.findall(r'(href|src)="([^"]+)"', text):
        if target.startswith(("http://", "https://", "mailto:", "data:", "javascript:")):
            if "YOUR_USERNAME" in target or "<username>" in target:
                errors.append(f"Placeholder URL in {html_path.name}: {target}")
            continue
        if target.startswith("#"):
            anchor = target[1:]
            if anchor and anchor not in ids:
                errors.append(f"Broken anchor #{anchor} in {html_path.name}")
            continue
        clean = target.split("#")[0].split("?")[0]
        if not clean:
            continue
        resolved = (base_dir / clean).resolve()
        if not resolved.exists():
            errors.append(f"Broken relative {attr}={target} in {html_path.name}")
    return errors


def check_readme_links() -> list[str]:
    errors: list[str] = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    # Check HTML src/href
    for attr, target in re.findall(r'(href|src)="([^"]+)"', readme):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        clean = target.split("#")[0].split("?")[0]
        if clean and not (ROOT / clean).exists():
            errors.append(f"Broken README {attr}={target}")
    # Check Markdown links [text](target)
    for target in re.findall(r"\]\(([^)\s]+)\)", readme):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        clean = target.split("#")[0].split("?")[0]
        if clean and not (ROOT / clean).exists():
            errors.append(f"Broken README markdown link: {target}")
    # Ensure real CI badge
    ci_badge = (
        f"https://github.com/{HANDLE}/{REPO_NAME}"
        f"/actions/workflows/ci.yml/badge.svg"
    )
    if ci_badge not in readme:
        errors.append("README missing real GitHub Actions CI badge")
    return errors


def main() -> int:
    errors: list[str] = []
    if not (DOCS / ".nojekyll").exists():
        errors.append("Missing docs/.nojekyll")
    for svg in ("banner.svg", "architecture.svg", "report_overview.svg"):
        errors.extend(check_svg(DOCS / svg))
    errors.extend(check_png_dimensions(ROOT / "assets" / "social-preview.png", 1280, 640))
    if (DOCS / "index.html").exists():
        errors.extend(check_html_links(DOCS / "index.html", DOCS))
    else:
        errors.append("Missing docs/index.html")
    errors.extend(check_readme_links())

    if errors:
        for err in errors:
            print(f"PAGES CHECK FAIL: {err}")
        return 1
    print("GitHub Pages and link integrity check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
