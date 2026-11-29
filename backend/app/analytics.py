"""DuckDB query and aggregation helpers for analytics, drilldown, and exceptions."""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from app.database import get_connection
from app.schemas import (
    CampaignAnalyticsItem,
    CohortAnalyticsItem,
    DrilldownOrderItem,
    DrilldownResponse,
    ExceptionItem,
    ExceptionsPageResponse,
    KPIResponse,
    ProductAnalyticsItem,
)


def _compute_median(values: list[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2 == 1:
        return float(s[mid])
    return float((s[mid - 1] + s[mid]) / 2.0)


def fetch_kpis(db_path: Path | None = None) -> KPIResponse:
    with get_connection(read_only=True, db_path=db_path) as conn:
        df = conn.execute("SELECT * FROM kpi_summary LIMIT 1").df()
    if df.empty:
        raise ValueError("KPI summary table is empty. Run pipeline first.")
    row = df.iloc[0]
    return KPIResponse(
        gross_sales=float(row["gross_sales"]),
        total_discounts=float(row["total_discounts"]),
        total_refunds=float(row["total_refunds"]),
        net_sales=float(row["net_sales"]),
        total_cogs=float(row["total_cogs"]),
        logistics_cost=float(row["logistics_cost"]),
        estimated_contribution=float(row["estimated_contribution"]),
        contribution_margin_pct=float(row["contribution_margin_pct"]),
        return_rate_pct=float(row["return_rate_pct"]),
        leakage_total=float(row["leakage_total"]),
        exception_count=int(row["exception_count"]),
        total_orders=int(row["total_orders"]),
        total_units_sold=int(row["total_units_sold"]),
        leakage_breakdown={
            "refund_leakage": float(row["refund_leakage"]),
            "rto_failed_revenue_loss": float(row["rto_failed_revenue_loss"]),
            "wasted_logistics_cost": float(row["wasted_logistics_cost"]),
        },
    )


def fetch_product_analytics(
    category: str | None = None,
    db_path: Path | None = None,
) -> list[ProductAnalyticsItem]:
    query = """
        SELECT
            product_id,
            product_name,
            category,
            CAST(SUM(quantity) AS INTEGER) AS units_sold,
            CAST(SUM(returned_units) AS INTEGER) AS returned_units,
            CAST(SUM(shipped_units) AS INTEGER) AS shipped_units,
            ROUND(SUM(gross_item_sales), 2) AS gross_sales,
            ROUND(SUM(total_item_discount), 2) AS total_discounts,
            ROUND(SUM(allocated_refund), 2) AS total_refunds,
            ROUND(SUM(net_sales), 2) AS net_sales,
            ROUND(SUM(adjusted_cogs), 2) AS adjusted_cogs,
            ROUND(SUM(allocated_logistics_cost), 2) AS logistics_cost,
            ROUND(SUM(estimated_contribution), 2) AS estimated_contribution
        FROM reconciled_items
        GROUP BY product_id, product_name, category
        ORDER BY net_sales DESC
    """
    with get_connection(read_only=True, db_path=db_path) as conn:
        df = conn.execute(query).df()

    if df.empty:
        return []

    median_net_sales = _compute_median(df["net_sales"].astype(float).tolist())

    items: list[ProductAnalyticsItem] = []
    for _, row in df.iterrows():
        net_sales = float(row["net_sales"])
        contrib = float(row["estimated_contribution"])
        margin_pct = round((contrib / net_sales * 100.0), 2) if net_sales > 0 else 0.0
        shipped = int(row["shipped_units"])
        ret = int(row["returned_units"])
        ret_rate = round((ret / shipped * 100.0), 2) if shipped > 0 else 0.0
        is_trap = bool(net_sales > median_net_sales and margin_pct < 10.0)

        if category and category != "ALL" and row["category"] != category:
            continue

        items.append(
            ProductAnalyticsItem(
                product_id=str(row["product_id"]),
                product_name=str(row["product_name"]),
                category=str(row["category"]),
                units_sold=int(row["units_sold"]),
                returned_units=ret,
                gross_sales=float(row["gross_sales"]),
                total_discounts=float(row["total_discounts"]),
                total_refunds=float(row["total_refunds"]),
                net_sales=net_sales,
                adjusted_cogs=float(row["adjusted_cogs"]),
                logistics_cost=float(row["logistics_cost"]),
                estimated_contribution=contrib,
                contribution_margin_pct=margin_pct,
                return_rate_pct=ret_rate,
                is_leakage_trap=is_trap,
            )
        )
    return items


def fetch_campaign_analytics(db_path: Path | None = None) -> list[CampaignAnalyticsItem]:
    query = """
        SELECT
            campaign_id,
            COALESCE(campaign_name, campaign_id) AS campaign_name,
            COALESCE(discount_type, 'Unknown') AS discount_type,
            CAST(COUNT(DISTINCT order_id) AS INTEGER) AS order_count,
            CAST(SUM(returned_units) AS INTEGER) AS returned_units,
            CAST(SUM(shipped_units) AS INTEGER) AS shipped_units,
            ROUND(SUM(gross_item_sales), 2) AS gross_sales,
            ROUND(SUM(total_item_discount), 2) AS discount_burn,
            ROUND(SUM(allocated_refund), 2) AS total_refunds,
            ROUND(SUM(net_sales), 2) AS net_sales,
            ROUND(SUM(adjusted_cogs), 2) AS adjusted_cogs,
            ROUND(SUM(allocated_logistics_cost), 2) AS logistics_cost,
            ROUND(SUM(estimated_contribution), 2) AS estimated_contribution
        FROM reconciled_items
        WHERE campaign_id IS NOT NULL AND TRIM(CAST(campaign_id AS VARCHAR)) != ''
        GROUP BY campaign_id, campaign_name, discount_type
        ORDER BY net_sales DESC
    """
    with get_connection(read_only=True, db_path=db_path) as conn:
        df = conn.execute(query).df()

    if df.empty:
        return []

    median_net_sales = _compute_median(df["net_sales"].astype(float).tolist())

    items: list[CampaignAnalyticsItem] = []
    for _, row in df.iterrows():
        net_sales = float(row["net_sales"])
        contrib = float(row["estimated_contribution"])
        disc_burn = float(row["discount_burn"])
        margin_pct = round((contrib / net_sales * 100.0), 2) if net_sales > 0 else 0.0
        roi_pct = round((contrib / disc_burn * 100.0), 2) if disc_burn > 0 else 0.0
        shipped = int(row["shipped_units"])
        ret = int(row["returned_units"])
        ret_rate = round((ret / shipped * 100.0), 2) if shipped > 0 else 0.0
        is_trap = bool(net_sales > median_net_sales and margin_pct < 10.0)

        items.append(
            CampaignAnalyticsItem(
                campaign_id=str(row["campaign_id"]),
                campaign_name=str(row["campaign_name"]),
                discount_type=str(row["discount_type"]),
                order_count=int(row["order_count"]),
                gross_sales=float(row["gross_sales"]),
                discount_burn=disc_burn,
                total_refunds=float(row["total_refunds"]),
                net_sales=net_sales,
                adjusted_cogs=float(row["adjusted_cogs"]),
                logistics_cost=float(row["logistics_cost"]),
                estimated_contribution=contrib,
                contribution_margin_pct=margin_pct,
                return_rate_pct=ret_rate,
                roi_pct=roi_pct,
                is_leakage_trap=is_trap,
            )
        )
    return items


def fetch_cohort_analytics(db_path: Path | None = None) -> list[CohortAnalyticsItem]:
    query = """
        SELECT
            signup_cohort,
            segment,
            CAST(COUNT(DISTINCT customer_id) AS INTEGER) AS customer_count,
            CAST(COUNT(DISTINCT order_id) AS INTEGER) AS order_count,
            CAST(SUM(returned_units) AS INTEGER) AS returned_units,
            CAST(SUM(shipped_units) AS INTEGER) AS shipped_units,
            ROUND(SUM(gross_item_sales), 2) AS gross_sales,
            ROUND(SUM(total_item_discount), 2) AS total_discounts,
            ROUND(SUM(allocated_refund), 2) AS total_refunds,
            ROUND(SUM(net_sales), 2) AS net_sales,
            ROUND(SUM(adjusted_cogs), 2) AS adjusted_cogs,
            ROUND(SUM(allocated_logistics_cost), 2) AS logistics_cost,
            ROUND(SUM(estimated_contribution), 2) AS estimated_contribution
        FROM reconciled_items
        GROUP BY signup_cohort, segment
        ORDER BY signup_cohort ASC, segment ASC
    """
    with get_connection(read_only=True, db_path=db_path) as conn:
        df = conn.execute(query).df()

    if df.empty:
        return []

    median_net_sales = _compute_median(df["net_sales"].astype(float).tolist())

    items: list[CohortAnalyticsItem] = []
    for _, row in df.iterrows():
        net_sales = float(row["net_sales"])
        contrib = float(row["estimated_contribution"])
        margin_pct = round((contrib / net_sales * 100.0), 2) if net_sales > 0 else 0.0
        shipped = int(row["shipped_units"])
        ret = int(row["returned_units"])
        ret_rate = round((ret / shipped * 100.0), 2) if shipped > 0 else 0.0
        is_trap = bool(net_sales > median_net_sales and margin_pct < 10.0)
        cohort_str = str(row["signup_cohort"])
        segment_str = str(row["segment"])

        items.append(
            CohortAnalyticsItem(
                cohort_key=f"{cohort_str} | {segment_str}",
                signup_cohort=cohort_str,
                segment=segment_str,
                customer_count=int(row["customer_count"]),
                order_count=int(row["order_count"]),
                gross_sales=float(row["gross_sales"]),
                total_discounts=float(row["total_discounts"]),
                total_refunds=float(row["total_refunds"]),
                net_sales=net_sales,
                adjusted_cogs=float(row["adjusted_cogs"]),
                logistics_cost=float(row["logistics_cost"]),
                estimated_contribution=contrib,
                contribution_margin_pct=margin_pct,
                return_rate_pct=ret_rate,
                is_leakage_trap=is_trap,
            )
        )
    return items


def fetch_drilldown(
    dimension: str,
    value: str,
    limit: int = 100,
    offset: int = 0,
    db_path: Path | None = None,
) -> DrilldownResponse:
    dim = dimension.strip().lower()
    val = value.strip()

    where_clauses: dict[str, tuple[str, list[object]]] = {
        "product": (
            "order_id IN (SELECT DISTINCT order_id FROM reconciled_items WHERE product_id = ?)",
            [val],
        ),
        "category": (
            "order_id IN (SELECT DISTINCT order_id FROM reconciled_items WHERE category = ?)",
            [val],
        ),
        "campaign": ("campaign_id = ?", [val]),
        "status": ("reconciled_status = ?", [val]),
        "segment": ("segment = ?", [val]),
    }

    if dim == "cohort":
        if "|" in val:
            parts = [p.strip() for p in val.split("|", 1)]
            where_sql = "signup_cohort = ? AND segment = ?"
            params: list[object] = [parts[0], parts[1]]
        else:
            where_sql = "signup_cohort = ?"
            params = [val]
    elif dim in where_clauses:
        where_sql, params = where_clauses[dim]
    else:
        raise ValueError(
            f"Unsupported dimension '{dimension}'. Must be one of: product, campaign, cohort, status, category, segment."
        )

    with get_connection(read_only=True, db_path=db_path) as conn:
        total = int(
            conn.execute(
                f"SELECT COUNT(*) FROM reconciled_orders WHERE {where_sql}",
                params,
            ).fetchone()[0]
        )
        df = conn.execute(
            f"""
            SELECT * FROM reconciled_orders
            WHERE {where_sql}
            ORDER BY order_date DESC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).df()

    items = [
        DrilldownOrderItem(
            order_id=str(r["order_id"]),
            order_date=str(r["order_date"]),
            customer_id=str(r["customer_id"]),
            customer_name=str(r["customer_name"]),
            segment=str(r["segment"]),
            signup_cohort=str(r["signup_cohort"]),
            campaign_id=None if pd.isna(r["campaign_id"]) else str(r["campaign_id"]),
            order_status=str(r["order_status"]),
            delivery_status=str(r["delivery_status"]),
            reconciled_status=str(r["reconciled_status"]),
            gross_sales=float(r["gross_sales"]),
            total_discounts=float(r["total_discounts"]),
            net_billed_sales=float(r["net_billed_sales"]),
            allocated_refund=float(r["allocated_refund"]),
            net_sales=float(r["net_sales"]),
            adjusted_cogs=float(r["adjusted_cogs"]),
            logistics_cost=float(r["logistics_cost"]),
            estimated_contribution=float(r["estimated_contribution"]),
            contribution_margin_pct=float(r["contribution_margin_pct"]),
        )
        for _, r in df.iterrows()
    ]

    return DrilldownResponse(dimension=dim, value=val, total=total, items=items)


def fetch_exceptions(
    severity: str = "ALL",
    rule_code: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 25,
    db_path: Path | None = None,
) -> ExceptionsPageResponse:
    clauses: list[str] = []
    params: list[object] = []

    sev = severity.strip().upper()
    if sev and sev != "ALL":
        clauses.append("severity = ?")
        params.append(sev)

    if rule_code and rule_code.strip().upper() != "ALL":
        clauses.append("rule_code = ?")
        params.append(rule_code.strip())

    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        clauses.append(
            "("
            "LOWER(record_id) LIKE ? OR "
            "LOWER(source_file) LIKE ? OR "
            "LOWER(field_name) LIKE ? OR "
            "LOWER(description) LIKE ? OR "
            "LOWER(original_value) LIKE ? OR "
            "LOWER(resolved_value) LIKE ?"
            ")"
        )
        params.extend([like] * 6)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * page_size

    with get_connection(read_only=True, db_path=db_path) as conn:
        sev_rows = conn.execute(
            "SELECT severity, COUNT(*) FROM exception_report GROUP BY severity"
        ).fetchall()
        rule_rows = conn.execute(
            "SELECT rule_code, COUNT(*) FROM exception_report GROUP BY rule_code"
        ).fetchall()

        total = int(
            conn.execute(f"SELECT COUNT(*) FROM exception_report {where_sql}", params).fetchone()[0]
        )
        df = conn.execute(
            f"""
            SELECT * FROM exception_report
            {where_sql}
            ORDER BY exception_id ASC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).df()

    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    items = [
        ExceptionItem(
            exception_id=str(r["exception_id"]),
            source_file=str(r["source_file"]),
            record_id=str(r["record_id"]),
            rule_code=str(r["rule_code"]),
            severity=str(r["severity"]),
            field_name=str(r["field_name"]),
            original_value=str(r["original_value"]),
            resolved_value=str(r["resolved_value"]),
            description=str(r["description"]),
        )
        for _, r in df.iterrows()
    ]

    return ExceptionsPageResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        counts_by_severity={str(k): int(v) for k, v in sev_rows},
        counts_by_rule={str(k): int(v) for k, v in rule_rows},
        items=items,
    )


def fetch_export_dataframe(dataset: str, db_path: Path | None = None) -> pd.DataFrame:
    ds = dataset.strip().lower()
    table_map = {
        "reconciled_orders": "reconciled_orders",
        "exceptions": "exception_report",
    }
    if ds not in table_map:
        raise ValueError("Unsupported export dataset. Choose 'reconciled_orders' or 'exceptions'.")

    table_name = table_map[ds]
    with get_connection(read_only=True, db_path=db_path) as conn:
        return conn.execute(f"SELECT * FROM {table_name}").df()
