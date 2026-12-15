"""Orchestrates Extract -> Transform -> Load for each source, with incremental loading + audit logging.

Usage:
    python -m src.pipeline                    # incremental (first run loads everything)
    python -m src.pipeline --full-refresh     # ignore watermark, reload everything
    python -m src.pipeline --source csv       # only one source (csv | api | all)
"""
import argparse
from datetime import datetime, timedelta

import pandas as pd

from . import config
from .db import etl_run_log, get_engine, get_watermark, init_db, set_watermark
from .extract import extract_api, extract_csv
from .load import upsert_sales
from .logger import get_logger
from .transform import clean

log = get_logger()


def run_source(engine, source: str, full_refresh: bool) -> dict:
    started = datetime.now()
    watermark = None if full_refresh else get_watermark(engine, source)
    # Re-read a few days before the watermark so late-arriving rows are not missed.
    # The upsert makes re-reading harmless (no duplicates).
    since = (watermark - timedelta(days=config.LOOKBACK_DAYS)) if watermark else None
    log.info("[%s] start | watermark=%s | reading since=%s", source, watermark, since)

    status, message, stats = "SUCCESS", None, {"rows_extracted": 0, "rows_loaded": 0, "rows_rejected": 0, "duplicates_removed": 0}
    try:
        # ---- EXTRACT
        if source == "csv":
            raw = extract_csv(config.RAW_DIR)
        else:
            raw = extract_api(config.API_BASE_URL, since.isoformat() if since else None, config.API_PAGE_SIZE)
        stats["rows_extracted"] = len(raw)

        if not raw.empty:
            # ---- TRANSFORM
            good, rejects, t = clean(raw, source)
            if since is not None:  # incremental filter (CSV can't filter at the source)
                good = good[good["order_date"] >= pd.Timestamp(since)]
            stats["rows_rejected"] = t["rows_rejected"]
            stats["duplicates_removed"] = t["duplicates_removed"]

            if len(rejects):
                config.REPORTS_DIR.mkdir(exist_ok=True)
                path = config.REPORTS_DIR / f"rejects_{source}.csv"
                rejects.to_csv(path, index=False)
                log.warning("[%s] %d rows rejected -> %s (%s)", source, len(rejects), path.name,
                            rejects["reject_reason"].value_counts().to_dict())

            # ---- LOAD (one transaction: data + watermark commit together or not at all)
            with engine.begin() as conn:
                stats["rows_loaded"] = upsert_sales(conn, good)
                if len(good):
                    set_watermark(conn, source, good["order_date"].max().date())
    except Exception as exc:  # noqa: BLE001
        status, message = "FAILED", str(exc)[:500]
        log.exception("[%s] pipeline failed", source)
    finally:
        with engine.begin() as conn:
            conn.execute(etl_run_log.insert().values(
                source=source, started_at=started, finished_at=datetime.now(),
                status=status, message=message, **stats))
    log.info("[%s] %s | %s", source, status, stats)
    return {"source": source, "status": status, **stats}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sales ETL pipeline")
    ap.add_argument("--source", choices=["csv", "api", "all"], default="all")
    ap.add_argument("--full-refresh", action="store_true", help="ignore watermarks and reload everything")
    args = ap.parse_args(argv)

    engine = get_engine()
    init_db(engine)
    sources = ["csv", "api"] if args.source == "all" else [args.source]
    results = [run_source(engine, s, args.full_refresh) for s in sources]
    return 0 if all(r["status"] == "SUCCESS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
