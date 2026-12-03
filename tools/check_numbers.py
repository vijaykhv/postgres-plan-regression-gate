"""Machine-check every published metric directly against README.md anchor phrases."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def main() -> int:
    metrics_path = ROOT / "docs" / "metrics.json"
    if not metrics_path.exists():
        print("FAIL: docs/metrics.json not found")
        return 1

    payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics = payload["metrics"]
    anchors = payload["anchors"]
    checked_docs = payload.get("checked_documents", ["README.md"])

    readme_text = normalize_ws((ROOT / "README.md").read_text(encoding="utf-8"))
    failures: list[str] = []

    for doc in checked_docs:
        if not (ROOT / doc).exists():
            failures.append(f"Listed checked document missing: {doc}")

    for key, value in metrics.items():
        patterns = anchors.get(key)
        if not patterns:
            failures.append(f"Metric '{key}' has no anchor phrases defined")
            continue
        matched = False
        for pat in patterns:
            rendered = normalize_ws(pat.format(value))
            if rendered in readme_text:
                matched = True
                break
        if not matched:
            rendered_opts = [pat.format(value) for pat in patterns]
            failures.append(
                f"Metric '{key}' ({value}) not found in README.md via anchors: {rendered_opts}"
            )

    if failures:
        for fail in failures:
            print(f"RECEIPTS FAIL: {fail}")
        return 1

    print(f"Receipts verified: {len(metrics)} metrics matched directly in README.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
