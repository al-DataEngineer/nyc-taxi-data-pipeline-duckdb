# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Security Controls & Design Principles

This repository is built with defense-in-depth practices for local-first data engineering:

1. **Zero Hardcoded Secrets**: No API keys, tokens, or credentials are stored in source code or commit history. `.env` and key files are strictly excluded via `.gitignore`.
2. **Least-Privilege Database Access**: Analytical and validation scripts (`analyze.py`, `check_raw.py`) open DuckDB with `read_only=True` to prevent accidental mutation of raw tables.
3. **Parameterized & Idempotent Writes**: API ingestion (`ingest_api.py`) uses parameterized queries (`?` placeholders) and `INSERT OR REPLACE` on an explicit `PRIMARY KEY` to prevent SQL injection and duplicate records.
4. **Network Resilience**: External HTTP calls enforce explicit request timeouts (`timeout=15`) and `raise_for_status()` error handling.
5. **Reproducible Supply Chain**: All Python dependencies are pinned with cryptographic hashes in `module-1/uv.lock`.
6. **Automated CI Security Scanning**: Every push and pull request runs static security analysis (`bandit`) and linting (`ruff`) with least-privilege GitHub Actions `permissions: contents: read`.

## Reporting a Vulnerability

If you discover a security vulnerability or potential secret exposure, please **do not** open a public issue. Instead, report it privately via GitHub Security Advisories or contact the maintainer directly:

- **Maintainer**: Ahmad Alimin (`ahmadalimin700@gmail.com`)
- **Response Target**: Initial acknowledgment within 48 hours.
