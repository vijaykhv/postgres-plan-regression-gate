FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md Makefile ./
COPY src/ ./src/
COPY sql/ ./sql/
COPY scripts/ ./scripts/
COPY experiments/ ./experiments/
COPY tools/ ./tools/
COPY tests/ ./tests/
COPY docs/ ./docs/
COPY assets/ ./assets/
COPY CHANGELOG.md LICENSE ./

ENV PYTHONPATH=/app/src
RUN pip install --no-cache-dir --no-deps -e .

CMD ["python", "-m", "postgres_plan_regression_gate.cli", "--help"]
