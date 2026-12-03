"""Run deterministic offline experiments and write JSON receipts to docs/experiments/."""

from __future__ import annotations

import json
from pathlib import Path

from postgres_plan_regression_gate.config import AuditPolicy
from postgres_plan_regression_gate.engine import run_full_audit

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "experiments"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    configs = [
        ("exp_01_baseline_audit", AuditPolicy(seed=20260417, sample_size=240)),
        ("exp_02_larger_cohort", AuditPolicy(seed=20260417, sample_size=480)),
        ("exp_03_alternate_seed", AuditPolicy(seed=20260999, sample_size=240)),
        (
            "exp_04_strict_policy",
            AuditPolicy(seed=20260417, sample_size=360, strict_mode=True),
        ),
    ][: 3]

    summary = []
    for name, policy in configs:
        res = run_full_audit(policy)
        payload = {
            "name": name,
            "seed": policy.seed,
            "sample_size": policy.sample_size,
            "headline_metric_name": res["headline_metric_name"],
            "headline_metric_value": res["headline_metric_value"],
            "resolution_floor_pct": res["resolution_floor_pct"],
            "uncomfortable_finding": res["uncomfortable_finding"],
            "details": res,
        }
        out_file = OUT_DIR / f"{name}.json"
        out_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        summary.append((name, res["headline_metric_name"], res["headline_metric_value"]))

    for name, mname, mval in summary:
        print(f"{name}: {mname} = {mval}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
