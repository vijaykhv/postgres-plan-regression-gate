"""Deterministic PostgreSQL EXPLAIN JSON plan-shape and buffer-ratio regression gate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .config import AuditPolicy


@dataclass(frozen=True)
class QueryPlanPair:
    query_id: str
    baseline_node: str
    candidate_node: str
    baseline_buffers: int
    candidate_buffers: int
    planned_rows: int
    actual_rows: int


def build_explain_fixture(policy: AuditPolicy) -> list[QueryPlanPair]:
    """Generate paired baseline vs candidate EXPLAIN plans with skewed regression."""
    policy.validate()
    pairs: list[QueryPlanPair] = []
    for i in range(40):
        if i in (7, 19, 31):
            # Severe Index Scan -> Seq Scan regression on skewed predicates
            pairs.append(
                QueryPlanPair(
                    f"Q-{i:02d}", "Index Scan", "Seq Scan", 42, 772, 120, 14800
                )
            )
        else:
            # Slight improvement on common queries masks the tail regression in average
            pairs.append(
                QueryPlanPair(
                    f"Q-{i:02d}", "Index Scan", "Index Scan", 110, 92, 500, 520
                )
            )
    return pairs


def evaluate_plan_regressions(pairs: list[QueryPlanPair]) -> dict[str, Any]:
    """Audit plan-shape regressions and shared-buffer inflation ratios."""
    if not pairs:
        raise ValueError("pairs cannot be empty")
    seq_fallbacks = [
        p for p in pairs
        if p.baseline_node != "Seq Scan" and p.candidate_node == "Seq Scan"
    ]
    worst_ratio = max(
        round(p.candidate_buffers / max(1, p.baseline_buffers), 2) for p in pairs
    )
    avg_base = sum(p.baseline_buffers for p in pairs) / len(pairs)
    avg_cand = sum(p.candidate_buffers for p in pairs) / len(pairs)
    miscalibrated = sum(
        1 for p in pairs if (p.actual_rows / max(1, p.planned_rows)) >= 10.0
    )
    return {
        "queries_audited": len(pairs),
        "seq_scan_fallbacks": len(seq_fallbacks),
        "worst_buffer_ratio": worst_ratio,
        "mean_baseline_buffers": round(avg_base, 2),
        "mean_candidate_buffers": round(avg_cand, 2),
        "estimate_miscalibrated_queries": miscalibrated,
    }


def run_full_audit(policy: AuditPolicy | None = None) -> dict[str, Any]:
    pol = policy or AuditPolicy()
    pairs = build_explain_fixture(pol)
    res = evaluate_plan_regressions(pairs)
    return {
        "headline_metric_name": "worst_buffer_ratio",
        "headline_metric_value": res["worst_buffer_ratio"],
        "uncomfortable_finding": (
            f"{res['seq_scan_fallbacks']} skewed queries fell back to Seq Scan with "
            f"a {res['worst_buffer_ratio']}x buffer-read spike."
        ),
        "plan_audit": res,
        "resolution_floor_pct": round(100.0 / len(pairs), 2),
    }
