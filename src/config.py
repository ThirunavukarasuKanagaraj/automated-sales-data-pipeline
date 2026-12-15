"""Central configuration. All secrets/settings come from environment variables (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORTS_DIR = BASE_DIR / "reports"
SQL_DIR = BASE_DIR / "sql"
LOGS_DIR = BASE_DIR / "logs"

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
API_PAGE_SIZE = int(os.getenv("API_PAGE_SIZE", "1000"))
LOOKBACK_DAYS = int(os.getenv("LOOKBACK_DAYS", "3"))
LOAD_CHUNK_SIZE = 5000

VALID_REGIONS = {"North", "South", "East", "West", "Central"}


def get_database_url() -> str:
    """DATABASE_URL wins (used by tests); otherwise build a MySQL URL from DB_* vars."""
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    user = os.getenv("DB_USER", "etl_user")
    password = os.getenv("DB_PASSWORD", "change_me")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "sales_dw")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"
