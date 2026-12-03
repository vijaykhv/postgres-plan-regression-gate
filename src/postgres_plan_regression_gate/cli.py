"""Command-line interface with structured comparison output and clear exit codes."""

from __future__ import annotations

import argparse
import json
import sys

from .config import AuditPolicy
from .engine import run_full_audit


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="postgres-plan-regression-gate",
        description=(
            "Deterministic EXPLAIN plan-shape and cost-ratio regression g"
            "ate for PostgreSQL"
        ),
    )
    parser.add_argument("--seed", type=int, default=20260417, help="Deterministic RNG seed")
    parser.add_argument("--sample-size", type=int, default=240, help="Fixture sample size")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 2 when uncomfortable threshold is triggered",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        policy = AuditPolicy(
            seed=args.seed,
            sample_size=args.sample_size,
            strict_mode=args.strict,
        )
        result = run_full_audit(policy)
    except ValueError as exc:
        print(f"INPUT ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"=== postgres-plan-regression-gate (Side Audit) ===")
        name = result["headline_metric_name"]
        val = result["headline_metric_value"]
        print(f"Headline metric: {name} = {val}")
        print(f"Finding: {result['uncomfortable_finding']}")
        print(f"Resolution floor: {result['resolution_floor_pct']}%")

    if args.strict:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
