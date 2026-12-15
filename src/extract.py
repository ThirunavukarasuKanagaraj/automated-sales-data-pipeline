"""EXTRACT: read raw data from CSV files and from a paginated REST API.

Everything is read as strings (dtype=str) on purpose: we never trust types from the source.
Type conversion and validation happen in transform.py.
"""
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .logger import get_logger

log = get_logger()


def extract_csv(raw_dir: Path, pattern: str = "sales_*.csv") -> pd.DataFrame:
    files = sorted(raw_dir.glob(pattern))
    if not files:
        log.warning("No CSV files matching %s in %s", pattern, raw_dir)
        return pd.DataFrame()
    frames = []
    for f in files:
        # chunked read keeps memory flat even for very large files
        parts = pd.read_csv(f, dtype=str, chunksize=50_000, keep_default_na=True)
        df = pd.concat(parts, ignore_index=True)
        log.info("CSV  %-22s %8d rows", f.name, len(df))
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def _session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("http://", HTTPAdapter(max_retries=retry))
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


def extract_api(base_url: str, since: str | None = None, page_size: int = 1000, timeout: int = 15) -> pd.DataFrame:
    """Walk through every page of /sales. `since` (YYYY-MM-DD) lets the API filter server-side."""
    session = _session()
    rows, page, total_pages = [], 1, 1
    while page <= total_pages:
        params = {"page": page, "page_size": page_size}
        if since:
            params["updated_since"] = since
        resp = session.get(f"{base_url}/sales", params=params, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        total_pages = payload["total_pages"]
        rows.extend(payload["data"])
        page += 1
    log.info("API  %-22s %8d rows (%d pages)", "/sales", len(rows), total_pages)
    return pd.DataFrame(rows).astype("object") if rows else pd.DataFrame()
