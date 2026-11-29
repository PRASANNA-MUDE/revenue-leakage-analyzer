"""Deterministic ETL, validation, and financial reconciliation engine.

Implements all data-quality validation rules (PLAN.md Section 3) and
line-item accounting formulas (PLAN.md Section 4), persisting outputs to DuckDB.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pandera.pandas as pa
from pandera.errors import SchemaError, SchemaErrors

from app.database import RAW_DATA_DIR, persist_pipeline_tables

REQUIRED_COLUMNS: dict[str, list[str]] = {
    "customer_profiles.csv": ["customer_id", "customer_name", "signup_date", "segment", "region"],
    "product_costs.csv": ["product_id", "product_name", "category", "unit_cogs"],
    "discount_campaigns.csv": [
        "campaign_id",
        "campaign_name",
        "discount_type",
        "discount_value",
        "max_discount_cap",
        "start_date",
        "end_date",
    ],
    "orders.csv": [
        "order_id",
        "customer_id",
        "order_date",
        "campaign_id",
        "order_discount_amount",
        "shipping_charged",
        "order_status",
    ],
    "order_items.csv": [
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_list_price",
        "item_discount_amount",
    ],
    "refunds.csv": [
        "refund_id",
        "order_id",
        "order_item_id",
        "refund_date",
        "refund_amount",
        "refund_type",
        "refund_reason",
    ],
    "delivery_records.csv": [
        "delivery_id",
        "order_id",
        "delivery_status",
        "forward_shipping_cost",
        "reverse_shipping_cost",
        "delivered_date",
    ],
}

VALID_SEGMENTS = ["VIP", "Regular", "New", "At-Risk"]
VALID_CATEGORIES = ["Electronics", "Apparel", "Home & Kitchen", "Beauty", "Accessories"]
VALID_DISCOUNT_TYPES = ["Percentage", "Flat", "BOGO"]
VALID_ORDER_STATUSES = ["Completed", "Cancelled", "Pending", "Returned"]
VALID_REFUND_TYPES = ["Full", "Partial"]
VALID_DELIVERY_STATUSES = ["Delivered", "In Transit", "RTO", "Returned", "Failed"]


@dataclass
class PipelineResult:
    source_dir: str
    orders_ingested: int
    orders_reconciled: int
    items_reconciled: int
    exception_count: int
    exceptions_by_rule: dict[str, int]
    exceptions_by_severity: dict[str, int]
    duration_ms: float


class ExceptionLogger:
    """Collects structured exception rows matching PLAN.md Section 3."""

    def __init__(self) -> None:
        self._rows: list[dict[str, str]] = []
        self._seq = 1

    def log(
        self,
        source_file: str,
        record_id: str,
        rule_code: str,
        severity: str,
        field_name: str,
        original_value: object,
        resolved_value: object,
        description: str,
    ) -> None:
        self._rows.append(
            {
                "exception_id": f"EXC-{self._seq:04d}",
                "source_file": source_file,
                "record_id": str(record_id),
                "rule_code": rule_code,
                "severity": severity,
                "field_name": field_name,
                "original_value": str(original_value),
                "resolved_value": str(resolved_value),
                "description": description,
            }
        )
        self._seq += 1

    def to_dataframe(self) -> pd.DataFrame:
        cols = [
            "exception_id",
            "source_file",
            "record_id",
            "rule_code",
            "severity",
            "field_name",
            "original_value",
            "resolved_value",
            "description",
        ]
        if not self._rows:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame(self._rows, columns=cols)


def _validate_headers(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Load all 7 CSVs and verify required columns exist."""
    frames: dict[str, pd.DataFrame] = {}
    for filename, expected_cols in REQUIRED_COLUMNS.items():
        path = raw_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing required CSV file: {filename}")
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        missing = [c for c in expected_cols if c not in df.columns]
        if missing:
            raise ValueError(f"{filename} is missing required columns: {missing}")
        frames[filename] = df[expected_cols].copy()
    return frames


def _coerce_numeric_columns(frames: dict[str, pd.DataFrame]) -> None:
    """Convert numeric CSV columns cleanly without crashing on malformed text."""
    numeric_specs: dict[str, list[str]] = {
        "product_costs.csv": ["unit_cogs"],
        "discount_campaigns.csv": ["discount_value", "max_discount_cap"],
        "orders.csv": ["order_discount_amount", "shipping_charged"],
        "order_items.csv": ["quantity", "unit_list_price", "item_discount_amount"],
        "refunds.csv": ["refund_amount"],
        "delivery_records.csv": ["forward_shipping_cost", "reverse_shipping_cost"],
    }
    for fname, cols in numeric_specs.items():
        df = frames[fname]
        for col in cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")


def _drop_exact_duplicates(
    df: pd.DataFrame,
    source_file: str,
    pk_col: str,
    logger: ExceptionLogger,
) -> pd.DataFrame:
    dup_mask = df.duplicated(keep="first")
    if dup_mask.any():
        for _, row in df[dup_mask].iterrows():
            logger.log(
                source_file=source_file,
                record_id=row[pk_col],
                rule_code="ERR_DUPLICATE_EXACT",
                severity="REJECTED",
                field_name="*",
                original_value="Exact duplicate row",
                resolved_value="Dropped duplicate (kept first occurrence)",
                description=f"Exact duplicate row detected in {source_file} for {pk_col}={row[pk_col]}.",
            )
    return df[~dup_mask].copy()


def _dedup_primary_keys(
    df: pd.DataFrame,
    source_file: str,
    pk_col: str,
    sort_col: str | None,
    logger: ExceptionLogger,
) -> pd.DataFrame:
    if sort_col and sort_col in df.columns:
        working = df.copy()
        working["_sort_ts"] = pd.to_datetime(working[sort_col], errors="coerce")
        working = working.sort_values(by=["_sort_ts", pk_col], ascending=[True, True], kind="mergesort")
        dup_mask = working.duplicated(subset=[pk_col], keep="last")
        if dup_mask.any():
            kept_lookup = (
                working[~dup_mask].set_index(pk_col).to_dict(orient="index")
            )
            for _, row in working[dup_mask].iterrows():
                pk_val = row[pk_col]
                kept = kept_lookup[pk_val]
                logger.log(
                    source_file=source_file,
                    record_id=pk_val,
                    rule_code="ERR_DUPLICATE_KEY",
                    severity="CORRECTED",
                    field_name=sort_col,
                    original_value=f"{sort_col}={row[sort_col]}",
                    resolved_value=f"{sort_col}={kept[sort_col]}",
                    description=f"Duplicate {pk_col}={pk_val} in {source_file}; superseded older record with latest timestamp.",
                )
        result = working[~dup_mask].drop(columns=["_sort_ts"]).copy()
        return result

    dup_mask = df.duplicated(subset=[pk_col], keep="last")
    if dup_mask.any():
        for _, row in df[dup_mask].iterrows():
            logger.log(
                source_file=source_file,
                record_id=row[pk_col],
                rule_code="ERR_DUPLICATE_KEY",
                severity="CORRECTED",
                field_name=pk_col,
                original_value=f"Duplicate {pk_col}={row[pk_col]}",
                resolved_value="Kept latest occurrence",
                description=f"Duplicate primary key {pk_col}={row[pk_col]} in {source_file}.",
            )
    return df[~dup_mask].copy()


def _quarantine_invalid_values(
    df: pd.DataFrame,
    source_file: str,
    pk_col: str,
    checks: list[tuple[str, str, float]],
    logger: ExceptionLogger,
) -> pd.DataFrame:
    """Apply numeric range checks [(col, op, threshold)] where op is '>' or '>='."""
    bad_mask = pd.Series(False, index=df.index)
    for idx, row in df.iterrows():
        for col, op, threshold in checks:
            val = row[col]
            is_bad = (
                pd.isna(val)
                or (op == ">" and float(val) <= threshold)
                or (op == ">=" and float(val) < threshold)
            )
            if is_bad:
                bad_mask.at[idx] = True
                logger.log(
                    source_file=source_file,
                    record_id=row[pk_col],
                    rule_code="ERR_INVALID_VALUE",
                    severity="REJECTED",
                    field_name=col,
                    original_value=val,
                    resolved_value="Quarantined from financial totals",
                    description=f"Invalid value {col}={val} in {source_file} (expected {op} {threshold}).",
                )
                break
    return df[~bad_mask].copy()


def _validate_clean_schemas(
    customers: pd.DataFrame,
    products: pd.DataFrame,
    campaigns: pd.DataFrame,
    orders: pd.DataFrame,
    items: pd.DataFrame,
    refunds: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> None:
    """Validate cleaned post-quarantine tables using Pandera."""
    schemas = [
        (
            customers,
            pa.DataFrameSchema(
                {
                    "customer_id": pa.Column(str, unique=True, nullable=False),
                    "customer_name": pa.Column(str, nullable=False),
                    "signup_date": pa.Column(str, nullable=False),
                    "segment": pa.Column(str, pa.Check.isin(VALID_SEGMENTS)),
                    "region": pa.Column(str, nullable=False),
                }
            ),
        ),
        (
            products,
            pa.DataFrameSchema(
                {
                    "product_id": pa.Column(str, unique=True, nullable=False),
                    "product_name": pa.Column(str, nullable=False),
                    "category": pa.Column(str, pa.Check.isin(VALID_CATEGORIES)),
                    "unit_cogs": pa.Column(float, pa.Check.gt(0.0), coerce=True),
                }
            ),
        ),
        (
            campaigns,
            pa.DataFrameSchema(
                {
                    "campaign_id": pa.Column(str, unique=True, nullable=False),
                    "discount_type": pa.Column(str, pa.Check.isin(VALID_DISCOUNT_TYPES)),
                    "discount_value": pa.Column(float, pa.Check.gt(0.0), coerce=True),
                    "max_discount_cap": pa.Column(float, pa.Check.ge(0.0), coerce=True),
                }
            ),
        ),
        (
            orders,
            pa.DataFrameSchema(
                {
                    "order_id": pa.Column(str, unique=True, nullable=False),
                    "customer_id": pa.Column(str, nullable=False),
                    "order_discount_amount": pa.Column(float, pa.Check.ge(0.0), coerce=True),
                    "shipping_charged": pa.Column(float, pa.Check.ge(0.0), coerce=True),
                    "order_status": pa.Column(str, pa.Check.isin(VALID_ORDER_STATUSES)),
                }
            ),
        ),
        (
            items,
            pa.DataFrameSchema(
                {
                    "order_item_id": pa.Column(str, unique=True, nullable=False),
                    "order_id": pa.Column(str, nullable=False),
                    "product_id": pa.Column(str, nullable=False),
                    "quantity": pa.Column(int, pa.Check.gt(0), coerce=True),
                    "unit_list_price": pa.Column(float, pa.Check.gt(0.0), coerce=True),
                    "item_discount_amount": pa.Column(float, pa.Check.ge(0.0), coerce=True),
                }
            ),
        ),
        (
            refunds,
            pa.DataFrameSchema(
                {
                    "refund_id": pa.Column(str, unique=True, nullable=False),
                    "order_id": pa.Column(str, nullable=False),
                    "refund_amount": pa.Column(float, pa.Check.gt(0.0), coerce=True),
                    "refund_type": pa.Column(str, pa.Check.isin(VALID_REFUND_TYPES)),
                }
            ),
        ),
        (
            deliveries,
            pa.DataFrameSchema(
                {
                    "delivery_id": pa.Column(str, unique=True, nullable=False),
                    "order_id": pa.Column(str, nullable=False),
                    "delivery_status": pa.Column(str, pa.Check.isin(VALID_DELIVERY_STATUSES)),
                    "forward_shipping_cost": pa.Column(float, pa.Check.ge(0.0), coerce=True),
                    "reverse_shipping_cost": pa.Column(float, pa.Check.ge(0.0), coerce=True),
                }
            ),
        ),
    ]
    for df, schema in schemas:
        try:
            schema.validate(df, lazy=True)
        except (SchemaError, SchemaErrors) as exc:
            raise ValueError(f"Post-cleaning schema validation failed: {exc}") from exc


def _derive_signup_cohort(signup_date_series: pd.Series) -> pd.Series:
    dt = pd.to_datetime(signup_date_series, errors="coerce")
    quarters = ((dt.dt.month - 1) // 3 + 1).astype("Int64")
    return dt.dt.year.astype("Int64").astype(str) + "-Q" + quarters.astype(str)


def run_etl_pipeline(raw_dir: Path | None = None, db_path: Path | None = None) -> PipelineResult:
    """Execute the full validation & reconciliation ETL and persist to DuckDB."""
    t0 = time.perf_counter()
    source_dir = raw_dir or RAW_DATA_DIR
    frames = _validate_headers(source_dir)
    _coerce_numeric_columns(frames)

    orders_ingested = len(frames["orders.csv"])
    logger = ExceptionLogger()

    # 1. ERR_DUPLICATE_EXACT across all 7 CSVs
    pk_map = {
        "customer_profiles.csv": ("customer_id", None),
        "product_costs.csv": ("product_id", None),
        "discount_campaigns.csv": ("campaign_id", None),
        "orders.csv": ("order_id", "order_date"),
        "order_items.csv": ("order_item_id", None),
        "refunds.csv": ("refund_id", "refund_date"),
        "delivery_records.csv": ("delivery_id", "delivered_date"),
    }
    for fname, (pk_col, _) in pk_map.items():
        frames[fname] = _drop_exact_duplicates(frames[fname], fname, pk_col, logger)

    # 2. ERR_DUPLICATE_KEY across all 7 CSVs
    for fname, (pk_col, sort_col) in pk_map.items():
        frames[fname] = _dedup_primary_keys(frames[fname], fname, pk_col, sort_col, logger)

    customers = frames["customer_profiles.csv"]
    products = frames["product_costs.csv"]
    campaigns = frames["discount_campaigns.csv"]
    orders_dedup = frames["orders.csv"]
    items_dedup = frames["order_items.csv"]
    refunds_dedup = frames["refunds.csv"]
    deliveries_dedup = frames["delivery_records.csv"]

    # 3. ERR_ORPHAN_FK
    valid_cust_ids = set(customers["customer_id"])
    valid_prod_ids = set(products["product_id"])
    valid_camp_ids = set(campaigns["campaign_id"])
    all_dedup_order_ids = set(orders_dedup["order_id"])

    # 3a. orders.customer_id
    bad_order_cust = ~orders_dedup["customer_id"].isin(valid_cust_ids)
    for _, row in orders_dedup[bad_order_cust].iterrows():
        logger.log(
            source_file="orders.csv",
            record_id=row["order_id"],
            rule_code="ERR_ORPHAN_FK",
            severity="REJECTED",
            field_name="customer_id",
            original_value=row["customer_id"],
            resolved_value="Quarantined order from financial totals",
            description=f"Order {row['order_id']} references missing customer_id={row['customer_id']}.",
        )
    orders_clean = orders_dedup[~bad_order_cust].copy()

    # 3b. orders.campaign_id (nullable)
    has_camp = orders_clean["campaign_id"].astype(str).str.strip() != ""
    bad_camp = has_camp & (~orders_clean["campaign_id"].isin(valid_camp_ids))
    if bad_camp.any():
        for idx, row in orders_clean[bad_camp].iterrows():
            logger.log(
                source_file="orders.csv",
                record_id=row["order_id"],
                rule_code="ERR_ORPHAN_FK",
                severity="REJECTED",
                field_name="campaign_id",
                original_value=row["campaign_id"],
                resolved_value="Cleared invalid campaign_id",
                description=f"Order {row['order_id']} references unknown campaign_id={row['campaign_id']}.",
            )
            orders_clean.at[idx, "campaign_id"] = ""

    # 3c. order_items.order_id and order_items.product_id
    bad_item_mask = pd.Series(False, index=items_dedup.index)
    for idx, row in items_dedup.iterrows():
        if row["order_id"] not in all_dedup_order_ids:
            bad_item_mask.at[idx] = True
            logger.log(
                source_file="order_items.csv",
                record_id=row["order_item_id"],
                rule_code="ERR_ORPHAN_FK",
                severity="REJECTED",
                field_name="order_id",
                original_value=row["order_id"],
                resolved_value="Quarantined item from financial totals",
                description=f"Order item {row['order_item_id']} references missing order_id={row['order_id']}.",
            )
        elif row["product_id"] not in valid_prod_ids:
            bad_item_mask.at[idx] = True
            logger.log(
                source_file="order_items.csv",
                record_id=row["order_item_id"],
                rule_code="ERR_ORPHAN_FK",
                severity="REJECTED",
                field_name="product_id",
                original_value=row["product_id"],
                resolved_value="Quarantined item from financial totals",
                description=f"Order item {row['order_item_id']} references missing product_id={row['product_id']}.",
            )

    surviving_order_ids = set(orders_clean["order_id"])
    items_clean = items_dedup[
        (~bad_item_mask) & (items_dedup["order_id"].isin(surviving_order_ids))
    ].copy()

    # 3d. refunds.order_id and delivery_records.order_id
    bad_ref_ord = ~refunds_dedup["order_id"].isin(all_dedup_order_ids)
    for _, row in refunds_dedup[bad_ref_ord].iterrows():
        logger.log(
            source_file="refunds.csv",
            record_id=row["refund_id"],
            rule_code="ERR_ORPHAN_FK",
            severity="REJECTED",
            field_name="order_id",
            original_value=row["order_id"],
            resolved_value="Quarantined refund from financial totals",
            description=f"Refund {row['refund_id']} references missing order_id={row['order_id']}.",
        )
    refunds_clean = refunds_dedup[
        (~bad_ref_ord) & (refunds_dedup["order_id"].isin(surviving_order_ids))
    ].copy()

    bad_del_ord = ~deliveries_dedup["order_id"].isin(all_dedup_order_ids)
    for _, row in deliveries_dedup[bad_del_ord].iterrows():
        logger.log(
            source_file="delivery_records.csv",
            record_id=row["delivery_id"],
            rule_code="ERR_ORPHAN_FK",
            severity="REJECTED",
            field_name="order_id",
            original_value=row["order_id"],
            resolved_value="Quarantined delivery record",
            description=f"Delivery {row['delivery_id']} references missing order_id={row['order_id']}.",
        )
    deliveries_clean = deliveries_dedup[
        (~bad_del_ord) & (deliveries_dedup["order_id"].isin(surviving_order_ids))
    ].copy()

    # 4. ERR_INVALID_VALUE
    products = _quarantine_invalid_values(
        products, "product_costs.csv", "product_id", [("unit_cogs", ">", 0.0)], logger
    )
    orders_clean = _quarantine_invalid_values(
        orders_clean,
        "orders.csv",
        "order_id",
        [("order_discount_amount", ">=", 0.0), ("shipping_charged", ">=", 0.0)],
        logger,
    )
    items_clean = _quarantine_invalid_values(
        items_clean,
        "order_items.csv",
        "order_item_id",
        [("quantity", ">", 0.0), ("unit_list_price", ">", 0.0), ("item_discount_amount", ">=", 0.0)],
        logger,
    )
    refunds_clean = _quarantine_invalid_values(
        refunds_clean, "refunds.csv", "refund_id", [("refund_amount", ">", 0.0)], logger
    )
    deliveries_clean = _quarantine_invalid_values(
        deliveries_clean,
        "delivery_records.csv",
        "delivery_id",
        [("forward_shipping_cost", ">=", 0.0), ("reverse_shipping_cost", ">=", 0.0)],
        logger,
    )

    # Keep only orders that still have at least 1 valid item
    active_order_ids = set(items_clean["order_id"])
    orders_clean = orders_clean[orders_clean["order_id"].isin(active_order_ids)].copy()
    refunds_clean = refunds_clean[refunds_clean["order_id"].isin(active_order_ids)].copy()
    deliveries_clean = deliveries_clean[deliveries_clean["order_id"].isin(active_order_ids)].copy()

    _validate_clean_schemas(
        customers, products, campaigns, orders_clean, items_clean, refunds_clean, deliveries_clean
    )

    # Normalize empty strings for nullable fields
    orders_clean["campaign_id"] = orders_clean["campaign_id"].replace("", pd.NA)
    refunds_clean["order_item_id"] = refunds_clean["order_item_id"].replace("", pd.NA)
    deliveries_clean["delivered_date"] = deliveries_clean["delivered_date"].replace("", pd.NA)

    # -------------------------------------------------------------------------
    # Section 4: Line-Item Accounting & Reconciliation
    # -------------------------------------------------------------------------
    customers["signup_cohort"] = _derive_signup_cohort(customers["signup_date"])

    # Merge item attributes with order & product dimensions
    reconciled_items = items_clean.merge(
        orders_clean[
            [
                "order_id",
                "customer_id",
                "order_date",
                "campaign_id",
                "order_discount_amount",
                "shipping_charged",
                "order_status",
            ]
        ],
        on="order_id",
        how="left",
    ).merge(
        products[["product_id", "product_name", "category", "unit_cogs"]],
        on="product_id",
        how="left",
    ).merge(
        customers[["customer_id", "customer_name", "segment", "region", "signup_cohort"]],
        on="customer_id",
        how="left",
    ).merge(
        deliveries_clean[
            ["order_id", "delivery_status", "forward_shipping_cost", "reverse_shipping_cost", "delivered_date"]
        ],
        on="order_id",
        how="left",
    )

    reconciled_items["quantity"] = reconciled_items["quantity"].astype(int)
    reconciled_items["delivery_status"] = reconciled_items["delivery_status"].fillna("In Transit")
    reconciled_items["forward_shipping_cost"] = reconciled_items["forward_shipping_cost"].fillna(0.0)
    reconciled_items["reverse_shipping_cost"] = reconciled_items["reverse_shipping_cost"].fillna(0.0)

    # Formulas 1-4: Gross Item Sales, Allocated Order Discount, Total Item Discount, Net Billed Sales
    reconciled_items["gross_item_sales"] = (
        reconciled_items["quantity"] * reconciled_items["unit_list_price"]
    )
    order_gross_sum = reconciled_items.groupby("order_id")["gross_item_sales"].transform("sum")
    order_item_count = reconciled_items.groupby("order_id")["order_item_id"].transform("count")

    reconciled_items["allocated_order_discount"] = np.where(
        order_gross_sum > 0,
        (reconciled_items["gross_item_sales"] / order_gross_sum) * reconciled_items["order_discount_amount"],
        reconciled_items["order_discount_amount"] / order_item_count,
    )
    reconciled_items["total_item_discount"] = (
        reconciled_items["item_discount_amount"] + reconciled_items["allocated_order_discount"]
    )
    reconciled_items["net_billed_sales"] = (
        reconciled_items["gross_item_sales"] - reconciled_items["total_item_discount"]
    ).clip(lower=0.0)

    # 5. ERR_REFUND_OVERFLOW check & capping
    order_billed_map = reconciled_items.groupby("order_id")["net_billed_sales"].sum().to_dict()
    refunds_capped = refunds_clean.copy()
    order_refund_totals = refunds_capped.groupby("order_id")["refund_amount"].sum()

    for oid, total_ref in order_refund_totals.items():
        net_billed = float(order_billed_map.get(oid, 0.0))
        if total_ref > net_billed + 0.01:
            logger.log(
                source_file="refunds.csv",
                record_id=oid,
                rule_code="ERR_REFUND_OVERFLOW",
                severity="CORRECTED",
                field_name="refund_amount",
                original_value=f"{total_ref:.2f}",
                resolved_value=f"{net_billed:.2f}",
                description=(
                    f"Total refund INR {total_ref:,.2f} for order {oid} exceeds Net Billed Sales "
                    f"INR {net_billed:,.2f}; capped at Net Billed Sales."
                ),
            )
            scale = (net_billed / total_ref) if total_ref > 0 else 0.0
            mask = refunds_capped["order_id"] == oid
            refunds_capped.loc[mask, "refund_amount"] = refunds_capped.loc[mask, "refund_amount"] * scale

    # 6. ERR_STATUS_CONFLICT & reconciled_status per order
    refund_order_flags = refunds_capped.groupby("order_id").agg(
        has_full_refund=("refund_type", lambda s: bool((s == "Full").any())),
        has_partial_refund=("refund_type", lambda s: bool((s == "Partial").any())),
    )

    order_status_frame = (
        reconciled_items[["order_id", "order_status", "delivery_status"]]
        .drop_duplicates(subset=["order_id"])
        .merge(refund_order_flags, on="order_id", how="left")
    )
    order_status_frame["has_full_refund"] = order_status_frame["has_full_refund"].fillna(False)
    order_status_frame["has_partial_refund"] = order_status_frame["has_partial_refund"].fillna(False)

    reconciled_status_map: dict[str, str] = {}
    for _, row in order_status_frame.iterrows():
        oid = row["order_id"]
        o_stat = row["order_status"]
        d_stat = row["delivery_status"]
        has_full = bool(row["has_full_refund"])
        has_partial = bool(row["has_partial_refund"])

        if o_stat == "Completed" and d_stat in ("RTO", "Failed"):
            resolved = "RTO_Failed"
            logger.log(
                source_file="orders.csv",
                record_id=oid,
                rule_code="ERR_STATUS_CONFLICT",
                severity="CORRECTED",
                field_name="order_status",
                original_value=f"order_status={o_stat}, delivery_status={d_stat}",
                resolved_value=resolved,
                description=(
                    f"Order {oid} marked Completed while delivery_status={d_stat}; "
                    f"overridden to RTO_Failed (0 net sales, logistics cost deducted)."
                ),
            )
        elif o_stat == "Cancelled" and d_stat == "Delivered":
            if has_full:
                resolved = "Refunded"
            elif has_partial:
                resolved = "Partially_Refunded"
            else:
                resolved = "Delivered"
            logger.log(
                source_file="orders.csv",
                record_id=oid,
                rule_code="ERR_STATUS_CONFLICT",
                severity="WARNING",
                field_name="order_status",
                original_value=f"order_status={o_stat}, delivery_status={d_stat}",
                resolved_value=resolved,
                description=(
                    f"Order {oid} marked Cancelled while delivery_status=Delivered; "
                    f"trusted physical Delivered state -> {resolved}."
                ),
            )
        elif has_full:
            resolved = "Refunded"
        elif d_stat in ("RTO", "Failed") and o_stat != "Cancelled":
            resolved = "RTO_Failed"
        elif o_stat == "Cancelled":
            resolved = "Cancelled"
        elif has_partial:
            resolved = "Partially_Refunded"
        elif o_stat == "Returned" and d_stat == "Returned":
            resolved = "Refunded"
        else:
            resolved = o_stat

        reconciled_status_map[oid] = resolved

    reconciled_items["reconciled_status"] = reconciled_items["order_id"].map(reconciled_status_map)

    # Formula 5: Allocated Refund (direct item refund if order_item_id present; else pro-rated by net_billed_sales)
    valid_item_ids = set(reconciled_items["order_item_id"])
    has_direct_item = refunds_capped["order_item_id"].notna() & refunds_capped["order_item_id"].isin(valid_item_ids)

    direct_item_refunds = refunds_capped[has_direct_item].groupby("order_item_id")["refund_amount"].sum()
    order_pool_refunds = refunds_capped[~has_direct_item].groupby("order_id")["refund_amount"].sum()

    order_net_billed_series = reconciled_items.groupby("order_id")["net_billed_sales"].transform("sum")
    item_billed_weight = np.where(
        order_net_billed_series > 0,
        reconciled_items["net_billed_sales"] / order_net_billed_series,
        1.0 / order_item_count,
    )

    direct_ref_col = reconciled_items["order_item_id"].map(direct_item_refunds).fillna(0.0)
    pool_ref_col = reconciled_items["order_id"].map(order_pool_refunds).fillna(0.0) * item_billed_weight
    reconciled_items["allocated_refund"] = np.minimum(
        reconciled_items["net_billed_sales"], direct_ref_col + pool_ref_col
    )

    # Formula 6: Net Sales (Reconciled Revenue)
    reconciled_items["net_sales"] = np.where(
        reconciled_items["reconciled_status"].isin(["Cancelled", "RTO_Failed"]),
        0.0,
        (reconciled_items["net_billed_sales"] - reconciled_items["allocated_refund"]).clip(lower=0.0),
    )

    # Formula 7: Adjusted COGS
    reconciled_items["adjusted_cogs"] = np.where(
        reconciled_items["reconciled_status"].isin(["Cancelled", "RTO_Failed", "Refunded"]),
        0.0,
        reconciled_items["quantity"] * reconciled_items["unit_cogs"],
    )

    # Formula 8: Allocated Logistics Cost
    order_logistics_total = (
        reconciled_items["forward_shipping_cost"]
        + reconciled_items["reverse_shipping_cost"]
        - reconciled_items["shipping_charged"]
    )
    reconciled_items["allocated_logistics_cost"] = order_logistics_total * item_billed_weight

    # Formula 9: Estimated Contribution
    reconciled_items["estimated_contribution"] = (
        reconciled_items["net_sales"]
        - reconciled_items["adjusted_cogs"]
        - reconciled_items["allocated_logistics_cost"]
    )

    # Unit tracking for Return Rate % (Formula 10)
    reconciled_items["shipped_units"] = np.where(
        (reconciled_items["delivery_status"] != "Failed")
        & (reconciled_items["reconciled_status"] != "Cancelled"),
        reconciled_items["quantity"],
        0,
    )
    reconciled_items["returned_units"] = np.where(
        reconciled_items["reconciled_status"].isin(["Refunded", "Partially_Refunded", "RTO_Failed"])
        | reconciled_items["delivery_status"].isin(["Returned", "RTO"]),
        reconciled_items["quantity"],
        0,
    )

    # Round monetary columns to 2 decimal places for clean persistence & export
    money_cols = [
        "unit_list_price",
        "item_discount_amount",
        "order_discount_amount",
        "shipping_charged",
        "unit_cogs",
        "forward_shipping_cost",
        "reverse_shipping_cost",
        "gross_item_sales",
        "allocated_order_discount",
        "total_item_discount",
        "net_billed_sales",
        "allocated_refund",
        "net_sales",
        "adjusted_cogs",
        "allocated_logistics_cost",
        "estimated_contribution",
    ]
    for col in money_cols:
        reconciled_items[col] = reconciled_items[col].round(2)

    # Build order-level table (reconciled_orders)
    reconciled_orders = (
        reconciled_items.groupby("order_id", as_index=False)
        .agg(
            order_date=("order_date", "first"),
            customer_id=("customer_id", "first"),
            customer_name=("customer_name", "first"),
            segment=("segment", "first"),
            region=("region", "first"),
            signup_cohort=("signup_cohort", "first"),
            campaign_id=("campaign_id", "first"),
            order_status=("order_status", "first"),
            delivery_status=("delivery_status", "first"),
            reconciled_status=("reconciled_status", "first"),
            item_count=("order_item_id", "count"),
            units_sold=("quantity", "sum"),
            gross_sales=("gross_item_sales", "sum"),
            total_discounts=("total_item_discount", "sum"),
            net_billed_sales=("net_billed_sales", "sum"),
            allocated_refund=("allocated_refund", "sum"),
            net_sales=("net_sales", "sum"),
            adjusted_cogs=("adjusted_cogs", "sum"),
            logistics_cost=("allocated_logistics_cost", "sum"),
            estimated_contribution=("estimated_contribution", "sum"),
        )
        .sort_values("order_date", ascending=False)
        .reset_index(drop=True)
    )
    for col in [
        "gross_sales",
        "total_discounts",
        "net_billed_sales",
        "allocated_refund",
        "net_sales",
        "adjusted_cogs",
        "logistics_cost",
        "estimated_contribution",
    ]:
        reconciled_orders[col] = reconciled_orders[col].round(2)

    reconciled_orders["contribution_margin_pct"] = np.where(
        reconciled_orders["net_sales"] > 0,
        (reconciled_orders["estimated_contribution"] / reconciled_orders["net_sales"]) * 100.0,
        0.0,
    ).round(2)

    # Attach campaign metadata to reconciled_items for downstream analytics
    reconciled_items = reconciled_items.merge(
        campaigns[["campaign_id", "campaign_name", "discount_type"]],
        on="campaign_id",
        how="left",
    )

    # Build exception_report DataFrame
    exception_report = logger.to_dataframe()

    # Build kpi_summary single-row DataFrame
    gross_sales = float(reconciled_items["gross_item_sales"].sum())
    total_discounts = float(reconciled_items["total_item_discount"].sum())
    total_refunds = float(reconciled_items["allocated_refund"].sum())
    net_sales = float(reconciled_items["net_sales"].sum())
    total_cogs = float(reconciled_items["adjusted_cogs"].sum())
    logistics_cost = float(reconciled_items["allocated_logistics_cost"].sum())
    estimated_contribution = float(reconciled_items["estimated_contribution"].sum())
    contribution_margin_pct = (estimated_contribution / net_sales * 100.0) if net_sales > 0 else 0.0

    shipped_units = int(reconciled_items["shipped_units"].sum())
    returned_units = int(reconciled_items["returned_units"].sum())
    return_rate_pct = (returned_units / shipped_units * 100.0) if shipped_units > 0 else 0.0

    # Leakage breakdown (additive operational leakage components)
    rto_failed_rev_loss = float(
        reconciled_items.loc[reconciled_items["reconciled_status"] == "RTO_Failed", "net_billed_sales"].sum()
    )
    wasted_logistics = float(
        reconciled_items.loc[
            reconciled_items["reconciled_status"].isin(["RTO_Failed", "Refunded"]),
            "allocated_logistics_cost",
        ].sum()
    )
    leakage_total = total_refunds + rto_failed_rev_loss + wasted_logistics

    kpi_summary = pd.DataFrame(
        [
            {
                "gross_sales": round(gross_sales, 2),
                "total_discounts": round(total_discounts, 2),
                "total_refunds": round(total_refunds, 2),
                "net_sales": round(net_sales, 2),
                "total_cogs": round(total_cogs, 2),
                "logistics_cost": round(logistics_cost, 2),
                "estimated_contribution": round(estimated_contribution, 2),
                "contribution_margin_pct": round(contribution_margin_pct, 2),
                "return_rate_pct": round(return_rate_pct, 2),
                "leakage_total": round(leakage_total, 2),
                "refund_leakage": round(total_refunds, 2),
                "rto_failed_revenue_loss": round(rto_failed_rev_loss, 2),
                "wasted_logistics_cost": round(wasted_logistics, 2),
                "exception_count": int(len(exception_report)),
                "total_orders": int(len(reconciled_orders)),
                "total_units_sold": int(reconciled_items["quantity"].sum()),
            }
        ]
    )

    persist_pipeline_tables(
        reconciled_items=reconciled_items,
        reconciled_orders=reconciled_orders,
        exception_report=exception_report,
        kpi_summary=kpi_summary,
        db_path=db_path,
    )

    by_rule = (
        exception_report["rule_code"].value_counts().to_dict()
        if not exception_report.empty
        else {}
    )
    by_sev = (
        exception_report["severity"].value_counts().to_dict()
        if not exception_report.empty
        else {}
    )
    duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return PipelineResult(
        source_dir=str(source_dir),
        orders_ingested=orders_ingested,
        orders_reconciled=len(reconciled_orders),
        items_reconciled=len(reconciled_items),
        exception_count=len(exception_report),
        exceptions_by_rule={str(k): int(v) for k, v in by_rule.items()},
        exceptions_by_severity={str(k): int(v) for k, v in by_sev.items()},
        duration_ms=duration_ms,
    )
