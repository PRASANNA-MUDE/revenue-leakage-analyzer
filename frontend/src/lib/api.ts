/**
 * Strongly-typed API client matching backend/app/schemas.py and backend/app/main.py.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export interface PipelineRunResponse {
  status: string;
  source_dir: string;
  orders_ingested: number;
  orders_reconciled: number;
  items_reconciled: number;
  exception_count: number;
  exceptions_by_rule: Record<string, number>;
  exceptions_by_severity: Record<string, number>;
  duration_ms: number;
}

export interface KPIResponse {
  gross_sales: number;
  total_discounts: number;
  total_refunds: number;
  net_sales: number;
  total_cogs: number;
  logistics_cost: number;
  estimated_contribution: number;
  contribution_margin_pct: number;
  return_rate_pct: number;
  leakage_total: number;
  exception_count: number;
  total_orders: number;
  total_units_sold: number;
  leakage_breakdown: Record<string, number>;
}

export interface ProductAnalyticsItem {
  product_id: string;
  product_name: string;
  category: string;
  units_sold: number;
  returned_units: number;
  gross_sales: number;
  total_discounts: number;
  total_refunds: number;
  net_sales: number;
  adjusted_cogs: number;
  logistics_cost: number;
  estimated_contribution: number;
  contribution_margin_pct: number;
  return_rate_pct: number;
  is_leakage_trap: boolean;
}

export interface CampaignAnalyticsItem {
  campaign_id: string;
  campaign_name: string;
  discount_type: string;
  order_count: number;
  gross_sales: number;
  discount_burn: number;
  total_refunds: number;
  net_sales: number;
  adjusted_cogs: number;
  logistics_cost: number;
  estimated_contribution: number;
  contribution_margin_pct: number;
  return_rate_pct: number;
  roi_pct: number;
  is_leakage_trap: boolean;
}

export interface CohortAnalyticsItem {
  cohort_key: string;
  signup_cohort: string;
  segment: string;
  customer_count: number;
  order_count: number;
  gross_sales: number;
  total_discounts: number;
  total_refunds: number;
  net_sales: number;
  adjusted_cogs: number;
  logistics_cost: number;
  estimated_contribution: number;
  contribution_margin_pct: number;
  return_rate_pct: number;
  is_leakage_trap: boolean;
}

export type DrilldownDimension =
  | "product"
  | "campaign"
  | "cohort"
  | "status"
  | "category"
  | "segment";

export interface DrilldownOrderItem {
  order_id: string;
  order_date: string;
  customer_id: string;
  customer_name: string;
  segment: string;
  signup_cohort: string;
  campaign_id: string | null;
  order_status: string;
  delivery_status: string;
  reconciled_status: string;
  gross_sales: number;
  total_discounts: number;
  net_billed_sales: number;
  allocated_refund: number;
  net_sales: number;
  adjusted_cogs: number;
  logistics_cost: number;
  estimated_contribution: number;
  contribution_margin_pct: number;
}

export interface DrilldownResponse {
  dimension: string;
  value: string;
  total: number;
  items: DrilldownOrderItem[];
}

export interface ExceptionItem {
  exception_id: string;
  source_file: string;
  record_id: string;
  rule_code: string;
  severity: "REJECTED" | "CORRECTED" | "WARNING" | string;
  field_name: string;
  original_value: string;
  resolved_value: string;
  description: string;
}

export interface ExceptionsPageResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  counts_by_severity: Record<string, number>;
  counts_by_rule: Record<string, number>;
  items: ExceptionItem[];
}

export interface ValidationRuleDoc {
  rule_code: string;
  severity: string;
  title: string;
  description: string;
}

export interface FormulaDoc {
  step: number;
  metric: string;
  formula: string;
  notes: string;
}

export interface RulesResponse {
  currency: string;
  validation_rules: ValidationRuleDoc[];
  accounting_formulas: FormulaDoc[];
}

export interface AuthUser {
  name: string;
  email: string;
  role: "Lead Finance Auditor" | "Executive Viewer" | string;
}

export interface LoginResponse {
  access_token: string;
  user: AuthUser;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
  });
  if (!res.ok) {
    let message = `API request failed (${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body?.detail) {
        message = body.detail;
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(message);
  }
  return (await res.json()) as T;
}

export async function fetchHealth(): Promise<{ status: string }> {
  return apiFetch<{ status: string }>("/api/health");
}

export async function fetchKpis(): Promise<KPIResponse> {
  return apiFetch<KPIResponse>("/api/kpis");
}

export async function fetchProducts(category?: string): Promise<ProductAnalyticsItem[]> {
  const qs = category && category !== "ALL" ? `?category=${encodeURIComponent(category)}` : "";
  return apiFetch<ProductAnalyticsItem[]>(`/api/analytics/products${qs}`);
}

export async function fetchCampaigns(): Promise<CampaignAnalyticsItem[]> {
  return apiFetch<CampaignAnalyticsItem[]>("/api/analytics/campaigns");
}

export async function fetchCohorts(): Promise<CohortAnalyticsItem[]> {
  return apiFetch<CohortAnalyticsItem[]>("/api/analytics/cohorts");
}

export async function fetchDrilldown(params: {
  dimension: DrilldownDimension;
  value: string;
  limit?: number;
  offset?: number;
}): Promise<DrilldownResponse> {
  const search = new URLSearchParams({
    dimension: params.dimension,
    value: params.value,
    limit: String(params.limit ?? 100),
    offset: String(params.offset ?? 0),
  });
  return apiFetch<DrilldownResponse>(`/api/drilldown?${search.toString()}`);
}

export async function fetchExceptions(params: {
  severity?: string;
  rule_code?: string;
  q?: string;
  page?: number;
  page_size?: number;
}): Promise<ExceptionsPageResponse> {
  const search = new URLSearchParams();
  if (params.severity) search.set("severity", params.severity);
  if (params.rule_code && params.rule_code !== "ALL") search.set("rule_code", params.rule_code);
  if (params.q) search.set("q", params.q);
  search.set("page", String(params.page ?? 1));
  search.set("page_size", String(params.page_size ?? 25));
  return apiFetch<ExceptionsPageResponse>(`/api/exceptions?${search.toString()}`);
}

export async function fetchRules(): Promise<RulesResponse> {
  return apiFetch<RulesResponse>("/api/rules");
}

export async function runPipeline(files?: FileList | File[] | null): Promise<PipelineRunResponse> {
  if (files && files.length > 0) {
    const formData = new FormData();
    Array.from(files).forEach((file) => {
      formData.append("files", file);
    });
    return apiFetch<PipelineRunResponse>("/api/pipeline/run", {
      method: "POST",
      body: formData,
    });
  }
  return apiFetch<PipelineRunResponse>("/api/pipeline/run", {
    method: "POST",
  });
}

export function getExportUrl(dataset: "reconciled_orders" | "exceptions"): string {
  return `${API_BASE_URL}/api/export/${dataset}`;
}

export async function loginRequest(email: string, password: string): Promise<LoginResponse> {
  return apiFetch<LoginResponse>("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}
