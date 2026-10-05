"""
E-Commerce Sales Analytics - Data Generator
Generates synthetic CSV and Parquet datasets for analysis with DuckDB (2024 up to current month).
"""

import csv
import os
import random
from collections import defaultdict
from datetime import datetime, timedelta

random.seed(42)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

NOW = datetime.now()
CURRENT_YEAR = NOW.year
CURRENT_MONTH = NOW.month
CURRENT_DATE_STR = str(NOW.date())

CATEGORIES = ["Electronics", "Clothing", "Books", "Home & Garden", "Sports", "Beauty", "Toys"]
REGIONS    = ["North", "South", "East", "West", "Central"]
PAYMENT    = ["Credit Card", "Debit Card", "UPI", "Net Banking", "Wallet"]
STATUS     = ["Delivered", "Returned", "Cancelled", "Pending"]
STATUS_W   = [0.70, 0.12, 0.10, 0.08]

PRODUCTS = {
    "Electronics":  [("Laptop", 45000, 80000), ("Smartphone", 10000, 60000), ("Headphones", 1500, 8000), ("Tablet", 15000, 40000), ("Smartwatch", 5000, 20000)],
    "Clothing":     [("T-Shirt", 400, 1200), ("Jeans", 800, 3000), ("Dress", 600, 4000), ("Jacket", 1500, 8000), ("Shoes", 800, 5000)],
    "Books":        [("Fiction Novel", 200, 600), ("Textbook", 400, 1500), ("Self-Help", 300, 700), ("Biography", 250, 600), ("Comic Book", 150, 400)],
    "Home & Garden":[("Sofa", 8000, 30000), ("Dining Table", 5000, 20000), ("Garden Tools", 500, 3000), ("Curtains", 1000, 5000), ("Wall Art", 500, 4000)],
    "Sports":       [("Cricket Bat", 1000, 5000), ("Football", 500, 2000), ("Yoga Mat", 400, 1500), ("Dumbbells", 1000, 8000), ("Running Shoes", 1200, 6000)],
    "Beauty":       [("Moisturizer", 300, 2000), ("Lipstick", 200, 1200), ("Perfume", 500, 5000), ("Shampoo", 200, 1000), ("Sunscreen", 300, 1500)],
    "Toys":         [("Board Game", 400, 2000), ("Action Figure", 300, 1500), ("Puzzle", 200, 1000), ("LEGO Set", 800, 5000), ("Remote Car", 500, 3000)],
}

CUSTOMERS = [(f"CUST{i:04d}", f"Customer_{i}", f"customer{i}@email.com") for i in range(1, 1001)]


def rand_date(start="2024-01-01", end=None):
    if end is None:
        end = CURRENT_DATE_STR
    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d")
    return s + timedelta(days=random.randint(0, (e - s).days))


def generate_customers():
    path = os.path.join(DATA_DIR, "customers.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "customer_name", "email", "region", "signup_date", "loyalty_tier"])
        for cid, name, email in CUSTOMERS:
            signup = rand_date("2020-01-01", "2025-12-31")
            tier   = random.choice(["Bronze", "Silver", "Gold", "Platinum"])
            region = random.choice(REGIONS)
            w.writerow([cid, name, email, region, signup.date(), tier])
    print(f"  customers.csv  ({len(CUSTOMERS):,} rows)")


def generate_products():
    rows = []
    pid  = 1
    for cat, items in PRODUCTS.items():
        for name, lo, hi in items:
            for variant in range(1, 4):
                cost  = round(random.uniform(lo * 0.4, lo * 0.6), 2)
                price = round(random.uniform(lo, hi), 2)
                rows.append([f"PROD{pid:04d}", f"{name} v{variant}", cat, price, cost, random.randint(50, 800)])
                pid += 1
    path = os.path.join(DATA_DIR, "products.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "product_name", "category", "price", "cost", "stock_quantity"])
        w.writerows(rows)
    print(f"  products.csv  ({len(rows):,} rows)")
    return rows


def generate_orders(products):
    NUM_ORDERS = 17000
    prod_ids   = [r[0] for r in products]
    prod_price = {r[0]: r[3] for r in products}
    prod_cat   = {r[0]: r[2] for r in products}
    
    monthly_cat_actuals = defaultdict(lambda: {"revenue": 0.0, "units": 0})
    order_rows = []

    path = os.path.join(DATA_DIR, "orders.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "customer_id", "product_id", "order_date", "quantity", "unit_price", "discount_pct", "payment_method", "status"])
        for i in range(1, NUM_ORDERS + 1):
            oid     = f"ORD{i:05d}"
            cust    = random.choice(CUSTOMERS)[0]
            pid     = random.choice(prod_ids)
            odate   = rand_date("2024-01-01", CURRENT_DATE_STR)
            qty     = random.randint(1, 5)
            price   = prod_price[pid]
            disc    = random.choice([0, 5, 10, 15, 20, 25])
            payment = random.choice(PAYMENT)
            status  = random.choices(STATUS, weights=STATUS_W)[0]
            row     = [oid, cust, pid, str(odate.date()), qty, price, disc, payment, status]
            w.writerow(row)
            order_rows.append(row)

            if status == "Delivered":
                mo_key = odate.strftime("%Y-%m")
                cat = prod_cat[pid]
                net_rev = price * qty * (1 - disc / 100.0)
                monthly_cat_actuals[(mo_key, cat)]["revenue"] += net_rev
                monthly_cat_actuals[(mo_key, cat)]["units"] += qty

    print(f"  orders.csv  ({NUM_ORDERS:,} rows from 2024-01-01 up to {CURRENT_DATE_STR})")
    return order_rows, monthly_cat_actuals


def generate_returns(order_rows):
    REASONS = ["Defective", "Wrong Item", "Changed Mind", "Damaged in Transit", "Not as Described"]
    
    candidates = [r for r in order_rows if r[8] in ("Returned", "Cancelled")]
    if len(candidates) < 1000:
        candidates = order_rows[:2500]

    path = os.path.join(DATA_DIR, "returns.csv")
    ret_count = 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["return_id", "order_id", "return_date", "reason", "refund_amount"])
        for r in candidates:
            ret_count += 1
            oid = r[0]
            odate_str = r[3]
            odate = datetime.strptime(odate_str, "%Y-%m-%d")
            rdate = odate + timedelta(days=random.randint(2, 14))
            # Keep within current date
            if rdate > NOW:
                rdate = NOW
            reason = random.choice(REASONS)
            price = float(r[5])
            qty = int(r[4])
            disc = float(r[6])
            refund = round(price * qty * (1 - disc / 100.0), 2)
            w.writerow([f"RET{ret_count:04d}", oid, str(rdate.date()), reason, refund])

    print(f"  returns.csv  ({ret_count:,} rows)")


def generate_monthly_targets(monthly_cat_actuals):
    """
    Generates targets from 2024-01 up to the current month (e.g. 2026-10).
    Targets are calibrated based on actual category volumes with realistic business variance
    (85% to 115% achievement rate), so target and actual bars are proportionate.
    """
    months = []
    for y in [2024, 2025, 2026]:
        max_m = CURRENT_MONTH if y == CURRENT_YEAR else 12
        for m in range(1, max_m + 1):
            months.append(f"{y}-{m:02d}")
    
    BASELINES = {
        "Electronics":   3500000.0,
        "Home & Garden":  750000.0,
        "Clothing":       320000.0,
        "Sports":         280000.0,
        "Beauty":         160000.0,
        "Toys":           140000.0,
        "Books":           50000.0,
    }

    rows = []
    for mo in months:
        for cat in CATEGORIES:
            actual = monthly_cat_actuals.get((mo, cat), {"revenue": 0.0, "units": 0})
            act_rev = actual["revenue"]
            act_units = actual["units"]

            if act_rev > 0:
                factor = random.uniform(0.88, 1.14)
                sales_tgt = round(act_rev * factor, 2)
                units_tgt = max(10, int(act_units * random.uniform(0.90, 1.12)))
            else:
                sales_tgt = round(BASELINES[cat] * random.uniform(0.88, 1.14), 2)
                units_tgt = random.randint(150, 450)

            rows.append([mo, cat, sales_tgt, units_tgt])

    # Save to Parquet
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        table = pa.table({
            "month":        [r[0] for r in rows],
            "category":     [r[1] for r in rows],
            "sales_target": [r[2] for r in rows],
            "units_target": [r[3] for r in rows],
        })
        path_pq = os.path.join(DATA_DIR, "monthly_targets.parquet")
        pq.write_table(table, path_pq)
        print(f"  monthly_targets.parquet  ({len(rows):,} rows across {len(months)} months [2024-01 to {months[-1]}])")
    except ImportError:
        pass

    # Save to CSV as well
    path_csv = os.path.join(DATA_DIR, "monthly_targets.csv")
    with open(path_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["month", "category", "sales_target", "units_target"])
        w.writerows(rows)
    print(f"  monthly_targets.csv  ({len(rows):,} rows across {len(months)} months [2024-01 to {months[-1]}])")


if __name__ == "__main__":
    print("\n=======================================================")
    print(f"  Generating E-Commerce Datasets (2024-01 to {CURRENT_DATE_STR})")
    print("=======================================================\n")
    generate_customers()
    prods = generate_products()
    orders, actuals = generate_orders(prods)
    generate_returns(orders)
    generate_monthly_targets(actuals)
    print("\n[SUCCESS] All datasets generated up to current month in ./data/\n")
