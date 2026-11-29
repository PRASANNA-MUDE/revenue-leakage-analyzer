# Project: E-Commerce Revenue Leakage & Customer Profitability Analyzer

## 1. Tech Stack
- **Backend:** Python 3.11+, FastAPI, Pandas, Pandera (validation), DuckDB (analytics & storage), Uvicorn.
- **Frontend:** Next.js 14+ (App Router), TypeScript, Tailwind CSS, Shadcn/UI, Recharts, Lucide Icons.
- **Currency:** INR (₹) formatted consistently across API and UI.

## 2. Input CSV Schemas (`backend/data/raw/`)
All 7 files must be ingested and validated against these exact schemas:

1. **`orders.csv`**
   - `order_id` (str, PK, e.g., `ORD-10001`)
   - `customer_id` (str, FK -> `customer_profiles.customer_id`)
   - `order_date` (YYYY-MM-DD HH:MM:SS)
   - `campaign_id` (str, nullable, FK -> `discount_campaigns.campaign_id`)
   - `order_discount_amount` (float >= 0) — order-level coupon/promo discount
   - `shipping_charged` (float >= 0) — shipping fee paid by customer
   - `order_status` (enum: `Completed`, `Cancelled`, `Pending`, `Returned`)

2. **`order_items.csv`**
   - `order_item_id` (str, PK, e.g., `ITM-50001`)
   - `order_id` (str, FK -> `orders.order_id`)
   - `product_id` (str, FK -> `product_costs.product_id`)
   - `quantity` (int > 0)
   - `unit_list_price` (float > 0)
   - `item_discount_amount` (float >= 0) — line-level discount

3. **`customer_profiles.csv`**
   - `customer_id` (str, PK, e.g., `CUST-001`)
   - `customer_name` (str)
   - `signup_date` (YYYY-MM-DD) — used to derive acquisition cohort (`YYYY-Q1`, `YYYY-Q2`, etc.)
   - `segment` (enum: `VIP`, `Regular`, `New`, `At-Risk`)
   - `region` (str)

4. **`product_costs.csv`**
   - `product_id` (str, PK, e.g., `PROD-101`)
   - `product_name` (str)
   - `category` (enum: `Electronics`, `Apparel`, `Home & Kitchen`, `Beauty`, `Accessories`)
   - `unit_cogs` (float > 0) — Cost of Goods Sold per unit

5. **`discount_campaigns.csv`**
   - `campaign_id` (str, PK, e.g., `CAMP-01`)
   - `campaign_name` (str)
   - `discount_type` (enum: `Percentage`, `Flat`, `BOGO`)
   - `discount_value` (float > 0)
   - `max_discount_cap` (float >= 0)
   - `start_date` (YYYY-MM-DD)
   - `end_date` (YYYY-MM-DD)

6. **`refunds.csv`**
   - `refund_id` (str, PK, e.g., `REF-9001`)
   - `order_id` (str, FK -> `orders.order_id`)
   - `order_item_id` (str, nullable, FK -> `order_items.order_item_id`)
   - `refund_date` (YYYY-MM-DD)
   - `refund_amount` (float > 0)
   - `refund_type` (enum: `Full`, `Partial`)
   - `refund_reason` (str)

7. **`delivery_records.csv`**
   - `delivery_id` (str, PK, e.g., `DEL-7001`)
   - `order_id` (str, FK -> `orders.order_id`)
   - `delivery_status` (enum: `Delivered`, `In Transit`, `RTO`, `Returned`, `Failed`)
   - `forward_shipping_cost` (float >= 0) — actual logistics cost borne by company
   - `reverse_shipping_cost` (float >= 0) — return pickup cost borne by company
   - `delivered_date` (YYYY-MM-DD, nullable)

## 3. Data Quality Validation & Exception Rules
Every anomaly is logged into `exception_report` with: `exception_id`, `source_file`, `record_id`, `rule_code`, `severity` (`REJECTED` | `CORRECTED` | `WARNING`), `field_name`, `original_value`, `resolved_value`, and `description`.

- **`ERR_DUPLICATE_EXACT` (`REJECTED`):** Exact duplicate row across all columns -> drop duplicate, keep first.
- **`ERR_DUPLICATE_KEY` (`CORRECTED`):** Duplicate primary key (`order_id` / `order_item_id`) with differing timestamps/values -> keep latest valid record, log older record as superseded.
- **`ERR_ORPHAN_FK` (`REJECTED`):** `order_items.order_id`, `order_items.product_id`, or `orders.customer_id` missing from parent table -> quarantine record from financial totals.
- **`ERR_INVALID_VALUE` (`REJECTED`):** `quantity <= 0`, `unit_list_price <= 0`, or negative discount/cost -> quarantine record.
- **`ERR_REFUND_OVERFLOW` (`CORRECTED`):** Total `refund_amount` for an order exceeds its Net Billed Amount -> cap refund at Net Billed Amount and log discrepancy.
- **`ERR_STATUS_CONFLICT` (`CORRECTED`):** Mismatch between `orders.order_status`, `delivery_records.delivery_status`, and `refunds`:
  1. If `delivery_status == 'RTO'` or `'Failed'` while `order_status == 'Completed'` -> override reconciled status to `RTO_Failed` (0 net sales, logistics cost still deducted).
  2. If `order_status == 'Cancelled'` while `delivery_status == 'Delivered'` -> flag `WARNING` and trust physical `Delivered` state unless a full refund exists.
  3. If `Full` refund exists -> set reconciled status to `Refunded`.
  4. If `Partial` refund exists on a `Delivered` order -> set reconciled status to `Partially_Refunded`.

## 4. Accounting & Reconciliation Formulas (Line-Item Level)
1. **Gross Item Sales:** `quantity * unit_list_price`
2. **Allocated Order Discount:** Pro-rate `orders.order_discount_amount` across valid items in that order proportional to each item's `Gross Item Sales`.
3. **Total Item Discount:** `item_discount_amount + Allocated Order Discount`
4. **Net Billed Sales:** `Gross Item Sales - Total Item Discount`
5. **Allocated Refund:** Direct `refund_amount` if `order_item_id` is present; otherwise pro-rate order-level `refund_amount` across items by `Net Billed Sales` weight.
6. **Net Sales (Reconciled Revenue):**
   - `0` if reconciled status is `Cancelled` or `RTO_Failed`
   - Otherwise: `Net Billed Sales - Allocated Refund`
7. **Adjusted COGS:**
   - `0` if reconciled status is `Cancelled`, `RTO_Failed`, or `Refunded` (goods recovered/not shipped)
   - Otherwise: `quantity * unit_cogs`
8. **Allocated Logistics Cost:** Pro-rate `(forward_shipping_cost + reverse_shipping_cost - shipping_charged)` across order items.
9. **Estimated Contribution:** `Net Sales - Adjusted COGS - Allocated Logistics Cost`
10. **Return Rate (%):** `(Returned or Refunded Units / Total Shipped Units) * 100`
11. **High-Sales / Low-Contribution Flag:** Any product, campaign, or cohort whose **Net Sales is above the median** for its group AND **Contribution Margin % (`Estimated Contribution / Net Sales`) is below 10% (or negative)**.

## 5. FastAPI Endpoints Contract
- `POST /api/pipeline/run` — Runs ETL on `backend/data/raw/` (or uploaded zip/CSVs) and persists tables to DuckDB.
- `GET /api/kpis` — Returns global totals: `gross_sales`, `total_discounts`, `total_refunds`, `net_sales`, `total_cogs`, `logistics_cost`, `estimated_contribution`, `contribution_margin_pct`, `return_rate_pct`, `leakage_total`, `exception_count`.
- `GET /api/analytics/products` — Ranked product & category profitability + `is_leakage_trap` boolean.
- `GET /api/analytics/campaigns` — Ranked campaign ROI, discount burn, return rate, and contribution.
- `GET /api/analytics/cohorts` — Customer segment & signup-quarter cohort profitability.
- `GET /api/drilldown?dimension={product|campaign|cohort|status}&value={id}` — Returns matching reconciled order-level rows as audit evidence.
- `GET /api/exceptions?severity={ALL|REJECTED|CORRECTED|WARNING}&rule_code={code}` — Paginated data-quality exception report.
- `GET /api/export/{reconciled_orders|exceptions}` — Streams downloadable CSV file.
