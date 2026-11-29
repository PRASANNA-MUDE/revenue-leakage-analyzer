"""Synthetic dataset generator for the Revenue Leakage & Customer Profitability Analyzer.

Generates 7 CSV files in backend/data/raw/ matching Section 2 of PLAN.md, while
intentionally injecting data-quality anomalies (Section 3) and High-Sales /
Low-Contribution leakage traps (Section 4).
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
RAW_DIR = Path(__file__).resolve().parent / "data" / "raw"
AS_OF_DATE = date(2026, 11, 28)

SEGMENTS = ["VIP", "Regular", "New", "At-Risk"]
REGIONS = ["North", "South", "West", "East", "Central"]
CATEGORIES = ["Electronics", "Apparel", "Home & Kitchen", "Beauty", "Accessories"]

# Intentional High-Sales / Low-Contribution product IDs
TRAP_PRODUCT_IDS = {"PROD-101", "PROD-113", "PROD-125"}
TRAP_CAMPAIGN_ID = "CAMP-04"


def _rand_date(rng: np.random.Generator, start: date, end: date) -> date:
    days = (end - start).days
    if days <= 0:
        return start
    return start + timedelta(days=int(rng.integers(0, days + 1)))


def generate_customers(rng: np.random.Generator, fake: Faker, n: int = 800) -> pd.DataFrame:
    rows = []
    # Span 2024-Q1 (2024-01-01) to 2026-Q3 (2026-09-30)
    q_start = date(2024, 1, 1)
    q_end = date(2026, 9, 30)
    for i in range(1, n + 1):
        cid = f"CUST-{i:03d}"
        seg_roll = rng.random()
        if seg_roll < 0.14:
            segment = "VIP"
            signup = _rand_date(rng, date(2024, 1, 1), date(2025, 9, 30))
        elif seg_roll < 0.58:
            segment = "Regular"
            signup = _rand_date(rng, date(2024, 1, 1), date(2026, 6, 30))
        elif seg_roll < 0.80:
            segment = "New"
            signup = _rand_date(rng, date(2026, 1, 1), q_end)
        else:
            segment = "At-Risk"
            signup = _rand_date(rng, q_start, date(2025, 12, 31))

        rows.append(
            {
                "customer_id": cid,
                "customer_name": fake.name(),
                "signup_date": signup.strftime("%Y-%m-%d"),
                "segment": segment,
                "region": str(rng.choice(REGIONS)),
            }
        )
    return pd.DataFrame(rows)


def generate_products(rng: np.random.Generator) -> tuple[pd.DataFrame, dict[str, float]]:
    catalog: dict[str, list[tuple[str, float, float]]] = {
        "Electronics": [
            ("4K Action Camera Pro", 6450.0, 7499.0),  # PROD-101 (TRAP)
            ("Wireless ANC Earbuds", 1350.0, 3499.0),
            ("Smart Fitness Watch", 1800.0, 4499.0),
            ("Mechanical Gaming Keyboard", 1500.0, 3899.0),
            ("27W GaN Fast Charger", 420.0, 1199.0),
            ("Portable Bluetooth Speaker", 1100.0, 2799.0),
            ("10000mAh Power Bank", 580.0, 1499.0),
            ("USB-C Multiport Hub", 680.0, 1799.0),
            ("Smart Wi-Fi Plug Set", 480.0, 1299.0),
            ("HD Webcam Ringlight", 950.0, 2499.0),
            ("Ergonomic Wireless Mouse", 520.0, 1399.0),
            ("Noise-Cancelling Headphones", 2400.0, 5999.0),
        ],
        "Apparel": [
            ("Designer Heavy Parka", 3550.0, 4199.0),  # PROD-113 (TRAP)
            ("Supima Cotton Crew Tee", 340.0, 999.0),
            ("Slim Fit Stretch Chinos", 720.0, 1999.0),
            ("Linen Resort Shirt", 650.0, 1799.0),
            ("Merino Wool Pullover", 1100.0, 2899.0),
            ("Athletic Running Shorts", 360.0, 999.0),
            ("Classic Denim Jacket", 1250.0, 3299.0),
            ("Tailored Formal Trousers", 850.0, 2299.0),
            ("Breathable Polo T-Shirt", 430.0, 1199.0),
            ("Quilted Sleeveless Vest", 780.0, 2099.0),
            ("Loungewear Joggers", 490.0, 1399.0),
            ("Cotton Oxford Shirt", 620.0, 1699.0),
        ],
        "Home & Kitchen": [
            ("Cast Iron Dutch Oven Set", 4150.0, 4799.0),  # PROD-125 (TRAP)
            ("Stainless Steel French Press", 580.0, 1599.0),
            ("Borosilicate Meal Prep Set", 460.0, 1299.0),
            ("Digital Kitchen Scale", 340.0, 999.0),
            ("Bamboo Chopping Board", 290.0, 849.0),
            ("Electric Milk Frother", 420.0, 1199.0),
            ("Ceramic Dinnerware 6-Pc", 1150.0, 2999.0),
            ("Vacuum Insulated Flask", 410.0, 1149.0),
            ("Microfiber Bath Towel Set", 480.0, 1349.0),
            ("Aroma Diffuser Lamp", 640.0, 1749.0),
            ("Non-Stick Kadhai with Lid", 760.0, 1999.0),
            ("Cotton Bedsheet Queen", 690.0, 1899.0),
        ],
        "Beauty": [
            ("Vitamin C Radiance Serum", 290.0, 899.0),
            ("Hyaluronic Acid Moisturizer", 320.0, 949.0),
            ("SPF 50 Matte Sunscreen", 240.0, 699.0),
            ("Niacinamide Clarifying Toner", 220.0, 649.0),
            ("Keratin Repair Hair Mask", 310.0, 899.0),
            ("Rosewater Facial Mist", 180.0, 549.0),
            ("Charcoal Detox Clay Mask", 250.0, 749.0),
            ("Argan Oil Hair Serum", 270.0, 799.0),
            ("Matte Liquid Lip Duo", 260.0, 799.0),
            ("Gentle Oat Cleanser", 210.0, 629.0),
            ("Under-Eye Peptide Gel", 340.0, 999.0),
            ("Sandalwood Body Wash", 230.0, 679.0),
        ],
        "Accessories": [
            ("Full-Grain Leather Wallet", 480.0, 1399.0),
            ("Polarized Aviator Sunglasses", 590.0, 1699.0),
            ("Anti-Theft Laptop Backpack", 980.0, 2599.0),
            ("Minimalist Analog Watch", 1100.0, 2999.0),
            ("Canvas Weekender Duffel", 1050.0, 2799.0),
            ("Braided Leather Belt", 350.0, 999.0),
            ("RFID Travel Passport Holder", 310.0, 899.0),
            ("Silicone Sport Watch Band", 180.0, 549.0),
            ("Microfiber Gym Towel Pouch", 210.0, 599.0),
            ("Padded Tech Organizer", 430.0, 1199.0),
            ("Foldable UV Umbrella", 290.0, 849.0),
            ("Stainless Keychain Carabiner", 150.0, 449.0),
        ],
    }

    rows = []
    list_prices: dict[str, float] = {}
    idx = 101
    for cat in CATEGORIES:
        for name, cogs, list_price in catalog[cat]:
            pid = f"PROD-{idx}"
            # Small deterministic jitter on non-trap products
            if pid not in TRAP_PRODUCT_IDS:
                cogs_val = round(cogs * float(rng.uniform(0.97, 1.03)), 2)
            else:
                cogs_val = round(cogs, 2)
            rows.append(
                {
                    "product_id": pid,
                    "product_name": name,
                    "category": cat,
                    "unit_cogs": cogs_val,
                }
            )
            list_prices[pid] = float(list_price)
            idx += 1

    return pd.DataFrame(rows), list_prices


def generate_campaigns() -> pd.DataFrame:
    campaigns = [
        ("CAMP-01", "New Year Kickoff", "Percentage", 15.0, 1000.0, "2024-01-01", "2024-04-30"),
        ("CAMP-02", "Summer Saver Flat", "Flat", 250.0, 250.0, "2024-05-01", "2024-08-31"),
        ("CAMP-03", "Monsoon BOGO Bash", "BOGO", 50.0, 1500.0, "2024-09-01", "2024-12-31"),
        ("CAMP-04", "Electronics Flash Burn", "Percentage", 45.0, 15000.0, "2025-01-01", "2025-12-31"),
        ("CAMP-05", "Spring Refresh Flat", "Flat", 300.0, 300.0, "2025-02-01", "2025-06-30"),
        ("CAMP-06", "Festive Mega Sale", "Percentage", 18.0, 1500.0, "2025-09-01", "2025-12-31"),
        ("CAMP-07", "Republic Day BOGO", "BOGO", 50.0, 2000.0, "2026-01-01", "2026-05-31"),
        ("CAMP-08", "Diwali Super Deals", "Percentage", 15.0, 1200.0, "2026-06-01", "2026-11-28"),
    ]
    return pd.DataFrame(
        campaigns,
        columns=[
            "campaign_id",
            "campaign_name",
            "discount_type",
            "discount_value",
            "max_discount_cap",
            "start_date",
            "end_date",
        ],
    )


def main() -> None:
    random.seed(SEED)
    rng = np.random.default_rng(SEED)
    fake = Faker("en_IN")
    Faker.seed(SEED)

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    customers_df = generate_customers(rng, fake, n=800)
    products_df, list_prices = generate_products(rng)
    campaigns_df = generate_campaigns()

    # Lookup helpers
    cust_signup = {
        row["customer_id"]: date.fromisoformat(row["signup_date"])
        for _, row in customers_df.iterrows()
    }
    cust_segment = {
        row["customer_id"]: row["segment"]
        for _, row in customers_df.iterrows()
    }
    cust_ids = customers_df["customer_id"].tolist()

    prod_category = {
        row["product_id"]: row["category"] for _, row in products_df.iterrows()
    }
    prod_cogs = {
        row["product_id"]: float(row["unit_cogs"]) for _, row in products_df.iterrows()
    }
    prod_ids = products_df["product_id"].tolist()
    non_trap_prod_ids = [p for p in prod_ids if p not in TRAP_PRODUCT_IDS]
    electronics_non_trap = [
        p for p in non_trap_prod_ids if prod_category[p] == "Electronics"
    ]
    trap_prod_list = sorted(TRAP_PRODUCT_IDS)

    camp_meta = {}
    for _, row in campaigns_df.iterrows():
        camp_meta[row["campaign_id"]] = {
            "type": row["discount_type"],
            "value": float(row["discount_value"]),
            "cap": float(row["max_discount_cap"]),
            "start": date.fromisoformat(row["start_date"]),
            "end": date.fromisoformat(row["end_date"]),
        }

    # Build ~4,995 base orders so delivery_records=5,000 and orders=5,030
    n_base_orders = 4995

    # Reserve disjoint index blocks for clean anomaly injection:
    # - Indices 0..9 (10): exact duplicate in orders.csv (ERR_DUPLICATE_EXACT)
    # - Indices 10..24 (15): items from these orders get exact dup in order_items.csv (ERR_DUPLICATE_EXACT)
    # - Indices 25..44 (20): duplicate order_id with differing timestamp/amount (ERR_DUPLICATE_KEY)
    # - Indices 45..64 (20): first item gets invalid value (ERR_INVALID_VALUE)
    # - Indices 65..79 (15): refund overflow (ERR_REFUND_OVERFLOW)
    # - Indices 80..104 (25): Completed order + RTO/Failed delivery (ERR_STATUS_CONFLICT)
    # - Indices 105..119 (15): Cancelled order + Delivered delivery (ERR_STATUS_CONFLICT)
    # - Indices 120..869 (750): Intentional CAMP-04 Electronics flash-sale leakage trap orders
    # - Indices 870..1269 (400): Intentional high-volume trap product orders
    # - Indices 1270..4994: Standard organic e-commerce orders

    orders_rows: list[dict] = []
    items_rows: list[dict] = []
    delivery_rows: list[dict] = []
    refund_rows: list[dict] = []

    item_seq = 50001
    del_seq = 7001
    ref_seq = 9001

    for idx in range(n_base_orders):
        oid = f"ORD-{10001 + idx}"
        is_anomaly_reserved = idx < 120
        is_camp04_trap = 120 <= idx < 870
        is_prod_trap = 870 <= idx < 1270

        # Select customer & valid order date >= signup_date
        if is_camp04_trap:
            # Eligible customers signed up on or before CAMP-04 end
            eligible = [c for c in cust_ids if cust_signup[c] <= camp_meta[TRAP_CAMPAIGN_ID]["end"]]
            cid = str(rng.choice(eligible))
            c_start = max(cust_signup[cid], camp_meta[TRAP_CAMPAIGN_ID]["start"])
            odate = _rand_date(rng, c_start, camp_meta[TRAP_CAMPAIGN_ID]["end"])
            camp_id = TRAP_CAMPAIGN_ID
        else:
            cid = str(rng.choice(cust_ids))
            signup = cust_signup[cid]
            odate = _rand_date(rng, signup, AS_OF_DATE)

            # Pick an active campaign covering odate ~52% of the time (excluding CAMP-04 for clean baseline)
            active_camps = [
                k
                for k, v in camp_meta.items()
                if k != TRAP_CAMPAIGN_ID and v["start"] <= odate <= v["end"]
            ]
            if active_camps and rng.random() < 0.52 and not is_anomaly_reserved:
                camp_id = str(rng.choice(active_camps))
            elif active_camps and is_anomaly_reserved and rng.random() < 0.4:
                camp_id = str(rng.choice(active_camps))
            else:
                camp_id = ""

        hour = int(rng.integers(0, 24))
        minute = int(rng.integers(0, 60))
        second = int(rng.integers(0, 60))
        order_dt_str = f"{odate.strftime('%Y-%m-%d')} {hour:02d}:{minute:02d}:{second:02d}"

        # Determine line items for this order
        if is_camp04_trap:
            n_items = int(rng.choice([1, 2, 3], p=[0.40, 0.42, 0.18]))
        elif is_prod_trap:
            n_items = int(rng.choice([1, 2, 3], p=[0.40, 0.38, 0.22]))
        elif idx < 120:
            n_items = 2
        else:
            n_items = int(rng.choice([1, 2, 3, 4], p=[0.20, 0.38, 0.28, 0.14]))

        order_items_local = []
        order_gross = 0.0
        for j in range(n_items):
            iid = f"ITM-{item_seq}"
            item_seq += 1

            if is_camp04_trap:
                pid = str(rng.choice(electronics_non_trap))
                qty = int(rng.choice([1, 2], p=[0.7, 0.3]))
            elif is_prod_trap and j == 0:
                pid = trap_prod_list[idx % len(trap_prod_list)]
                qty = int(rng.choice([1, 2], p=[0.65, 0.35]))
            else:
                pid = str(rng.choice(non_trap_prod_ids))
                qty = int(rng.choice([1, 2, 3], p=[0.65, 0.25, 0.10]))

            price = list_prices[pid]
            gross_line = round(qty * price, 2)

            # Line-level discount
            if is_camp04_trap:
                item_disc = round(gross_line * float(rng.uniform(0.12, 0.18)), 2)
            elif pid in TRAP_PRODUCT_IDS:
                item_disc = round(gross_line * float(rng.uniform(0.12, 0.18)), 2)
            elif camp_id and camp_meta[camp_id]["type"] == "BOGO" and qty >= 2:
                item_disc = round(price * 0.40, 2)
            elif rng.random() < 0.35:
                item_disc = round(gross_line * float(rng.uniform(0.03, 0.08)), 2)
            else:
                item_disc = 0.0

            order_gross += gross_line
            order_items_local.append(
                {
                    "order_item_id": iid,
                    "order_id": oid,
                    "product_id": pid,
                    "quantity": qty,
                    "unit_list_price": round(price, 2),
                    "item_discount_amount": item_disc,
                    "_gross": gross_line,
                }
            )

        # Order-level discount
        if is_camp04_trap:
            # Heavy 35-40% coupon stacked on top of item discount
            meta = camp_meta[TRAP_CAMPAIGN_ID]
            raw_disc = order_gross * (meta["value"] / 100.0)
            order_disc = round(min(raw_disc, meta["cap"]), 2)
        elif camp_id:
            meta = camp_meta[camp_id]
            if meta["type"] == "Percentage":
                raw_disc = order_gross * (meta["value"] / 100.0)
                order_disc = round(min(raw_disc, meta["cap"]), 2)
            elif meta["type"] == "Flat":
                order_disc = round(min(meta["value"], order_gross * 0.20, meta["cap"]), 2)
            else:  # BOGO
                order_disc = round(min(order_gross * 0.12, meta["cap"]), 2)
        else:
            order_disc = round(order_gross * 0.05, 2) if rng.random() < 0.15 else 0.0

        # Ensure total discount leaves Net Billed > 0 on base orders
        total_item_disc = sum(it["item_discount_amount"] for it in order_items_local)
        if total_item_disc + order_disc >= order_gross * 0.85:
            order_disc = round(max(0.0, order_gross * 0.40 - total_item_disc), 2)

        # Shipping charged to customer
        if is_camp04_trap or is_prod_trap:
            shipping_charged = 0.0  # Free shipping promo worsens margin
        else:
            shipping_charged = 0.0 if order_gross >= 1500 else float(rng.choice([49.0, 79.0, 99.0]))

        # Determine order & delivery statuses
        if 65 <= idx < 80:
            # Pool E: Refund overflow (needs Completed order + Delivered)
            order_status = "Completed"
            delivery_status = "Delivered"
        elif 80 <= idx < 105:
            # Pool F1: Status conflict (Completed vs RTO/Failed)
            order_status = "Completed"
            delivery_status = "RTO" if idx % 2 == 0 else "Failed"
        elif 105 <= idx < 120:
            # Pool F2: Status conflict (Cancelled vs Delivered)
            order_status = "Cancelled"
            delivery_status = "Delivered"
        elif idx < 65:
            # Pools A, B, D: clean Completed + Delivered so they don't mix with status conflicts
            order_status = "Completed"
            delivery_status = "Delivered"
        elif is_camp04_trap:
            roll = rng.random()
            if roll < 0.54:
                order_status = "Completed"
                delivery_status = "Delivered"
            elif roll < 0.84:
                order_status = "Returned"
                delivery_status = "Returned"
            else:
                order_status = "Returned"
                delivery_status = "RTO"
        elif is_prod_trap:
            roll = rng.random()
            if roll < 0.50:
                order_status = "Completed"
                delivery_status = "Delivered"
            elif roll < 0.85:
                order_status = "Returned"
                delivery_status = "Returned"
            else:
                order_status = "Returned"
                delivery_status = "RTO"
        else:
            seg = cust_segment[cid]
            rto_bias = 0.03 if seg == "VIP" else (0.10 if seg == "At-Risk" else 0.06)
            roll = rng.random()
            if roll < 0.86 - rto_bias:
                order_status = "Completed"
                delivery_status = "Delivered"
            elif roll < 0.905:
                order_status = "Returned"
                delivery_status = "Returned"
            elif roll < 0.945:
                order_status = "Cancelled"
                delivery_status = "Failed"
            elif roll < 0.975:
                order_status = "Pending"
                delivery_status = "In Transit"
            else:
                order_status = "Returned"
                delivery_status = "RTO"

        # Compute pro-rated Net Billed Sales per item (for accurate refund amounts)
        for it in order_items_local:
            alloc_disc = (it["_gross"] / order_gross) * order_disc if order_gross > 0 else 0.0
            it["_net_billed"] = max(0.01, it["_gross"] - it["item_discount_amount"] - alloc_disc)
        order_net_billed = sum(it["_net_billed"] for it in order_items_local)

        # Logistics costs
        if is_camp04_trap:
            fwd_cost = round(float(rng.uniform(180.0, 320.0)), 2)
            rev_cost = round(float(rng.uniform(220.0, 380.0)), 2) if delivery_status in ("Returned", "RTO") else 0.0
        elif is_prod_trap:
            fwd_cost = round(float(rng.uniform(260.0, 380.0)), 2)
            rev_cost = round(float(rng.uniform(320.0, 460.0)), 2) if delivery_status in ("Returned", "RTO") else 0.0
        else:
            fwd_cost = round(float(rng.uniform(55.0, 125.0)), 2)
            if delivery_status == "Returned":
                rev_cost = round(float(rng.uniform(65.0, 140.0)), 2)
            elif delivery_status == "RTO":
                rev_cost = round(float(rng.uniform(50.0, 110.0)), 2)
            else:
                rev_cost = 0.0

        if delivery_status in ("Delivered", "Returned"):
            del_date = min(AS_OF_DATE, odate + timedelta(days=int(rng.integers(2, 8))))
            del_date_str = del_date.strftime("%Y-%m-%d")
        else:
            del_date_str = ""

        orders_rows.append(
            {
                "order_id": oid,
                "customer_id": cid,
                "order_date": order_dt_str,
                "campaign_id": camp_id,
                "order_discount_amount": order_disc,
                "shipping_charged": shipping_charged,
                "order_status": order_status,
            }
        )

        for it in order_items_local:
            items_rows.append(
                {
                    "order_item_id": it["order_item_id"],
                    "order_id": it["order_id"],
                    "product_id": it["product_id"],
                    "quantity": it["quantity"],
                    "unit_list_price": it["unit_list_price"],
                    "item_discount_amount": it["item_discount_amount"],
                }
            )

        delivery_rows.append(
            {
                "delivery_id": f"DEL-{del_seq}",
                "order_id": oid,
                "delivery_status": delivery_status,
                "forward_shipping_cost": fwd_cost,
                "reverse_shipping_cost": rev_cost,
                "delivered_date": del_date_str,
            }
        )
        del_seq += 1

        # Generate refunds
        if 65 <= idx < 80:
            # Pool E: Intentional ERR_REFUND_OVERFLOW (15 records)
            ref_date = min(date(2026, 11, 29), odate + timedelta(days=int(rng.integers(4, 15))))
            overflow_amt = round(order_net_billed * float(rng.uniform(1.20, 1.45)) + 150.0, 2)
            refund_rows.append(
                {
                    "refund_id": f"REF-{ref_seq}",
                    "order_id": oid,
                    "order_item_id": "",
                    "refund_date": ref_date.strftime("%Y-%m-%d"),
                    "refund_amount": overflow_amt,
                    "refund_type": "Full",
                    "refund_reason": str(
                        rng.choice(["Defective Item", "Wrong Product Sent", "Billing Discrepancy"])
                    ),
                }
            )
            ref_seq += 1
        elif idx >= 120 and order_status == "Returned" and delivery_status == "Returned":
            ref_date = min(date(2026, 11, 29), odate + timedelta(days=int(rng.integers(5, 20))))
            if rng.random() < 0.65:
                # Order-level Full refund
                refund_rows.append(
                    {
                        "refund_id": f"REF-{ref_seq}",
                        "order_id": oid,
                        "order_item_id": "",
                        "refund_date": ref_date.strftime("%Y-%m-%d"),
                        "refund_amount": round(order_net_billed, 2),
                        "refund_type": "Full",
                        "refund_reason": str(
                            rng.choice(
                                [
                                    "Size/Fit Issue",
                                    "Damaged in Transit",
                                    "Quality Not as Expected",
                                    "Changed Mind",
                                ]
                            )
                        ),
                    }
                )
            else:
                # Item-level Partial or Full refund
                target_item = order_items_local[0]
                is_partial = rng.random() < 0.55
                amt = (
                    round(target_item["_net_billed"] * float(rng.uniform(0.35, 0.75)), 2)
                    if is_partial
                    else round(target_item["_net_billed"], 2)
                )
                refund_rows.append(
                    {
                        "refund_id": f"REF-{ref_seq}",
                        "order_id": oid,
                        "order_item_id": target_item["order_item_id"],
                        "refund_date": ref_date.strftime("%Y-%m-%d"),
                        "refund_amount": max(1.0, amt),
                        "refund_type": "Partial" if is_partial else "Full",
                        "refund_reason": str(
                            rng.choice(
                                [
                                    "Missing Accessory",
                                    "Minor Cosmetic Damage",
                                    "Partial Return",
                                    "Late Delivery Compensation",
                                ]
                            )
                        ),
                    }
                )
            ref_seq += 1
        elif idx >= 120 and order_status == "Completed" and delivery_status == "Delivered":
            # Occasional partial refund on completed orders (~3.5%, higher on trap products)
            has_trap_item = any(it["product_id"] in TRAP_PRODUCT_IDS for it in order_items_local)
            p_partial = 0.22 if (is_camp04_trap or has_trap_item) else 0.035
            if rng.random() < p_partial:
                ref_date = min(date(2026, 11, 29), odate + timedelta(days=int(rng.integers(3, 18))))
                target_item = order_items_local[0]
                amt = round(target_item["_net_billed"] * float(rng.uniform(0.25, 0.60)), 2)
                refund_rows.append(
                    {
                        "refund_id": f"REF-{ref_seq}",
                        "order_id": oid,
                        "order_item_id": target_item["order_item_id"] if rng.random() < 0.7 else "",
                        "refund_date": ref_date.strftime("%Y-%m-%d"),
                        "refund_amount": max(1.0, amt),
                        "refund_type": "Partial",
                        "refund_reason": str(
                            rng.choice(
                                [
                                    "Price Match Adjustment",
                                    "Partial Damage Allowance",
                                    "Late Delivery Credit",
                                    "Packaging Damaged",
                                ]
                            )
                        ),
                    }
                )
                ref_seq += 1

    # -------------------------------------------------------------------------
    # Inject Data-Quality Anomalies (Section 3 of PLAN.md)
    # -------------------------------------------------------------------------

    # 1. ERR_DUPLICATE_EXACT: 25 exact duplicate rows (10 in orders.csv, 15 in order_items.csv)
    exact_dup_orders = [dict(orders_rows[i]) for i in range(0, 10)]
    orders_rows.extend(exact_dup_orders)

    # Pick 15 items belonging to orders 10..24
    pool_b_items = [
        dict(row)
        for row in items_rows
        if row["order_id"] in {f"ORD-{10001 + i}" for i in range(10, 25)}
    ][:15]
    assert len(pool_b_items) == 15
    items_rows.extend(pool_b_items)

    # 2. ERR_DUPLICATE_KEY: 20 duplicate order_id records with differing timestamps/amounts (indices 25..44)
    for i in range(25, 45):
        orig = orders_rows[i]
        orig_dt = datetime.strptime(orig["order_date"], "%Y-%m-%d %H:%M:%S")
        newer_dt = orig_dt + timedelta(minutes=int(rng.integers(15, 180)))
        dup_key_row = dict(orig)
        dup_key_row["order_date"] = newer_dt.strftime("%Y-%m-%d %H:%M:%S")
        dup_key_row["order_discount_amount"] = round(float(orig["order_discount_amount"]) + 25.0, 2)
        orders_rows.append(dup_key_row)

    # 3. ERR_ORPHAN_FK: 15 orphan foreign keys
    # 3a. 5 invalid customer_id in orders.csv
    for k in range(5):
        orders_rows.append(
            {
                "order_id": f"ORD-{90001 + k}",
                "customer_id": f"CUST-99{k + 1}",
                "order_date": "2025-07-15 14:22:10",
                "campaign_id": "",
                "order_discount_amount": 0.0,
                "shipping_charged": 49.0,
                "order_status": "Completed",
            }
        )
        # Add a matching item for those orphan orders so order exists
        items_rows.append(
            {
                "order_item_id": f"ITM-{item_seq}",
                "order_id": f"ORD-{90001 + k}",
                "product_id": "PROD-115",
                "quantity": 1,
                "unit_list_price": list_prices["PROD-115"],
                "item_discount_amount": 0.0,
            }
        )
        item_seq += 1
        delivery_rows.append(
            {
                "delivery_id": f"DEL-{del_seq}",
                "order_id": f"ORD-{90001 + k}",
                "delivery_status": "Delivered",
                "forward_shipping_cost": 75.0,
                "reverse_shipping_cost": 0.0,
                "delivered_date": "2025-07-19",
            }
        )
        del_seq += 1

    # 3b. 5 invalid product_id in order_items.csv
    for k in range(5):
        items_rows.append(
            {
                "order_item_id": f"ITM-{item_seq}",
                "order_id": f"ORD-{10001 + 120 + k}",
                "product_id": f"PROD-99{k + 1}",
                "quantity": 1,
                "unit_list_price": 999.0,
                "item_discount_amount": 0.0,
            }
        )
        item_seq += 1

    # 3c. 5 invalid order_id in order_items.csv
    for k in range(5):
        items_rows.append(
            {
                "order_item_id": f"ITM-{item_seq}",
                "order_id": f"ORD-9999{k + 1}",
                "product_id": "PROD-105",
                "quantity": 1,
                "unit_list_price": list_prices["PROD-105"],
                "item_discount_amount": 0.0,
            }
        )
        item_seq += 1

    # 4. ERR_INVALID_VALUE: 20 invalid values across orders 45..64 (mutate their first item)
    invalid_order_ids = {f"ORD-{10001 + i}": i for i in range(45, 65)}
    mutated_orders: set[str] = set()
    for row in items_rows:
        oid = row["order_id"]
        if oid in invalid_order_ids and oid not in mutated_orders:
            pos = invalid_order_ids[oid] - 45  # 0..19
            if pos < 7:
                row["quantity"] = 0 if pos % 2 == 0 else -1
            elif pos < 14:
                row["unit_list_price"] = 0.0 if pos % 2 == 0 else -250.0
            else:
                row["item_discount_amount"] = -round(50.0 + (pos - 14) * 25.0, 2)
            mutated_orders.add(oid)
    assert len(mutated_orders) == 20

    # Convert to DataFrames
    orders_df = pd.DataFrame(orders_rows)
    items_df = pd.DataFrame(items_rows)
    refunds_df = pd.DataFrame(refund_rows)
    deliveries_df = pd.DataFrame(delivery_rows)

    # Save all 7 CSVs
    customers_df.to_csv(RAW_DIR / "customer_profiles.csv", index=False)
    products_df.to_csv(RAW_DIR / "product_costs.csv", index=False)
    campaigns_df.to_csv(RAW_DIR / "discount_campaigns.csv", index=False)
    orders_df.to_csv(RAW_DIR / "orders.csv", index=False)
    items_df.to_csv(RAW_DIR / "order_items.csv", index=False)
    refunds_df.to_csv(RAW_DIR / "refunds.csv", index=False)
    deliveries_df.to_csv(RAW_DIR / "delivery_records.csv", index=False)

    print_verification_summary(
        customers_df, products_df, campaigns_df, orders_df, items_df, refunds_df, deliveries_df
    )


def print_verification_summary(
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    campaigns_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    items_df: pd.DataFrame,
    refunds_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
) -> None:
    print("=" * 72)
    print("SYNTHETIC DATA GENERATION SUMMARY (backend/data/raw/)")
    print("=" * 72)
    for name, df in [
        ("customer_profiles.csv", customers_df),
        ("product_costs.csv", products_df),
        ("discount_campaigns.csv", campaigns_df),
        ("orders.csv", orders_df),
        ("order_items.csv", items_df),
        ("refunds.csv", refunds_df),
        ("delivery_records.csv", deliveries_df),
    ]:
        print(f"  {name:<26} rows={len(df):>6,}  cols={list(df.columns)}")

    # Check injected anomalies
    dup_exact_orders = int(orders_df.duplicated(keep="first").sum())
    dup_exact_items = int(items_df.duplicated(keep="first").sum())

    orders_dedup = orders_df.drop_duplicates(keep="first")
    dup_key_orders = int(orders_dedup["order_id"].duplicated(keep=False).sum() // 2)

    valid_cust = set(customers_df["customer_id"])
    valid_prod = set(products_df["product_id"])
    valid_ord = set(orders_dedup["order_id"])

    orphan_cust = int((~orders_dedup["customer_id"].isin(valid_cust)).sum())
    items_dedup = items_df.drop_duplicates(keep="first")
    orphan_prod = int((~items_dedup["product_id"].isin(valid_prod)).sum())
    orphan_ord = int((~items_dedup["order_id"].isin(valid_ord)).sum())

    invalid_vals = int(
        (
            (items_dedup["quantity"] <= 0)
            | (items_dedup["unit_list_price"] <= 0)
            | (items_dedup["item_discount_amount"] < 0)
        ).sum()
    )

    # Status conflicts
    ord_latest = (
        orders_dedup.sort_values("order_date")
        .drop_duplicates(subset=["order_id"], keep="last")
    )
    merged_del = ord_latest.merge(deliveries_df, on="order_id", how="inner")
    conflict_completed_rto = int(
        (
            (merged_del["order_status"] == "Completed")
            & (merged_del["delivery_status"].isin(["RTO", "Failed"]))
        ).sum()
    )
    conflict_cancelled_deliv = int(
        (
            (merged_del["order_status"] == "Cancelled")
            & (merged_del["delivery_status"] == "Delivered")
        ).sum()
    )

    # Quick financial reconciliation preview (clean rows) to verify leakage traps
    clean_orders = ord_latest[ord_latest["customer_id"].isin(valid_cust)].copy()
    clean_items = items_dedup[
        items_dedup["order_id"].isin(clean_orders["order_id"])
        & items_dedup["product_id"].isin(valid_prod)
        & (items_dedup["quantity"] > 0)
        & (items_dedup["unit_list_price"] > 0)
        & (items_dedup["item_discount_amount"] >= 0)
    ].copy()

    clean_items = clean_items.merge(
        clean_orders[["order_id", "campaign_id", "order_discount_amount", "shipping_charged", "order_status"]],
        on="order_id",
        how="left",
    )
    clean_items["gross_item_sales"] = clean_items["quantity"] * clean_items["unit_list_price"]
    ord_gross = clean_items.groupby("order_id")["gross_item_sales"].transform("sum")
    clean_items["alloc_order_disc"] = np.where(
        ord_gross > 0, (clean_items["gross_item_sales"] / ord_gross) * clean_items["order_discount_amount"], 0.0
    )
    clean_items["net_billed_sales"] = (
        clean_items["gross_item_sales"] - clean_items["item_discount_amount"] - clean_items["alloc_order_disc"]
    )

    # Refund overflow check
    ord_billed = clean_items.groupby("order_id")["net_billed_sales"].sum().rename("order_net_billed")
    ord_ref_sum = refunds_df.groupby("order_id")["refund_amount"].sum().rename("order_refund_sum")
    ref_check = pd.concat([ord_billed, ord_ref_sum], axis=1).dropna()
    refund_overflow_count = int((ref_check["order_refund_sum"] > ref_check["order_net_billed"] + 0.01).sum())

    print("\nINJECTED ANOMALY COUNTS:")
    print(f"  ERR_DUPLICATE_EXACT : {dup_exact_orders + dup_exact_items} (orders={dup_exact_orders}, items={dup_exact_items})")
    print(f"  ERR_DUPLICATE_KEY   : {dup_key_orders} duplicate order_id pairs in orders.csv")
    print(f"  ERR_ORPHAN_FK       : {orphan_cust + orphan_prod + orphan_ord} (cust={orphan_cust}, prod={orphan_prod}, ord={orphan_ord})")
    print(f"  ERR_INVALID_VALUE   : {invalid_vals} in order_items.csv")
    print(f"  ERR_REFUND_OVERFLOW : {refund_overflow_count} orders in refunds.csv")
    print(f"  ERR_STATUS_CONFLICT : {conflict_completed_rto + conflict_cancelled_deliv} (Completed+RTO/Failed={conflict_completed_rto}, Cancelled+Delivered={conflict_cancelled_deliv})")

    # Reconcile Net Sales, Adjusted COGS, Logistics, Estimated Contribution per Section 4
    clean_items = clean_items.merge(
        deliveries_df[["order_id", "delivery_status", "forward_shipping_cost", "reverse_shipping_cost"]],
        on="order_id",
        how="left",
    )
    ref_by_order = refunds_df.groupby("order_id").agg(
        total_ref=("refund_amount", "sum"),
        has_full=("refund_type", lambda s: (s == "Full").any()),
        has_partial=("refund_type", lambda s: (s == "Partial").any()),
    )
    clean_items = clean_items.merge(ref_by_order, on="order_id", how="left")
    clean_items["total_ref"] = clean_items["total_ref"].fillna(0.0)
    clean_items["has_full"] = clean_items["has_full"].fillna(False)
    clean_items["has_partial"] = clean_items["has_partial"].fillna(False)

    # Reconciled status
    cond_rto = clean_items["delivery_status"].isin(["RTO", "Failed"]) & (~(clean_items["order_status"] == "Cancelled"))
    cond_cancel = (clean_items["order_status"] == "Cancelled") & (~(clean_items["delivery_status"] == "Delivered"))
    cond_full_ref = clean_items["has_full"]
    reconciled = np.where(
        cond_rto,
        "RTO_Failed",
        np.where(
            cond_full_ref,
            "Refunded",
            np.where(cond_cancel, "Cancelled", np.where(clean_items["has_partial"], "Partially_Refunded", clean_items["order_status"])),
        ),
    )
    clean_items["reconciled_status"] = reconciled

    # Item-level refund allocation (simplified check matching Section 4 #5)
    has_item_id = refunds_df["order_item_id"].notna() & (refunds_df["order_item_id"] != "")
    item_ref_direct = refunds_df[has_item_id].groupby("order_item_id")["refund_amount"].sum()
    ord_ref_pool = refunds_df[~has_item_id].groupby("order_id")["refund_amount"].sum()
    clean_items["direct_ref"] = clean_items["order_item_id"].map(item_ref_direct).fillna(0.0)
    ord_billed_series = clean_items.groupby("order_id")["net_billed_sales"].transform("sum")
    clean_items["pool_ref"] = (
        clean_items["order_id"].map(ord_ref_pool).fillna(0.0)
        * np.where(ord_billed_series > 0, clean_items["net_billed_sales"] / ord_billed_series, 0.0)
    )
    clean_items["alloc_refund"] = np.minimum(clean_items["net_billed_sales"], clean_items["direct_ref"] + clean_items["pool_ref"])

    clean_items["net_sales"] = np.where(
        clean_items["reconciled_status"].isin(["Cancelled", "RTO_Failed"]),
        0.0,
        clean_items["net_billed_sales"] - clean_items["alloc_refund"],
    )
    clean_items = clean_items.merge(products_df[["product_id", "unit_cogs"]], on="product_id", how="left")
    clean_items["adj_cogs"] = np.where(
        clean_items["reconciled_status"].isin(["Cancelled", "RTO_Failed", "Refunded"]),
        0.0,
        clean_items["quantity"] * clean_items["unit_cogs"],
    )
    order_net_logistics = (
        clean_items["forward_shipping_cost"] + clean_items["reverse_shipping_cost"] - clean_items["shipping_charged"]
    )
    item_share = np.where(ord_billed_series > 0, clean_items["net_billed_sales"] / ord_billed_series, 0.0)
    clean_items["alloc_logistics"] = order_net_logistics * item_share
    clean_items["est_contribution"] = clean_items["net_sales"] - clean_items["adj_cogs"] - clean_items["alloc_logistics"]

    # Campaign trap check
    camp_grp = (
        clean_items[clean_items["campaign_id"].notna() & (clean_items["campaign_id"] != "")]
        .groupby("campaign_id")
        .agg(net_sales=("net_sales", "sum"), est_contrib=("est_contribution", "sum"))
    )
    camp_grp["margin_pct"] = (camp_grp["est_contrib"] / camp_grp["net_sales"]) * 100.0
    med_camp_sales = camp_grp["net_sales"].median()
    print(f"\nCAMPAIGN LEAKAGE CHECK (Median Net Sales = INR {med_camp_sales:,.2f}):")
    for cid_idx, r in camp_grp.sort_values("net_sales", ascending=False).iterrows():
        flag = "TRAP" if (r["net_sales"] > med_camp_sales and r["margin_pct"] < 10.0) else "OK"
        print(f"  {cid_idx}: NetSales=INR {r['net_sales']:>12,.2f}  Contrib=INR {r['est_contrib']:>11,.2f}  Margin={r['margin_pct']:>6.2f}%  [{flag}]")

    # Product trap check
    prod_grp = (
        clean_items.groupby("product_id")
        .agg(net_sales=("net_sales", "sum"), est_contrib=("est_contribution", "sum"))
    )
    prod_grp["margin_pct"] = np.where(prod_grp["net_sales"] > 0, (prod_grp["est_contrib"] / prod_grp["net_sales"]) * 100.0, 0.0)
    med_prod_sales = prod_grp["net_sales"].median()
    traps = prod_grp[(prod_grp["net_sales"] > med_prod_sales) & (prod_grp["margin_pct"] < 10.0)]
    print(f"\nPRODUCT LEAKAGE CHECK (Median Net Sales = INR {med_prod_sales:,.2f}):")
    print(f"  Flagged High-Sales / Low-Contribution products ({len(traps)}):")
    for pid_idx, r in traps.iterrows():
        print(f"  {pid_idx}: NetSales=INR {r['net_sales']:>12,.2f}  Contrib=INR {r['est_contrib']:>11,.2f}  Margin={r['margin_pct']:>6.2f}%")
    print("=" * 72)


if __name__ == "__main__":
    main()
