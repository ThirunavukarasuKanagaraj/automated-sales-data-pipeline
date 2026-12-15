"""LOAD: idempotent bulk upsert into the `sales` table.

Upsert = "insert new rows, update rows whose order_id already exists". Because of that, the
pipeline can be re-run (or a late-arriving row re-read) without creating duplicates.
"""
import pandas as pd
from sqlalchemy.engine import Connection

from .config import LOAD_CHUNK_SIZE
from .db import sales

LOAD_COLUMNS = [c.name for c in sales.columns if c.name != "loaded_at"]


def _insert_for(dialect: str):
    if dialect == "mysql" or dialect == "mariadb":
        from sqlalchemy.dialects.mysql import insert
    elif dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:
        raise NotImplementedError(f"upsert not implemented for dialect '{dialect}'")
    return insert


def upsert_sales(conn: Connection, df: pd.DataFrame, chunk_size: int = LOAD_CHUNK_SIZE) -> int:
    """Upsert `df` in chunks inside the caller's transaction. Returns number of rows sent."""
    if df.empty:
        return 0
    insert = _insert_for(conn.dialect.name)
    data = df[LOAD_COLUMNS].copy()
    data["order_date"] = data["order_date"].dt.date
    records = data.to_dict("records")

    update_cols = [c for c in LOAD_COLUMNS if c != "order_id"]
    for start in range(0, len(records), chunk_size):
        stmt = insert(sales).values(records[start:start + chunk_size])
        if conn.dialect.name == "sqlite":
            stmt = stmt.on_conflict_do_update(
                index_elements=["order_id"], set_={c: stmt.excluded[c] for c in update_cols})
        else:
            stmt = stmt.on_duplicate_key_update({c: stmt.inserted[c] for c in update_cols})
        conn.execute(stmt)
    return len(records)
