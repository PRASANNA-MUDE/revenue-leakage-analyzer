"""FastAPI application entrypoint for the Revenue Leakage & Customer Profitability Analyzer."""

from __future__ import annotations

import hmac
import io
import secrets
import tempfile
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from app.analytics import (
    fetch_campaign_analytics,
    fetch_cohort_analytics,
    fetch_drilldown,
    fetch_exceptions,
    fetch_export_dataframe,
    fetch_kpis,
    fetch_product_analytics,
)
from app.database import db_is_initialized
from app.etl import REQUIRED_COLUMNS, run_etl_pipeline
from app.schemas import (
    AuthUser,
    CampaignAnalyticsItem,
    CohortAnalyticsItem,
    DrilldownResponse,
    ExceptionsPageResponse,
    FormulaDoc,
    KPIResponse,
    LoginRequest,
    LoginResponse,
    PipelineRunResponse,
    ProductAnalyticsItem,
    RulesResponse,
    ValidationRuleDoc,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure DuckDB is initialized on first startup."""
    if not db_is_initialized():
        run_etl_pipeline()
    yield


app = FastAPI(
    title="E-Commerce Revenue Leakage & Customer Profitability Analyzer",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
@app.exception_handler(FileNotFoundError)
async def client_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Return structured 400 JSON errors for validation or missing input errors."""
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Return structured JSON errors instead of raw tracebacks."""
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error while processing reconciliation request."},
    )


def _stage_uploaded_files(files: list[UploadFile], target_dir: Path) -> None:
    """Save uploaded CSVs or safely extract CSVs from a ZIP archive into target_dir."""
    if len(files) == 1 and (files[0].filename or "").lower().endswith(".zip"):
        raw_bytes = files[0].file.read()
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                for member in zf.infolist():
                    if member.is_dir():
                        continue
                    safe_name = Path(member.filename).name
                    if not safe_name.lower().endswith(".csv"):
                        continue
                    (target_dir / safe_name).write_bytes(zf.read(member.filename))
        except zipfile.BadZipFile as exc:
            raise ValueError("Uploaded file is not a valid ZIP archive.") from exc
    else:
        for upload in files:
            safe_name = Path(upload.filename or "").name
            if not safe_name.lower().endswith(".csv"):
                raise ValueError(f"Unsupported file type '{safe_name}'. Upload CSV files or a single ZIP archive.")
            (target_dir / safe_name).write_bytes(upload.file.read())

    missing = [name for name in REQUIRED_COLUMNS if not (target_dir / name).exists()]
    if missing:
        raise ValueError(f"Upload is missing required CSV files: {missing}")


DEMO_ACCOUNTS: dict[str, dict[str, str]] = {
    "auditor@revaudit.io": {
        "password": "audit123",
        "name": "Prasanna Mude",
        "role": "Lead Finance Auditor",
    },
    "exec@revaudit.io": {
        "password": "view123",
        "name": "Executive Reviewer",
        "role": "Executive Viewer",
    },
}


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login", response_model=LoginResponse)
def auth_login(payload: LoginRequest) -> LoginResponse:
    """Authenticate a RevAudit user against built-in role accounts."""
    normalized_email = payload.email.strip().lower()
    account = DEMO_ACCOUNTS.get(normalized_email)
    if not account or not hmac.compare_digest(payload.password, account["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return LoginResponse(
        access_token=secrets.token_urlsafe(32),
        user=AuthUser(
            name=account["name"],
            email=normalized_email,
            role=account["role"],
        ),
    )


@app.post("/api/pipeline/run", response_model=PipelineRunResponse)
def run_pipeline(files: list[UploadFile] | None = File(default=None)) -> PipelineRunResponse:
    """Run ETL on default backend/data/raw/ or uploaded ZIP/CSV files."""
    if files:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            _stage_uploaded_files(files, tmp_path)
            res = run_etl_pipeline(raw_dir=tmp_path)
            source_label = "uploaded_bundle"
    else:
        res = run_etl_pipeline()
        source_label = res.source_dir

    return PipelineRunResponse(
        status="completed",
        source_dir=source_label,
        orders_ingested=res.orders_ingested,
        orders_reconciled=res.orders_reconciled,
        items_reconciled=res.items_reconciled,
        exception_count=res.exception_count,
        exceptions_by_rule=res.exceptions_by_rule,
        exceptions_by_severity=res.exceptions_by_severity,
        duration_ms=res.duration_ms,
    )


@app.get("/api/kpis", response_model=KPIResponse)
def get_kpis() -> KPIResponse:
    return fetch_kpis()


@app.get("/api/analytics/products", response_model=list[ProductAnalyticsItem])
def get_product_analytics(
    category: str | None = Query(default=None),
) -> list[ProductAnalyticsItem]:
    return fetch_product_analytics(category=category)


@app.get("/api/analytics/campaigns", response_model=list[CampaignAnalyticsItem])
def get_campaign_analytics() -> list[CampaignAnalyticsItem]:
    return fetch_campaign_analytics()


@app.get("/api/analytics/cohorts", response_model=list[CohortAnalyticsItem])
def get_cohort_analytics() -> list[CohortAnalyticsItem]:
    return fetch_cohort_analytics()


@app.get("/api/drilldown", response_model=DrilldownResponse)
def get_drilldown(
    dimension: str = Query(..., description="product | campaign | cohort | status | category | segment"),
    value: str = Query(..., description="Target identifier or label for the selected dimension"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> DrilldownResponse:
    return fetch_drilldown(dimension=dimension, value=value, limit=limit, offset=offset)


@app.get("/api/exceptions", response_model=ExceptionsPageResponse)
def get_exceptions(
    severity: str = Query(default="ALL"),
    rule_code: str | None = Query(default=None),
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
) -> ExceptionsPageResponse:
    return fetch_exceptions(
        severity=severity,
        rule_code=rule_code,
        q=q,
        page=page,
        page_size=page_size,
    )


@app.get("/api/export/{dataset}")
def export_dataset(dataset: str) -> StreamingResponse:
    df = fetch_export_dataframe(dataset)
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)
    filename = f"{dataset}.csv"
    return StreamingResponse(
        iter([csv_buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/rules", response_model=RulesResponse)
def get_rules() -> RulesResponse:
    return RulesResponse(
        currency="INR (₹)",
        validation_rules=[
            ValidationRuleDoc(
                rule_code="ERR_DUPLICATE_EXACT",
                severity="REJECTED",
                title="Exact Row Deduplication",
                description="Exact duplicate row across all columns is dropped while keeping the first occurrence.",
            ),
            ValidationRuleDoc(
                rule_code="ERR_DUPLICATE_KEY",
                severity="CORRECTED",
                title="Primary Key Conflict Resolution",
                description="Duplicate primary key (e.g., order_id) with differing timestamps/values keeps the latest valid record and logs the superseded record.",
            ),
            ValidationRuleDoc(
                rule_code="ERR_ORPHAN_FK",
                severity="REJECTED",
                title="Foreign Key Integrity Quarantine",
                description="Records with missing parent customer_id, product_id, or order_id are quarantined from financial totals.",
            ),
            ValidationRuleDoc(
                rule_code="ERR_INVALID_VALUE",
                severity="REJECTED",
                title="Domain & Boundary Enforcement",
                description="Quarantines line items or orders with quantity <= 0, unit_list_price <= 0, or negative discounts/costs.",
            ),
            ValidationRuleDoc(
                rule_code="ERR_REFUND_OVERFLOW",
                severity="CORRECTED",
                title="Refund Cap Guardrail",
                description="When total refund_amount for an order exceeds Net Billed Sales, refunds are capped at Net Billed Sales and the discrepancy is logged.",
            ),
            ValidationRuleDoc(
                rule_code="ERR_STATUS_CONFLICT",
                severity="CORRECTED / WARNING",
                title="Order vs. Delivery & Refund State Reconciliation",
                description="Completed orders with RTO/Failed delivery are overridden to RTO_Failed (0 net sales, logistics cost retained). Cancelled orders with Delivered physical state trigger WARNING unless refunded.",
            ),
        ],
        accounting_formulas=[
            FormulaDoc(step=1, metric="Gross Item Sales", formula="quantity * unit_list_price", notes="Line-item gross revenue before discounts."),
            FormulaDoc(step=2, metric="Allocated Order Discount", formula="(Gross Item Sales / Order Gross Sales) * order_discount_amount", notes="Order-level coupon pro-rated across valid items."),
            FormulaDoc(step=3, metric="Total Item Discount", formula="item_discount_amount + Allocated Order Discount", notes="Combined promotional burn on the line item."),
            FormulaDoc(step=4, metric="Net Billed Sales", formula="Gross Item Sales - Total Item Discount", notes="Actual invoice amount billed to customer."),
            FormulaDoc(step=5, metric="Allocated Refund", formula="Direct item refund_amount if order_item_id present; else pro-rated by Net Billed Sales", notes="Capped at order Net Billed Sales."),
            FormulaDoc(step=6, metric="Net Sales (Reconciled Revenue)", formula="0 if status in (Cancelled, RTO_Failed) else Net Billed Sales - Allocated Refund", notes="True retained revenue."),
            FormulaDoc(step=7, metric="Adjusted COGS", formula="0 if status in (Cancelled, RTO_Failed, Refunded) else quantity * unit_cogs", notes="Recovered inventory on full returns/RTOs zeroes COGS."),
            FormulaDoc(step=8, metric="Allocated Logistics Cost", formula="(forward_shipping_cost + reverse_shipping_cost - shipping_charged) * item_weight", notes="Pro-rated net shipping cost borne by company."),
            FormulaDoc(step=9, metric="Estimated Contribution", formula="Net Sales - Adjusted COGS - Allocated Logistics Cost", notes="True unit-level profit contribution."),
            FormulaDoc(step=10, metric="Return Rate (%)", formula="(Returned or Refunded Units / Total Shipped Units) * 100", notes="Physical return & refund incidence."),
            FormulaDoc(step=11, metric="High-Sales / Low-Contribution Flag", formula="(Net Sales > Group Median) AND (Estimated Contribution / Net Sales < 10%)", notes="Identifies revenue-rich margin-destroying traps."),
        ],
    )
