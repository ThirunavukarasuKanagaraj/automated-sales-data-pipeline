"""Database layer: engine + table definitions (SQLAlchemy Core). Works with MySQL (prod) and SQLite (tests)."""
from datetime import date, datetime

from sqlalchemy import (Column, Date, DateTime, Index, Integer, MetaData, Numeric, String, Table,
                        create_engine, func, select)
from sqlalchemy.engine import Engine

from .config import get_database_url

metadata = MetaData()

sales = Table(
    "sales", metadata,
    Column("order_id", String(20), primary_key=True),
    Column("order_date", Date, nullable=False),
    Column("order_month", String(7), nullable=False),
    Column("customer_id", String(20), nullable=False),
    Column("product", String(100), nullable=False),
    Column("category", String(50), nullable=False),
    Column("region", String(20), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("unit_price", Numeric(12, 2), nullable=False),
    Column("discount", Numeric(4, 2), nullable=False),
    Column("revenue", Numeric(14, 2), nullable=False),
    Column("source", String(10), nullable=False),
    Column("loaded_at", DateTime, nullable=False, server_default=func.now()),
    Index("ix_sales_order_date", "order_date"),
    Index("ix_sales_region_date", "region", "order_date"),
    Index("ix_sales_month_region", "order_month", "region"),
)

# One row per source: "I have loaded everything up to this date"
etl_watermark = Table(
    "etl_watermark", metadata,
    Column("source", String(10), primary_key=True),
    Column("last_order_date", Date, nullable=False),
    Column("updated_at", DateTime, nullable=False),
)

# Audit log: one row per source per pipeline run
etl_run_log = Table(
    "etl_run_log", metadata,
    Column("run_id", Integer, primary_key=True, autoincrement=True),
    Column("source", String(10), nullable=False),
    Column("started_at", DateTime, nullable=False),
    Column("finished_at", DateTime),
    Column("rows_extracted", Integer),
    Column("rows_loaded", Integer),
    Column("rows_rejected", Integer),
    Column("duplicates_removed", Integer),
    Column("status", String(10), nullable=False),
    Column("message", String(500)),
)


def get_engine(url: str | None = None) -> Engine:
    return create_engine(url or get_database_url(), pool_pre_ping=True, future=True)


def init_db(engine: Engine) -> None:
    """Idempotent: creates tables only if they do not exist."""
    metadata.create_all(engine)


def get_watermark(engine: Engine, source: str) -> date | None:
    with engine.connect() as conn:
        return conn.execute(
            select(etl_watermark.c.last_order_date).where(etl_watermark.c.source == source)
        ).scalar()


def set_watermark(conn, source: str, last_date: date) -> None:
    conn.execute(etl_watermark.delete().where(etl_watermark.c.source == source))
    conn.execute(etl_watermark.insert().values(
        source=source, last_order_date=last_date, updated_at=datetime.now()))
