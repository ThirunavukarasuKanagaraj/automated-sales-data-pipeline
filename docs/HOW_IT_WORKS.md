# How this pipeline works (and how to rebuild it yourself)

## 1. The big idea in one minute

**ETL = Extract -> Transform -> Load.**

1. **Extract**: pull raw data from where it lives (CSV files, a REST API).
2. **Transform**: fix it (trim text, parse dates, remove duplicates, reject impossible rows).
3. **Load**: write the clean data into a database (MySQL) so SQL can analyse it.

The "automated" part: you run one command, and it does all three steps, remembers where it stopped (watermark), logs what happened, and is safe to run again.

## 2. Key concepts (know these cold for interviews)

| Concept | Plain-English meaning | Where in the code |
|---|---|---|
| **Pagination** | An API returns data in pages (page 1, 2, 3...). You loop until the last page. | `extract.py -> extract_api` |
| **Retries with backoff** | If the API fails temporarily, wait and try again instead of crashing. | `extract.py -> _session` |
| **Chunked reading** | Read big files in pieces so memory stays low. | `extract.py -> extract_csv` |
| **Data cleaning** | Make values consistent: `" north "` -> `"North"`. | `transform.py` step 1 |
| **Coercion** | Convert types; bad values become NaN instead of errors (`errors="coerce"`). | `transform.py` step 2 |
| **Business rules / rejects** | Rows that break rules (quantity <= 0) are saved with a reason, not silently dropped. | `transform.py` step 3 |
| **Deduplication** | Same `order_id` twice -> keep one. | `transform.py` step 4 |
| **Schema validation** | Check columns/types/NULLs and fail early if wrong. | `validate.py` |
| **Upsert** | INSERT new rows, UPDATE existing ones (matched by primary key). | `load.py` |
| **Idempotent** | Running twice gives the same result as running once. | `tests/test_load.py` |
| **Incremental load** | Only process data newer than last time, not everything. | `pipeline.py` |
| **Watermark** | A saved "I have loaded up to this date" marker. | `db.py -> etl_watermark` |
| **Lookback window** | Re-read a few days before the watermark to catch late data. | `config.LOOKBACK_DAYS` |
| **Transaction** | Several DB writes succeed together or not at all. | `pipeline.py -> engine.begin()` |
| **CTE** | `WITH name AS (...)`: a named temporary query to make SQL readable. | `sql/analytics/*.sql` |
| **Window function** | Calculate across related rows without collapsing them (`LAG`, `RANK`, running totals). | `sql/analytics/*.sql` |

## 3. Walk through one run

`python -m src.pipeline`

1. `main()` connects to MySQL and creates tables if they do not exist (`init_db`).
2. For each source (`csv`, `api`) `run_source()`:
   1. Reads the **watermark** (e.g. 2025-12-31). First run: none, so load everything.
   2. `since = watermark - 3 days` (lookback).
   3. **Extract** raw rows (as text).
   4. **Transform**: `clean()` returns `(good_rows, rejects, stats)`.
   5. Keep only rows with `order_date >= since`.
   6. Write rejects to `reports/rejects_<source>.csv`.
   7. **Load** in a transaction: upsert good rows and advance the watermark.
   8. Always write a row to `etl_run_log` (SUCCESS or FAILED).

## 4. Rebuild it yourself: suggested order

Build in small steps and run after each one. This is how to really learn it.

1. **Generate data** (`generate_data.py`): start with 1,000 rows and 3 dirty-data problems.
2. **Read the CSV into Pandas** and print `df.info()`. Notice every type problem.
3. **Write `clean()`** (`transform.py`): handle one problem at a time and test each with a tiny DataFrame (see `tests/test_transform.py`).
4. **Create the MySQL table** and load with `df.to_sql(...)` first. It works but creates duplicates when rerun.
5. **Replace it with an upsert** (`load.py`) and prove with a test that running twice gives the same row count.
6. **Add the watermark table** and the incremental filter.
7. **Add the API source**: write `mock_api.py` first (so you understand pagination from the server side), then `extract_api`.
8. **Write the SQL reports** directly in a SQL client first, then move them into `sql/analytics/`.
9. **Add logging + `etl_run_log`**, then the README.

## 5. Practice exercises

* Add a new reject rule: `unit_price` above 100,000 is invalid. Add a test.
* Add a `customers` dimension table and join it in a new report (top 10 customers by revenue).
* Add a CLI flag `--since 2025-06-01` to reprocess from a chosen date.
* Add a report: revenue by `category` and `region` with `ROLLUP` (hint: `GROUP BY ... WITH ROLLUP` in MySQL).
* Schedule it with cron and check `etl_run_log` the next morning.

## 6. Interview questions you should be able to answer

1. **Why upsert instead of truncate and reload?** Keeps history, faster for large tables, safe to re-run.
2. **What happens if the pipeline crashes halfway?** Data and watermark are in one transaction, so the watermark never moves past unloaded data; the next run retries.
3. **How do you handle late-arriving data?** Lookback window plus idempotent upsert.
4. **Why read everything as strings?** To control type conversion ourselves and reject bad rows with a reason.
5. **`RANK` vs `ROW_NUMBER` vs `DENSE_RANK`?** `RANK` leaves gaps after ties, `DENSE_RANK` does not, `ROW_NUMBER` never ties.
6. **How would you scale this to 100M rows?** Larger chunks or batch inserts, partition the table by month, move transformation into SQL or Spark, orchestrate with Airflow.
7. **How did you measure the time saved?** Be ready with a real before/after: how long the manual process took vs. the automated run (see the `etl_run_log` timestamps).
