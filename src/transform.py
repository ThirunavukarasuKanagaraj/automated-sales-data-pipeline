"""TRANSFORM: clean, standardise, validate rows and deduplicate.

Rows that break a business rule are NOT silently dropped: they go to a `rejects` DataFrame with a
reason, which the pipeline writes to a CSV for later review (a data-quality audit trail).
"""
import pandas as pd

from .config import VALID_REGIONS
from .validate import REQUIRED_RAW_COLUMNS, validate_clean_schema, validate_raw_schema


def clean(raw: pd.DataFrame, source: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return (clean_df, rejects_df, stats)."""
    validate_raw_schema(raw, source)
    df = raw[REQUIRED_RAW_COLUMNS].copy()
    stats = {"rows_in": len(df)}

    # 1. standardise text: trim whitespace, consistent casing
    for col in ["order_id", "customer_id", "product", "category", "region"]:
        df[col] = df[col].astype("object").where(df[col].notna(), None)
        df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
    df["region"] = df["region"].map(lambda v: v.title() if isinstance(v, str) else v)
    df["order_id"] = df["order_id"].replace("", None)

    # 2. convert types; bad values become NaN/NaT instead of crashing
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", format="mixed")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    for col in ["unit_price", "discount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")  # force float even if all whole numbers

    # 3. business rules -> first failing rule becomes the reject reason
    rules = [
        ("missing_order_id", df["order_id"].isna()),
        ("invalid_date", df["order_date"].isna()),
        ("invalid_quantity", df["quantity"].isna() | (df["quantity"] <= 0)),
        ("invalid_price", df["unit_price"].isna() | (df["unit_price"] <= 0)),
        ("invalid_discount", df["discount"].isna() | ~df["discount"].between(0, 1)),
        ("unknown_region", ~df["region"].isin(VALID_REGIONS)),
    ]
    reason = pd.Series(pd.NA, index=df.index, dtype="object")
    for name, mask in rules:
        reason = reason.where(reason.notna() | ~mask, name)

    rejects = raw.loc[reason.notna()].copy()
    rejects["reject_reason"] = reason[reason.notna()]
    rejects["source"] = source
    good = df.loc[reason.isna()].copy()

    # 4. deduplicate on the business key; keep the last occurrence
    before = len(good)
    good = good.drop_duplicates(subset="order_id", keep="last")
    stats["duplicates_removed"] = before - len(good)

    # 5. derived columns
    good["quantity"] = good["quantity"].astype("int64")
    good["revenue"] = (good["quantity"] * good["unit_price"] * (1 - good["discount"])).round(2)
    good["order_month"] = good["order_date"].dt.strftime("%Y-%m")
    good["source"] = source
    good = good.reset_index(drop=True)

    validate_clean_schema(good)  # fail fast if anything slipped through
    stats.update(rows_clean=len(good), rows_rejected=len(rejects))
    return good, rejects, stats
