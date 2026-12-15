"""Generate a random (but realistic) sales dataset with deliberate data-quality problems.

Writes:
  data/raw/sales_part_*.csv   -> ~70% of rows  (the "CSV source")
  data/raw/api_sales.json     -> ~30% of rows  (served by src/mock_api.py, the "REST API source")

The data is intentionally dirty (duplicates, bad dates, negative quantities, messy region
names, missing IDs) so the pipeline's cleaning + validation steps have real work to do.
"""
import argparse
import json

import numpy as np
import pandas as pd

from .config import RAW_DIR

SEED = 42
PRODUCTS = {
    "Electronics": [("Wireless Mouse", 799), ("Bluetooth Speaker", 2499), ("USB-C Hub", 1799),
                    ("Smart Watch", 5999), ("Power Bank", 1499)],
    "Home": [("Air Fryer", 4499), ("Desk Lamp", 899), ("Water Bottle", 399), ("Mixer Grinder", 3299)],
    "Fashion": [("Running Shoes", 2999), ("Backpack", 1599), ("Sunglasses", 1199), ("Jacket", 3499)],
    "Grocery": [("Olive Oil 1L", 649), ("Almonds 500g", 549), ("Green Tea Box", 299)],
    "Sports": [("Yoga Mat", 899), ("Dumbbell Set", 2999), ("Cricket Bat", 2199)],
}
REGIONS = ["North", "South", "East", "West", "Central"]
REGION_WEIGHTS = [0.22, 0.28, 0.18, 0.24, 0.08]


def _build_orders(n, start, end, id_start, rng):
    flat = [(cat, p, price) for cat, items in PRODUCTS.items() for p, price in items]
    idx = rng.integers(0, len(flat), n)
    days = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1
    dates = pd.Timestamp(start) + pd.to_timedelta(rng.integers(0, days, n), unit="D")
    df = pd.DataFrame({
        "order_id": [f"ORD-{i:07d}" for i in range(id_start, id_start + n)],
        "order_date": dates.strftime("%Y-%m-%d"),
        "customer_id": [f"CUST-{c:05d}" for c in rng.integers(1, 15000, n)],
        "product": [flat[i][1] for i in idx],
        "category": [flat[i][0] for i in idx],
        "region": rng.choice(REGIONS, n, p=REGION_WEIGHTS),
        "quantity": rng.integers(1, 6, n),
        "unit_price": [round(flat[i][2] * rng.uniform(0.95, 1.05), 2) for i in idx],
        "discount": rng.choice([0, 0, 0, 0.05, 0.10, 0.15, 0.20], n),
    })
    return df


def _make_dirty(df, rng):
    """Inject realistic data-quality problems into ~5% of rows."""
    df = df.copy()
    n = len(df)
    pick = lambda frac: rng.choice(n, int(n * frac), replace=False)  # noqa: E731

    # messy region spelling / whitespace
    for i in pick(0.03):
        df.iat[i, df.columns.get_loc("region")] = rng.choice(["  north ", "SOUTH", "east", "West "])
    # alternative date format
    for i in pick(0.02):
        df.iat[i, df.columns.get_loc("order_date")] = df.iat[i, 1].replace("-", "/")
    # unparseable dates
    for i in pick(0.002):
        df.iat[i, df.columns.get_loc("order_date")] = "not_a_date"
    # negative / zero quantity
    for i in pick(0.002):
        df.iat[i, df.columns.get_loc("quantity")] = rng.choice([-1, 0])
    # missing order id
    for i in pick(0.001):
        df.iat[i, df.columns.get_loc("order_id")] = None
    # missing price
    for i in pick(0.002):
        df.iat[i, df.columns.get_loc("unit_price")] = None
    # exact duplicate rows (~1.5%)
    dups = df.iloc[pick(0.015)]
    return pd.concat([df, dups], ignore_index=True).sample(frac=1, random_state=SEED)


def generate_full(rows):
    rng = np.random.default_rng(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for old in RAW_DIR.glob("sales_*.csv"):
        old.unlink()

    df = _make_dirty(_build_orders(rows, "2024-01-01", "2025-12-31", 1, rng), rng)
    split = int(len(df) * 0.70)
    csv_part, api_part = df.iloc[:split], df.iloc[split:]

    # CSV source: split into 3 files, like exports from different systems
    bounds = np.linspace(0, len(csv_part), 4, dtype=int)
    for n in range(3):
        csv_part.iloc[bounds[n]:bounds[n + 1]].to_csv(RAW_DIR / f"sales_part_{n + 1}.csv", index=False)

    # API source: JSON that src/mock_api.py will serve
    api_part = api_part.astype(object).where(api_part.notna(), None)
    (RAW_DIR / "api_sales.json").write_text(json.dumps(api_part.to_dict("records")))
    print(f"Generated {len(df):,} raw rows -> {len(csv_part):,} in CSV, {len(api_part):,} in API json")


def generate_new_batch(rows):
    """Simulate new orders arriving later, to demo incremental loading."""
    rng = np.random.default_rng(SEED + 1)
    existing = pd.concat([pd.read_csv(p, usecols=["order_date"]) for p in RAW_DIR.glob("sales_part_*.csv")])
    last = pd.to_datetime(existing["order_date"], errors="coerce", format="mixed").max()
    start = last + pd.Timedelta(days=1)
    df = _build_orders(rows, start, start + pd.Timedelta(days=6), 9_000_001, rng)
    path = RAW_DIR / "sales_new_batch.csv"
    df.to_csv(path, index=False)
    print(f"Wrote {rows} new orders ({start.date()} .. {(start + pd.Timedelta(days=6)).date()}) -> {path.name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=120_000, help="unique orders to generate")
    ap.add_argument("--new-batch", type=int, default=0, help="only write N new orders (incremental demo)")
    args = ap.parse_args()
    generate_new_batch(args.new_batch) if args.new_batch else generate_full(args.rows)
