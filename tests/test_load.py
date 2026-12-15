import pandas as pd
from sqlalchemy import text

from src.db import get_engine, init_db
from src.load import upsert_sales
from src.transform import clean


def _df(rows):
    good, _, _ = clean(pd.DataFrame(rows), "csv")
    return good


def _row(oid, qty="1"):
    return {"order_id": oid, "order_date": "2025-02-01", "customer_id": "C1", "product": "P", "category": "Home",
            "region": "East", "quantity": qty, "unit_price": "50", "discount": "0"}


def test_upsert_is_idempotent_and_updates(tmp_path):
    engine = get_engine(f"sqlite:///{tmp_path/'t.db'}")
    init_db(engine)
    with engine.begin() as c:
        upsert_sales(c, _df([_row("A"), _row("B")]))
    with engine.begin() as c:  # re-run same data + change one row
        upsert_sales(c, _df([_row("A"), _row("B", qty="3")]))
    with engine.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM sales")).scalar() == 2   # no duplicates
        assert float(c.execute(text("SELECT revenue FROM sales WHERE order_id='B'")).scalar()) == 150.0
