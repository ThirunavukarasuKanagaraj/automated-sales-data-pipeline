import pandas as pd
import pytest

from src.transform import clean
from src.validate import SchemaError


def _raw(**overrides):
    base = {"order_id": "ORD-1", "order_date": "2025-01-05", "customer_id": "C1", "product": "Desk Lamp",
            "category": "Home", "region": "north", "quantity": "2", "unit_price": "100", "discount": "0.1"}
    base.update(overrides)
    return base


def test_clean_standardises_and_computes_revenue():
    good, rejects, _ = clean(pd.DataFrame([_raw(region="  north ")]), "csv")
    assert rejects.empty
    assert good.loc[0, "region"] == "North"
    assert good.loc[0, "revenue"] == pytest.approx(180.0)  # 2 * 100 * (1 - 0.1)
    assert good.loc[0, "order_month"] == "2025-01"


def test_alternate_date_format_is_parsed():
    good, _, _ = clean(pd.DataFrame([_raw(order_date="2025/03/09")]), "csv")
    assert str(good.loc[0, "order_date"].date()) == "2025-03-09"


@pytest.mark.parametrize("override,reason", [
    ({"order_id": None}, "missing_order_id"),
    ({"order_date": "not_a_date"}, "invalid_date"),
    ({"quantity": "-1"}, "invalid_quantity"),
    ({"unit_price": None}, "invalid_price"),
    ({"discount": "1.5"}, "invalid_discount"),
    ({"region": "Mars"}, "unknown_region"),
])
def test_bad_rows_are_rejected_with_reason(override, reason):
    good, rejects, _ = clean(pd.DataFrame([_raw(**override)]), "csv")
    assert good.empty
    assert rejects.iloc[0]["reject_reason"] == reason


def test_duplicates_are_removed():
    df = pd.DataFrame([_raw(), _raw()])
    good, _, stats = clean(df, "csv")
    assert len(good) == 1 and stats["duplicates_removed"] == 1


def test_missing_column_fails_fast():
    with pytest.raises(SchemaError):
        clean(pd.DataFrame([{"order_id": "1"}]), "csv")
