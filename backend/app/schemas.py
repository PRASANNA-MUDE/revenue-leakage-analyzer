"""Pydantic response and request schemas for the Revenue Leakage Analyzer API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PipelineRunResponse(BaseModel):
    status: str
    source_dir: str
    orders_ingested: int
    orders_reconciled: int
    items_reconciled: int
    exception_count: int
    exceptions_by_rule: dict[str, int]
    exceptions_by_severity: dict[str, int]
    duration_ms: float


class KPIResponse(BaseModel):
    gross_sales: float
    total_discounts: float
    total_refunds: float
    net_sales: float
    total_cogs: float
    logistics_cost: float
    estimated_contribution: float
    contribution_margin_pct: float
    return_rate_pct: float
    leakage_total: float
    exception_count: int
    total_orders: int = 0
    total_units_sold: int = 0
    leakage_breakdown: dict[str, float] = Field(default_factory=dict)


class ProductAnalyticsItem(BaseModel):
    product_id: str
    product_name: str
    category: str
    units_sold: int
    returned_units: int
    gross_sales: float
    total_discounts: float
    total_refunds: float
    net_sales: float
    adjusted_cogs: float
    logistics_cost: float
    estimated_contribution: float
    contribution_margin_pct: float
    return_rate_pct: float
    is_leakage_trap: bool


class CampaignAnalyticsItem(BaseModel):
    campaign_id: str
    campaign_name: str
    discount_type: str
    order_count: int
    gross_sales: float
    discount_burn: float
    total_refunds: float
    net_sales: float
    adjusted_cogs: float
    logistics_cost: float
    estimated_contribution: float
    contribution_margin_pct: float
    return_rate_pct: float
    roi_pct: float
    is_leakage_trap: bool


class CohortAnalyticsItem(BaseModel):
    cohort_key: str
    signup_cohort: str
    segment: str
    customer_count: int
    order_count: int
    gross_sales: float
    total_discounts: float
    total_refunds: float
    net_sales: float
    adjusted_cogs: float
    logistics_cost: float
    estimated_contribution: float
    contribution_margin_pct: float
    return_rate_pct: float
    is_leakage_trap: bool


class DrilldownOrderItem(BaseModel):
    order_id: str
    order_date: str
    customer_id: str
    customer_name: str
    segment: str
    signup_cohort: str
    campaign_id: str | None = None
    order_status: str
    delivery_status: str
    reconciled_status: str
    gross_sales: float
    total_discounts: float
    net_billed_sales: float
    allocated_refund: float
    net_sales: float
    adjusted_cogs: float
    logistics_cost: float
    estimated_contribution: float
    contribution_margin_pct: float


class DrilldownResponse(BaseModel):
    dimension: str
    value: str
    total: int
    items: list[DrilldownOrderItem]


class ExceptionItem(BaseModel):
    exception_id: str
    source_file: str
    record_id: str
    rule_code: str
    severity: str
    field_name: str
    original_value: str
    resolved_value: str
    description: str


class ExceptionsPageResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    counts_by_severity: dict[str, int]
    counts_by_rule: dict[str, int]
    items: list[ExceptionItem]


class ValidationRuleDoc(BaseModel):
    rule_code: str
    severity: str
    title: str
    description: str


class FormulaDoc(BaseModel):
    step: int
    metric: str
    formula: str
    notes: str


class RulesResponse(BaseModel):
    currency: str
    validation_rules: list[ValidationRuleDoc]
    accounting_formulas: list[FormulaDoc]


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthUser(BaseModel):
    name: str
    email: str
    role: str


class LoginResponse(BaseModel):
    access_token: str
    user: AuthUser
