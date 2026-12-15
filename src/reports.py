"""Run every SQL file in sql/analytics/ and save each result to reports/<name>.csv."""
import pandas as pd
from sqlalchemy import text

from .config import REPORTS_DIR, SQL_DIR
from .db import get_engine
from .logger import get_logger

log = get_logger()


def main() -> None:
    engine = get_engine()
    REPORTS_DIR.mkdir(exist_ok=True)
    for sql_file in sorted((SQL_DIR / "analytics").glob("*.sql")):
        with engine.connect() as conn:
            df = pd.read_sql(text(sql_file.read_text()), conn)
        out = REPORTS_DIR / f"{sql_file.stem}.csv"
        df.to_csv(out, index=False)
        log.info("%-36s -> %-36s (%d rows)", sql_file.name, out.name, len(df))
        print(df.head(5).to_string(index=False), "\n")


if __name__ == "__main__":
    main()
