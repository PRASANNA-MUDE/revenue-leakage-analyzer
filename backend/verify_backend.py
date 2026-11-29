"""End-to-end verification script for the Revenue Leakage Analyzer backend.

Runs the ETL pipeline against backend/data/raw/, asserts all injected anomaly
counts and leakage traps, and verifies every FastAPI endpoint via TestClient.
"""

from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

# Ensure backend/ is on sys.path so `from app...` resolves regardless of CWD
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import RAW_DATA_DIR
from app.etl import run_etl_pipeline
from app.main import app
from app.schemas import (
    CampaignAnalyticsItem,
    CohortAnalyticsItem,
    DrilldownResponse,
    ExceptionsPageResponse,
    KPIResponse,
    LoginResponse,
    PipelineRunResponse,
    ProductAnalyticsItem,
    RulesResponse,
)

EXPECTED_EXCEPTION_COUNTS = {
    "ERR_DUPLICATE_EXACT": 25,
    "ERR_DUPLICATE_KEY": 20,
    "ERR_ORPHAN_FK": 15,
    "ERR_INVALID_VALUE": 20,
    "ERR_REFUND_OVERFLOW": 15,
    "ERR_STATUS_CONFLICT": 40,
}


def main() -> None:
    print("=" * 72)
    print("1. RUNNING ETL PIPELINE ON backend/data/raw/")
    print("=" * 72)
    etl_res = run_etl_pipeline()
    print(f"  Orders ingested   : {etl_res.orders_ingested:,}")
    print(f"  Orders reconciled : {etl_res.orders_reconciled:,}")
    print(f"  Items reconciled  : {etl_res.items_reconciled:,}")
    print(f"  Total exceptions  : {etl_res.exception_count:,}")
    print(f"  Duration (ms)     : {etl_res.duration_ms}")
    print("  Exceptions by rule:")
    for rule_code, expected in EXPECTED_EXCEPTION_COUNTS.items():
        actual = etl_res.exceptions_by_rule.get(rule_code, 0)
        print(f"    {rule_code:<22}: {actual:>4} (expected {expected})")
        assert actual == expected, f"Expected {expected} for {rule_code}, got {actual}"

    print("\n" + "=" * 72)
    print("2. VERIFYING ALL FASTAPI ENDPOINTS VIA TestClient")
    print("=" * 72)

    with TestClient(app) as client:
        # Health
        r = client.get("/api/health")
        assert r.status_code == 200 and r.json()["status"] == "ok"
        print("  [PASS] GET /api/health")

        # Auth login (auditor, exec, invalid)
        r = client.post(
            "/api/auth/login",
            json={"email": "auditor@revaudit.io", "password": "audit123"},
        )
        assert r.status_code == 200, r.text
        auditor_login = LoginResponse(**r.json())
        assert auditor_login.user.name == "Prasanna Mude"
        assert auditor_login.user.role == "Lead Finance Auditor"
        assert len(auditor_login.access_token) > 10

        r = client.post(
            "/api/auth/login",
            json={"email": "exec@revaudit.io", "password": "view123"},
        )
        assert r.status_code == 200, r.text
        exec_login = LoginResponse(**r.json())
        assert exec_login.user.name == "Executive Reviewer"
        assert exec_login.user.role == "Executive Viewer"

        r = client.post(
            "/api/auth/login",
            json={"email": "auditor@revaudit.io", "password": "wrong-password"},
        )
        assert r.status_code == 401 and r.json() == {"detail": "Invalid email or password"}
        print("  [PASS] POST /api/auth/login (auditor, exec, and 401 invalid credentials)")

        # Pipeline run (default)
        r = client.post("/api/pipeline/run")
        assert r.status_code == 200, r.text
        pipe_res = PipelineRunResponse(**r.json())
        assert pipe_res.exception_count == sum(EXPECTED_EXCEPTION_COUNTS.values())
        print("  [PASS] POST /api/pipeline/run (default raw dir)")

        # Pipeline run (ZIP upload)
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for csv_file in RAW_DATA_DIR.glob("*.csv"):
                zf.write(csv_file, arcname=csv_file.name)
        zip_buf.seek(0)
        r = client.post(
            "/api/pipeline/run",
            files=[("files", ("raw_bundle.zip", zip_buf.getvalue(), "application/zip"))],
        )
        assert r.status_code == 200, r.text
        zip_res = PipelineRunResponse(**r.json())
        assert zip_res.exception_count == sum(EXPECTED_EXCEPTION_COUNTS.values())
        print("  [PASS] POST /api/pipeline/run (ZIP upload)")

        # KPIs
        r = client.get("/api/kpis")
        assert r.status_code == 200, r.text
        kpis = KPIResponse(**r.json())
        print(
            f"  [PASS] GET /api/kpis -> Gross=INR {kpis.gross_sales:,.2f}, "
            f"Net=INR {kpis.net_sales:,.2f}, Contrib=INR {kpis.estimated_contribution:,.2f} "
            f"({kpis.contribution_margin_pct:.2f}%), ReturnRate={kpis.return_rate_pct:.2f}%, "
            f"Leakage=INR {kpis.leakage_total:,.2f}"
        )

        # Products
        r = client.get("/api/analytics/products")
        assert r.status_code == 200, r.text
        products = [ProductAnalyticsItem(**item) for item in r.json()]
        assert len(products) == 60
        trap_products = {p.product_id: p for p in products if p.is_leakage_trap}
        for pid in ("PROD-101", "PROD-113", "PROD-125"):
            assert pid in trap_products, f"{pid} was not flagged as is_leakage_trap=True!"
            assert trap_products[pid].estimated_contribution < 0, f"{pid} contribution is not negative!"
        print(
            f"  [PASS] GET /api/analytics/products -> 60 products, "
            f"traps={sorted(trap_products.keys())}"
        )
        for pid in ("PROD-101", "PROD-113", "PROD-125"):
            p = trap_products[pid]
            print(
                f"         {p.product_id} ({p.product_name}): NetSales=INR {p.net_sales:,.2f}, "
                f"Contrib=INR {p.estimated_contribution:,.2f} ({p.contribution_margin_pct:.2f}%), "
                f"ReturnRate={p.return_rate_pct:.2f}%"
            )

        # Campaigns
        r = client.get("/api/analytics/campaigns")
        assert r.status_code == 200, r.text
        campaigns = [CampaignAnalyticsItem(**item) for item in r.json()]
        assert len(campaigns) == 8
        trap_campaigns = {c.campaign_id: c for c in campaigns if c.is_leakage_trap}
        assert "CAMP-04" in trap_campaigns, "CAMP-04 was not flagged as is_leakage_trap=True!"
        print(
            f"  [PASS] GET /api/analytics/campaigns -> 8 campaigns, "
            f"traps={sorted(trap_campaigns.keys())}"
        )
        c4 = trap_campaigns["CAMP-04"]
        print(
            f"         CAMP-04 ({c4.campaign_name}): NetSales=INR {c4.net_sales:,.2f}, "
            f"Contrib=INR {c4.estimated_contribution:,.2f} ({c4.contribution_margin_pct:.2f}%), "
            f"DiscountBurn=INR {c4.discount_burn:,.2f}"
        )

        # Cohorts
        r = client.get("/api/analytics/cohorts")
        assert r.status_code == 200, r.text
        cohorts = [CohortAnalyticsItem(**item) for item in r.json()]
        assert len(cohorts) > 0
        print(f"  [PASS] GET /api/analytics/cohorts -> {len(cohorts)} cohort-segment cells")

        # Drilldown across all supported dimensions
        sample_cohort = cohorts[0].cohort_key
        for dim, val in [
            ("product", "PROD-101"),
            ("campaign", "CAMP-04"),
            ("cohort", sample_cohort),
            ("status", "RTO_Failed"),
            ("category", "Electronics"),
            ("segment", "VIP"),
        ]:
            r = client.get("/api/drilldown", params={"dimension": dim, "value": val, "limit": 10})
            assert r.status_code == 200, f"Drilldown failed for {dim}={val}: {r.text}"
            dd = DrilldownResponse(**r.json())
            assert dd.total > 0 and len(dd.items) > 0
            print(f"  [PASS] GET /api/drilldown?dimension={dim}&value={val} -> {dd.total} orders")

        # Invalid drilldown dimension -> clean 400 JSON
        r = client.get("/api/drilldown", params={"dimension": "invalid_dim", "value": "x"})
        assert r.status_code == 400 and "detail" in r.json()

        # Exceptions (all + filtered)
        r = client.get("/api/exceptions", params={"severity": "ALL", "page": 1, "page_size": 25})
        assert r.status_code == 200, r.text
        exc_page = ExceptionsPageResponse(**r.json())
        assert exc_page.total == sum(EXPECTED_EXCEPTION_COUNTS.values())
        assert len(exc_page.items) == 25

        r = client.get(
            "/api/exceptions",
            params={"severity": "CORRECTED", "rule_code": "ERR_REFUND_OVERFLOW", "q": "ORD-"},
        )
        assert r.status_code == 200, r.text
        exc_filtered = ExceptionsPageResponse(**r.json())
        assert exc_filtered.total == 15
        print(
            f"  [PASS] GET /api/exceptions -> total={exc_page.total}, "
            f"filtered ERR_REFUND_OVERFLOW={exc_filtered.total}"
        )

        # Exports
        for dataset in ("reconciled_orders", "exceptions"):
            r = client.get(f"/api/export/{dataset}")
            assert r.status_code == 200
            assert "text/csv" in r.headers.get("content-type", "")
            rows = list(csv.reader(io.StringIO(r.text)))
            assert len(rows) > 1
            print(f"  [PASS] GET /api/export/{dataset} -> {len(rows) - 1:,} CSV rows")

        r = client.get("/api/export/unknown_table")
        assert r.status_code == 400 and "detail" in r.json()

        # Rules
        r = client.get("/api/rules")
        assert r.status_code == 200, r.text
        rules = RulesResponse(**r.json())
        assert len(rules.validation_rules) == 6 and len(rules.accounting_formulas) == 11
        print("  [PASS] GET /api/rules -> 6 validation rules & 11 accounting formulas")

    print("=" * 72)
    print("ALL BACKEND CHECKS PASSED!")
    print("=" * 72)


if __name__ == "__main__":
    main()
