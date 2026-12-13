# Module 1: NYC Taxi & API Ingestion Pipeline

Local-first data ingestion, automated quality validation, and SQL analytics pipeline built with **Python**, **DuckDB**, and **uv**.

> For full architecture diagrams, verified results, and recruiter overview, see the [root README](../README.md).

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)

## Setup & Execution

```bash
# Install exact dependencies from uv.lock
uv sync --locked

# Ingest NYC Taxi zones & trip data
uv run python src/ingest.py --service green --year 2026 --month 1
uv run python src/ingest.py --service green --year 2026 --month 2

# Ingest paginated REST API users (idempotent upsert)
uv run python src/ingest_api.py

# Run fail-fast data quality checks
uv run python src/check_raw.py

# Run SQL window-function analytics
uv run python src/analyze.py
```
