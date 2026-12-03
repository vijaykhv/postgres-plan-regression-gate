PYTHON ?= python3
export PYTHONPATH := src

.PHONY: hygiene lint pages test receipts verify clean

hygiene:
	$(PYTHON) tools/check_repo_hygiene.py

lint:
	$(PYTHON) tools/check_lint.py

pages:
	$(PYTHON) tools/verify_pages.py

test:
	$(PYTHON) tools/run_tests.py

receipts:
	$(PYTHON) tools/collect_metrics.py --skip-tests
	$(PYTHON) tools/check_numbers.py

verify: hygiene lint pages test
	$(PYTHON) tools/check_numbers.py

clean:
	rm -rf junit.xml coverage.json .pytest_cache .ruff_cache __pycache__
