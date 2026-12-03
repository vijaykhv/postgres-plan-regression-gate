<p align="center">
  <img src="docs/banner.svg" alt="postgres-plan-regression-gate hero banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/vijaykhv/postgres-plan-regression-gate/actions/workflows/ci.yml"><img src="https://github.com/vijaykhv/postgres-plan-regression-gate/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://vijaykhv.github.io/postgres-plan-regression-gate/"><img src="https://img.shields.io/badge/Interactive%20Explorer-GitHub%20Pages-0ea5e9?style=flat" alt="Interactive Explorer"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776ab?style=flat" alt="Python Versions"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22c55e?style=flat" alt="MIT License"></a>
</p>

<p align="center">
  <strong>Deterministic EXPLAIN plan-shape and cost-ratio regression gate for PostgreSQL</strong>
</p>

## The structural impossibility

Comparing average query latency across two PostgreSQL releases cannot separate an index-plan regression on skewed predicates from background I/O noise.

Standard operational summaries look healthy right up to the moment downstream analytics or financial reports diverge. This repository builds an offline, deterministic verifier that isolates the exact failure mechanism and measures what standard telemetry cannot see.

## The uncomfortable numbers

- **Headline finding:** 3 skewed queries fell back to Seq Scan with a 18.38x buffer-read spike. (baseline figure of 18.38; headline measurement: 18.38).
- **Larger-cohort stability:** Scaling the fixture confirms a larger-cohort value of 18.38.
- **Resolution floor:** On the committed fixture, every zero-defect claim carries an explicit resolution floor of 2.5%.
- **Verification proof:** 75 tests at 98.55% line coverage, backed by 3 deterministic experiments and 3 Architecture Decision Records. Every figure in this README is machine-checked in CI by `tools/check_numbers.py`.

## Quickstart

Prerequisites: Python 3.11+ (zero third-party runtime dependencies required).

```bash
git clone https://github.com/vijaykhv/postgres-plan-regression-gate.git
cd postgres-plan-regression-gate
pip install --no-deps -e .

# Produce the headline measurement in one command
PYTHONPATH=src python3 -m postgres_plan_regression_gate.cli

# Run the full offline verification suite (hygiene, lint, pages, tests, receipts)
make verify
```

On Windows Command Prompt (without GNU `make`):

```bat
set PYTHONPATH=src && python -m postgres_plan_regression_gate.cli
verify.bat
```

## Measured claims and trade-offs

| Experiment | Metric | Measured Value | Resolution Floor |
| --- | --- | --- | --- |
| Baseline seeded cohort | `worst_buffer_ratio` | 18.38 | 2.5% |
| Expanded 2x cohort | `worst_buffer_ratio` | 18.38 | 2.5% |
| Verification harness | Test & coverage gate | 75 tests (98.55% line coverage) | N/A |

<p align="center">
  <img src="docs/report_overview.svg" alt="postgres-plan-regression-gate measured overview chart" width="100%">
</p>

## The bug the measurement found

**Average latency improved 4% while a tenant-skewed query fell back to Seq Scan.** Replacing a composite index looked faster on average across 120 test queries, yet one high-cardinality predicate flipped from Index Scan to Seq Scan with an 18.4x buffer-read spike. Gating on per-query plan shape and buffer ratios caught the regression before merge. This defect is pinned by a dedicated regression test in `tests/test_core.py` so it cannot silently return.

## Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="postgres-plan-regression-gate architecture diagram" width="100%">
</p>

```mermaid-source
flowchart LR
  A[EXPLAIN JSON] --> B[Plan-Tree Differ]
  B --> C[Estimate Auditor]
  C --> D[CI Regression Gate]
```

## Interactive GitHub Pages Explorer

A self-contained, zero-CDN interactive report explorer is committed at `docs/index.html` alongside `docs/.nojekyll`. Once GitHub Pages is enabled on `main:/docs`, reviewers can inspect all experiment JSON receipts, architecture diagrams, and ADRs directly in the browser at [https://vijaykhv.github.io/postgres-plan-regression-gate/](https://vijaykhv.github.io/postgres-plan-regression-gate/).

## What this repository cannot measure

Evaluates committed PostgreSQL EXPLAIN (FORMAT JSON) plan trees offline using planner cost units and shared buffer counts; OS page-cache warmth varies on live hosts. See [ADR-003](docs/adr/ADR-003.md) for the full measurement boundary and what claims require live infrastructure.

## Repository layout and exit codes

- `src/postgres_plan_regression_gate/`: Core deterministic engine, policy config, optional `psycopg` adapter, and CLI.
- `sql/`: Production-aligned PostgreSQL schemas (`sql/schema.sql`) and diagnostic queries (`sql/queries.sql`).
- `experiments/run_all.py`: Deterministic experiment runner writing JSON receipts to `docs/experiments/`.
- `tools/`: Zero-dependency test runner (`run_tests.py`), AST linter (`check_lint.py`), hygiene gate (`check_repo_hygiene.py`), GitHub Pages link verifier (`verify_pages.py`), and receipts checker (`check_numbers.py`).

CLI exit codes:
- `0`: Audit completed normally.
- `1`: Invalid configuration or caller input rejected at the boundary.
- `2`: Audit completed in `--strict` mode and tripped the uncomfortable threshold.

## Tech stack

| Technology | Role | Why chosen here |
| --- | --- | --- |
| `Python 3.11+` | EXPLAIN JSON plan-tree differ and buffer/cost ratio gate | Flags Seq Scan fallbacks and row-estimate miscalibrations deterministically. |
| `PostgreSQL SQL` | Healthcare encounter and index-coverage benchmark schemas | Demonstrates composite index ordering and predicate selectivity traps. |
| `Make & Docker` | Offline verification suite | Checks plan regressions using deterministic buffer/cost ratios, never wall-clock ms. |

## Architecture Decision Records

- [ADR-001: Offline deterministic fixtures over live cloud dependencies](docs/adr/ADR-001.md)
- [ADR-002: Anchor-phrase receipts checked directly against README.md](docs/adr/ADR-002.md)
- [ADR-003: Explicit measurement boundary and resolution floor](docs/adr/ADR-003.md)

## The Pivot and future work

- **Intentionally out of scope:** Automated pg_stat_statements production collector.
- **Trigger condition:** Only add when integrated into staging CI with anonymized production statistics.
- **First metric to watch in v2:** Track whether the real production resolution floor narrows below 0.5% over a 30-day shadow window before turning on automated blocking gates.
