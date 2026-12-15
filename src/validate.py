"""Schema validation: fail FAST (raise) if the data's shape is wrong, before touching the database."""
import pandas as pd

REQUIRED_RAW_COLUMNS = [
    "order_id", "order_date", "customer_id", "product", "category",
    "region", "quantity", "unit_price", "discount",
]

CLEAN_SCHEMA = {  # column -> pandas dtype kind ("i"=int, "f"=float, "M"=datetime, "O"=object/str)
    "order_id": "O", "order_date": "M", "customer_id": "O", "product": "O", "category": "O",
    "region": "O", "quantity": "i", "unit_price": "f", "discount": "f", "revenue": "f",
}


class SchemaError(ValueError):
    pass


def validate_raw_schema(df: pd.DataFrame, source: str) -> None:
    """Raw data must contain every expected column (extra columns are ignored)."""
    missing = [c for c in REQUIRED_RAW_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(f"[{source}] missing required columns: {missing}")


def validate_clean_schema(df: pd.DataFrame) -> None:
    """After cleaning, enforce types, non-nulls and key uniqueness."""
    for col, kind in CLEAN_SCHEMA.items():
        if col not in df.columns:
            raise SchemaError(f"clean data missing column '{col}'")
        if df[col].isna().any():
            raise SchemaError(f"clean data has NULLs in '{col}'")
        actual = df[col].dtype.kind
        if kind == "O":
            ok = actual in ("O", "U", "S") or str(df[col].dtype) in ("str", "string")
        else:
            ok = actual == kind
        if not ok:
            raise SchemaError(f"column '{col}' has dtype {df[col].dtype}, expected kind '{kind}'")
    if df["order_id"].duplicated().any():
        raise SchemaError("clean data has duplicate order_id values")
    if (df["quantity"] <= 0).any() or (df["unit_price"] <= 0).any():
        raise SchemaError("clean data has non-positive quantity/price")
