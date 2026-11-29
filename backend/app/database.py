"""DuckDB persistence and CSV export helpers for the Revenue Leakage Analyzer."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import duckdb
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BACKEND_DIR / "data" / "raw"
PROCESSED_DATA_DIR = BACKEND_DIR / "data" / "processed"
DB_PATH = PROCESSED_DATA_DIR / "analytics.duckdb"


def ensure_processed_dir() -> Path:
    """Create backend/data/processed/ if it does not exist."""
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return PROCESSED_DATA_DIR


@contextmanager
def get_connection(read_only: bool = False, db_path: Path | None = None) -> Iterator[duckdb.DuckDBPyConnection]:
    """Yield a managed DuckDB connection to analytics.duckdb."""
    target = db_path or DB_PATH
    if not read_only:
        target.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(target), read_only=read_only)
    try:
        yield conn
    finally:
        conn.close()


def db_is_initialized(db_path: Path | None = None) -> bool:
    """Return True if analytics.duckdb exists and contains all core tables."""
    target = db_path or DB_PATH
    if not target.exists():
        return False
    try:
        with get_connection(read_only=True, db_path=target) as conn:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
            }
        required = {"reconciled_items", "reconciled_orders", "exception_report", "kpi_summary"}
        return required.issubset(tables)
    except duckdb.Error:
        return False


def persist_pipeline_tables(
    reconciled_items: pd.DataFrame,
    reconciled_orders: pd.DataFrame,
    exception_report: pd.DataFrame,
    kpi_summary: pd.DataFrame,
    db_path: Path | None = None,
) -> None:
    """Atomically replace the 4 core analytical tables in DuckDB and export processed CSVs."""
    ensure_processed_dir()
    with get_connection(read_only=False, db_path=db_path) as conn:
        conn.register("_tmp_items", reconciled_items)
        conn.register("_tmp_orders", reconciled_orders)
        conn.register("_tmp_exceptions", exception_report)
        conn.register("_tmp_kpis", kpi_summary)

        conn.execute("CREATE OR REPLACE TABLE reconciled_items AS SELECT * FROM _tmp_items")
        conn.execute("CREATE OR REPLACE TABLE reconciled_orders AS SELECT * FROM _tmp_orders")
        conn.execute("CREATE OR REPLACE TABLE exception_report AS SELECT * FROM _tmp_exceptions")
        conn.execute("CREATE OR REPLACE TABLE kpi_summary AS SELECT * FROM _tmp_kpis")

    export_processed_csvs(
        reconciled_orders=reconciled_orders,
        exception_report=exception_report,
        reconciled_items=reconciled_items,
    )


def export_processed_csvs(
    reconciled_orders: pd.DataFrame,
    exception_report: pd.DataFrame,
    reconciled_items: pd.DataFrame | None = None,
    output_dir: Path | None = None,
) -> dict[str, Path]:
    """Write reconciled_orders.csv, exception_report.csv, and reconciled_items.csv to processed/."""
    target_dir = output_dir or ensure_processed_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    orders_csv = target_dir / "reconciled_orders.csv"
    exceptions_csv = target_dir / "exception_report.csv"
    reconciled_orders.to_csv(orders_csv, index=False)
    exception_report.to_csv(exceptions_csv, index=False)

    outputs: dict[str, Path] = {
        "reconciled_orders": orders_csv,
        "exceptions": exceptions_csv,
    }
    if reconciled_items is not None:
        items_csv = target_dir / "reconciled_items.csv"
        reconciled_items.to_csv(items_csv, index=False)
        outputs["reconciled_items"] = items_csv

    return outputs
