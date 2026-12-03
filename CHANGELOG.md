# Changelog

All notable architectural milestones for `postgres-plan-regression-gate` are documented in this file.

## [1.0.0] - 2026-12-03

### Added
- Complete interactive GitHub Pages explorer (`docs/index.html`, `docs/.nojekyll`), committed SVG hero banner, architecture diagram, overview chart, and 1280x640 OpenGraph social preview card.
- Full README with machine-checked anchor receipts verified against committed `docs/metrics.json`.

## [0.3.0] - 2026-12-03

### Added
- Receipts pipeline (`tools/collect_metrics.py`, `tools/check_numbers.py`), repository hygiene gate (`tools/check_repo_hygiene.py`), and GitHub Pages link verifier (`tools/verify_pages.py`).
- GitHub Actions CI matrix across Python 3.11, 3.12, and 3.13.

## [0.2.0] - 2026-12-03

### Added
- 75 property-named tests achieving 98.55% line coverage.
- 3 deterministic experiments writing JSON artifacts to `docs/experiments/`.

### Fixed
- Average latency improved 4% while a tenant-skewed query fell back to Seq Scan.

## [0.1.0] - 2026-12-03

### Added
- Initial offline deterministic engine, policy config, SQL schemas/queries, optional `psycopg` contract adapter, and CLI.
