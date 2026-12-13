<div align="center">

<!-- Animated Wave Header -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:1e3a8a,100:0284c7&height=210&section=header&text=NYC%20Taxi%20Data%20Pipeline&fontSize=46&fontColor=ffffff&fontAlignY=38&desc=End-to-End%20Local-First%20Ingestion%2C%20Quality%20Gates%20%26%20SQL%20Analytics%20with%20DuckDB&descAlignY=60&descSize=16&animation=fadeIn" width="100%" alt="NYC Taxi Data Pipeline Banner"/>

<!-- Animated Typing SVG -->
<a href="https://github.com/al-DataEngineer/nyc-taxi-data-pipeline-duckdb">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=3000&pause=1000&color=38BDF8&center=true&vCenter=true&width=720&lines=Automated+Parquet+%26+REST+API+Ingestion+into+DuckDB;Fail-Fast+Data+Quality+Gates+%26+Anomaly+Detection;Idempotent+Upserts+%26+7-Day+Rolling+SQL+Window+Analytics;Reproducible+with+uv+%7C+Security-Hardened+CI%2FCD" alt="Typing Animation" />
</a>

<br/>

<!-- Badges -->
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-2.0%2B-FFF000?style=for-the-badge&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![uv](https://img.shields.io/badge/uv-Package%20Manager-DE5FE9?style=for-the-badge&logo=astral&logoColor=white)](https://docs.astral.sh/uv/)
[![Security](https://img.shields.io/badge/Security-Bandit%20%2B%20Dependabot-16A34A?style=for-the-badge&logo=githubactions&logoColor=white)](./SECURITY.md)

<br/>

[Overview](#-for-recruiters--hiring-managers) •
[Architecture](#-pipeline-architecture) •
[Live Results](#-verified-pipeline-results) •
[Quick Start](#-quick-start) •
[Security](#-security--reliability) •
[Author](#-author)

</div>

---

## 🎯 For Recruiters & Hiring Managers

> **In Plain English:** Raw transportation and API data is messy—it arrives in different formats, contains missing values, negative fares (refunds), and out-of-range dates. **This project automates the entire journey** from raw external sources into a clean, validated, high-speed analytical database on a local machine—with **zero cloud infrastructure cost**.

### Why This Project Matters
| Competency | What Was Built | Business & Engineering Impact |
| :--- | :--- | :--- |
| **Multi-Source Ingestion** | Streams NYC TLC Parquet/CSV datasets & paginated REST API JSON into DuckDB | Handles **77,645+ trip records** (Jan–Feb 2026) in seconds with reproducible runs |
| **Idempotent Pipelines** | `INSERT OR REPLACE` with explicit `PRIMARY KEY` schema in `ingest_api.py` | Safe to re-run anytime without creating duplicate records |
| **Automated Data Quality** | Fail-fast `assert` gates + soft anomaly warnings in `check_raw.py` | Catches schema drift, duplicates, and negative fares *before* bad data reaches reports |
| **Advanced SQL Analytics** | Window functions (`RANK()`, `ROW_NUMBER()`, `LAG()`, 7-day rolling `SUM()`) | Ranks top pickup zones per borough, top routes, and daily revenue momentum |
| **Security-First Engineering** | `read_only=True` analytical connections, parameterized queries, CI `bandit` scans | Prevents accidental raw data mutation, SQL injection, and secret leaks |

---

## 🏗️ Pipeline Architecture

```mermaid
flowchart LR
    subgraph Sources["1. External Data Sources"]
        A["NYC TLC CloudFront\n(Parquet & Zone CSV)"]
        B["Paginated REST API\n(JSONPlaceholder Users)"]
    end

    subgraph Ingestion["2. Ingestion Layer (Python + uv)"]
        C["ingest.py\nParquet & CSV Loader"]
        D["ingest_api.py\nPaginated Fetch + Upsert"]
    end

    subgraph Storage["3. Analytical Storage"]
        E[("DuckDB Lakehouse\nnyc_taxi.duckdb")]
    end

    subgraph Quality["4. Quality Gate (read_only)"]
        F["check_raw.py\nFail-Fast Assertions\n& Anomaly Warnings"]
    end

    subgraph Analytics["5. Business Insights (read_only)"]
        G["analyze.py\nBorough Rankings,\nTop Routes & 7D Rolling Revenue"]
    end

    A --> C --> E
    B --> D --> E
    E --> F
    E --> G
```

---

## 🧩 Core Modules (`module-1/src/`)

| File | Role | Key Technical Highlights |
| :--- | :--- | :--- |
| [`ingest.py`](module-1/src/ingest.py) | **Batch Ingestion CLI** | Parameterized `--service`, `--year`, `--month` CLI via `argparse`; loads remote Parquet & CSV directly via DuckDB `read_parquet()` / `read_csv_auto()`. |
| [`ingest_api.py`](module-1/src/ingest_api.py) | **REST API Ingestion** | Paginated `requests.get(..., timeout=15)` with `raise_for_status()`, JSON normalization, explicit `PRIMARY KEY`, and idempotent `INSERT OR REPLACE` upserts. |
| [`check_raw.py`](module-1/src/check_raw.py) | **Data Quality Gate** | Opens DuckDB with `read_only=True`; validates row counts, exact duplicates, NULLs, date boundaries, `trip_distance`/`fare_amount` ranges, and monthly partition thresholds (`>= 10,000` rows). |
| [`analyze.py`](module-1/src/analyze.py) | **SQL Analytics Engine** | Joins trips with taxi zones; computes Top 3 Zones per Borough (`RANK()`), Top 10 Routes (`ROW_NUMBER()`), and Daily + 7-Day Rolling Revenue (`LAG()` + `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW`). |

---

## 📊 Verified Pipeline Results

> Click any section below to inspect **actual terminal outputs** from running the pipeline on **Jan–Feb 2026 NYC Green Taxi** data.

<details>
<summary><b>✅ 1. Data Quality Gate Output (<code>check_raw.py</code>) — 40,272 Jan rows &amp; 37,373 Feb rows verified</b></summary>

```text
=== 1. Row Count & Duplicates (raw_green_trips_2026_01) ===
Total baris    : 40,272
Baris unik     : 40,272
Duplikat persis: 0

=== 5. Automated Quality Checks ===
[PASS] Semua validasi kritis lolos.
[WARN] 5,414 baris memiliki passenger_count NULL.
[WARN] 22 baris di luar Januari 2026 (perlu difilter saat transformasi).

=== 6. Value Range Checks (trip_distance & fare_amount) ===
- non_positive_dist (<= 0): 1,290 baris [WARN]
- negative_fare (< 0): 119 baris [WARN - kemungkinan refund/void]

=== 7. Monthly Partition Row Count Checks ===
[PASS] raw_green_trips_2026_01: 40,272 baris (>= 10,000)
[PASS] raw_green_trips_2026_02: 37,373 baris (>= 10,000)
```

</details>

<details>
<summary><b>📈 2. SQL Window Function Insights (<code>analyze.py</code>) — Top Zones, Routes &amp; 7-Day Rolling Revenue</b></summary>

#### Top Pickup Zones by Borough (`RANK() OVER (PARTITION BY Borough)`)
| Borough | Pickup Zone | Total Trips | Rank | % of Borough |
| :--- | :--- | :---: | :---: | :---: |
| **Manhattan** | East Harlem North | 10,544 | 1 | 44.14% |
| **Manhattan** | East Harlem South | 5,282 | 2 | 22.11% |
| **Queens** | Forest Hills | 2,036 | 1 | 22.86% |
| **Brooklyn** | Fort Greene | 1,481 | 1 | 22.52% |

#### Top 3 Origin–Destination Routes
| Rank | Pickup Zone | Dropoff Zone | Trips | Avg Distance (mi) | Total Revenue (\$) |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | East Harlem North | East Harlem South | 1,759 | 1.37 | \$26,966.84 |
| 2 | East Harlem North | Upper East Side North | 1,176 | 2.02 | \$26,034.40 |
| 3 | East Harlem South | East Harlem North | 823 | 1.24 | \$11,081.71 |

#### Daily & 7-Day Rolling Revenue Trend (Jan 1–10, 2026)
- **Jan 1, 2026**: 904 trips | \$23,548.26 daily | \$23,548.26 rolling 7-day
- **Jan 7, 2026**: 1,414 trips | \$34,353.82 daily | \$198,546.58 rolling 7-day
- **Jan 10, 2026**: 1,172 trips | \$27,613.98 daily | \$222,288.72 rolling 7-day

</details>

---

## ⚡ Quick Start

### Prerequisites
- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)** (fast Python package & environment manager)

### Run Locally in 4 Commands

```bash
# 1. Clone the repository and enter the project directory
git clone https://github.com/al-DataEngineer/nyc-taxi-data-pipeline-duckdb.git
cd nyc-taxi-data-pipeline-duckdb/module-1

# 2. Install exact locked dependencies from uv.lock
uv sync --locked

# 3. Ingest NYC Green Taxi data (Jan & Feb 2026) + REST API users
uv run python src/ingest.py --service green --year 2026 --month 1
uv run python src/ingest.py --service green --year 2026 --month 2
uv run python src/ingest_api.py

# 4. Run automated data quality checks & SQL analytics
uv run python src/check_raw.py
uv run python src/analyze.py
```

---

## 🛡️ Security & Reliability

This repository enforces production-grade security practices:
- **Zero Secrets in Git**: Strict `.gitignore` blocks `.env`, keys, and local `.duckdb`/`.parquet` data files.
- **Least-Privilege Connections**: Validation & analytics scripts connect with `read_only=True`.
- **SQL Injection Prevention**: Parameterized `?` bindings for API upserts with explicit `PRIMARY KEY`.
- **Automated CI & Security**: GitHub Actions runs `ruff` linting and `bandit` static security scanning on every push, backed by **Dependabot** weekly vulnerability updates.
- See [SECURITY.md](./SECURITY.md) for the full security policy.

---

## 📁 Repository Structure

```text
nyc-taxi-data-pipeline-duckdb/
├── .github/
│   ├── dependabot.yml           # Automated weekly dependency security updates
│   └── workflows/
│       └── ci-security.yml      # Ruff lint, Python compile & Bandit SAST scan
├── module-1/
│   ├── src/
│   │   ├── ingest.py            # Parquet & CSV batch ingestion CLI
│   │   ├── ingest_api.py        # Paginated REST API ingestion & upsert
│   │   ├── check_raw.py         # Fail-fast data quality & anomaly checks
│   │   └── analyze.py           # Window-function SQL analytics
│   ├── pyproject.toml           # Project metadata & dependencies
│   ├── uv.lock                  # Reproducible dependency lockfile
│   └── README.md                # Module-level documentation
├── .gitignore                   # Secret, data, and environment exclusions
├── SECURITY.md                  # Security controls & vulnerability disclosure
└── README.md                    # Main portfolio documentation
```

---

## 👨‍💻 Author

**Ahmad Alimin** — Data Engineer & Analytics Builder  
📧 Email: [ahmadalimin700@gmail.com](mailto:ahmadalimin700@gmail.com) • 🐙 GitHub: [@al-DataEngineer](https://github.com/al-DataEngineer)

<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0284c7,50:1e3a8a,100:0f172a&height=110&section=footer" width="100%" alt="Footer Wave"/>
</div>
