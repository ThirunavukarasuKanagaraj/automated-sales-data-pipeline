<<<<<<< HEAD
# Automated Sales Data Pipeline

An end-to-end **ETL pipeline** that extracts sales records from **CSV files and a paginated REST API**, cleans and validates them with **Python + Pandas**, and **incrementally loads** them into **MySQL**. Analytical **SQL (CTEs + window functions)** then produces daily revenue and regional sales reports.

> The repo includes a data generator, so you can run the whole project on ~120K random (and deliberately messy) sales records with no external data.

## Architecture

```mermaid
flowchart LR
    A[CSV exports<br/>data/raw/*.csv] --> E[Extract<br/>extract.py]
    B[REST API<br/>paginated + retries] --> E
    E --> T[Transform and Validate<br/>transform.py / validate.py]
    T -->|clean rows| L[Load: idempotent upsert<br/>load.py]
    T -->|bad rows + reason| R[reports/rejects_*.csv]
    L --> M[(MySQL<br/>sales, etl_watermark, etl_run_log)]
    M --> S[Analytical SQL<br/>sql/analytics/*.sql]
    S --> O[reports/*.csv]
```

## Features

| Feature | How it is done |
|---|---|
| Multiple sources | CSV (chunked read) and REST API (pagination, timeouts, automatic retries with backoff) |
| Data cleaning | Whitespace/casing fixes, mixed date formats, type coercion, derived `revenue` and `order_month` |
| Schema validation | Fail-fast checks on required columns (raw) and on dtypes / NULLs / key uniqueness (clean) |
| Data-quality audit trail | Bad rows are never silently dropped: they are written to `reports/rejects_<source>.csv` with a `reject_reason` |
| Deduplication | `drop_duplicates` on `order_id`, plus primary-key upserts in MySQL |
| Incremental loading | Per-source **watermark** table + a configurable **lookback window** for late-arriving rows |
| Idempotent loads | `INSERT ... ON DUPLICATE KEY UPDATE`; re-running the pipeline never creates duplicates |
| Atomicity | Data and watermark are committed in **one transaction** |
| Observability | `etl_run_log` table (rows extracted / loaded / rejected, status, errors) + log file |
| Reporting | 3 analytical queries using CTEs, `LAG`, `RANK`, `ROW_NUMBER`, running and moving averages |
| Tests | `pytest` unit tests for transform rules and upsert idempotency; GitHub Actions CI |

## Tech stack
Python 3.12 · Pandas · NumPy · SQLAlchemy (Core) · PyMySQL · Requests · MySQL 8 · SQL · pytest · Docker Compose

## Quick start

```bash
git clone https://github.com/<your-username>/automated-sales-data-pipeline.git
cd automated-sales-data-pipeline

python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                                   # edit if you use different DB credentials
docker compose up -d                                   # starts MySQL 8 (wait ~20s for first start)

python -m src.generate_data --rows 120000              # 1. create random raw data
python -m src.mock_api &                               # 2. start the mock REST API (port 8000)
python -m src.pipeline                                 # 3. run the ETL (full load on first run)
python -m src.reports                                  # 4. run analytical SQL -> reports/*.csv
```

Demo the **incremental load**:

```bash
python -m src.generate_data --new-batch 500            # 500 new orders for the following week
python -m src.pipeline --source csv                    # only new/late rows are processed
```

Other useful commands: `python -m src.pipeline --full-refresh` · `pytest -q` · shortcuts are in the `Makefile`.

## Sample run (120K-row dataset)

| | CSV source | API source |
|---|---:|---:|
| Raw rows extracted | 85,260 | 36,540 |
| Rejected (bad date / price / quantity / missing id) | 590 | 257 |
| Duplicates removed | 880 | 156 |
| Rows loaded | 83,790 | 36,127 |

* Final table: **119,163 unique orders** (extra duplicates that spanned both sources are collapsed by the primary-key upsert).
* **Second run** immediately afterwards re-read only the 3-day lookback window and inserted **0 duplicates**.
* **Incremental batch** of 500 new orders → table grew from 119,163 to 119,663 rows.

Example report output (`sql/analytics/02_regional_sales.sql`):

```
order_month  region   orders   revenue     rank_in_month  pct_of_month  mom_growth_pct
2024-01      South    1380     8144272.82  1              28.34         NaN
2024-01      West     1210     6976090.11  2              24.27         NaN
2024-01      North    1164     6359691.47  3              22.13         NaN
```

## Project structure

```
automated-sales-data-pipeline/
├── src/
│   ├── config.py          # env-based settings
│   ├── generate_data.py   # random, deliberately dirty dataset
│   ├── mock_api.py        # paginated REST API for local demos
│   ├── extract.py         # CSV + API extraction
│   ├── transform.py       # cleaning, business rules, rejects, dedup
│   ├── validate.py        # schema validation
│   ├── db.py              # engine, tables, watermark helpers
│   ├── load.py            # idempotent bulk upsert
│   ├── pipeline.py        # orchestration (CLI)
│   └── reports.py         # runs sql/analytics/*.sql
├── sql/
│   ├── schema.sql         # MySQL DDL (reference)
│   └── analytics/         # daily revenue, regional sales, top products
├── tests/                 # pytest suite
├── docs/HOW_IT_WORKS.md   # concepts + how to rebuild this yourself
├── docker-compose.yml
└── Makefile
```

## SQL highlights

* `01_daily_revenue.sql`: daily orders and revenue, **7-day moving average** (`AVG() OVER (ROWS BETWEEN 6 PRECEDING ...)`), **day-over-day change** (`LAG`), **month-to-date total** (`SUM() OVER (PARTITION BY month)`).
* `02_regional_sales.sql`: monthly revenue per region, **rank** within month (`RANK`), **share of month**, **month-over-month growth** (`LAG ... PARTITION BY region`).
* `03_top_products_per_category.sql`: top 3 products per category (`ROW_NUMBER`).

## Design decisions

* **Read everything as strings, convert later**: never trust source types; bad values become NaN and are rejected with a reason instead of crashing the run.
* **Watermark + lookback**: the watermark makes runs fast; the lookback window plus upserts makes them safe against late-arriving data.
* **Upsert instead of truncate-and-reload**: preserves history and makes reruns safe.
* **Watermark updated in the same transaction as the data**: a failed run can never advance the watermark past data that was not loaded.

## Possible next steps
Schedule with cron/Airflow (`0 2 * * * python -m src.pipeline`), containerise the pipeline itself, add Great Expectations-style data-quality checks, and add a BI dashboard on top of the reports.

## License
MIT
=======

>>>>>>> 6572859f371af84ee0efa2053f514a2da4072021
