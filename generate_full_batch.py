"""
Full Multi-Table Incremental Batch Generator
============================================
Generates brand-new data across ALL 5 tables without overwriting anything:
  1. customers        (+50 new customers)
  2. products         (+10 new products)
  3. orders           (+1,000 new orders referencing old + new customers/products)
  4. returns          (+120 new returns referencing new orders)
  5. monthly_targets  (+7 category targets for the next chronological month)

Saves immutable Parquet batch files into landing zones:
  data/<table_name>_batches/batch_<timestamp>.parquet
"""

import os
import random
from datetime import datetime
import pyarrow as pa
import pyarrow.parquet as pq
import duckdb

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
DB_PATH = os.path.join(BASE, "ecommerce.duckdb")

CATEGORIES = ["Electronics", "Clothing", "Books", "Home & Garden", "Sports", "Beauty", "Toys"]
REGIONS    = ["North", "South", "East", "West", "Central"]
TIERS      = ["Bronze", "Silver", "Gold", "Platinum"]
PAYMENT    = ["Credit Card", "Debit Card", "UPI", "Net Banking", "Wallet"]
STATUS     = ["Delivered", "Returned", "Cancelled", "Pending"]
STATUS_W   = [0.70, 0.12, 0.10, 0.08]
REASONS    = ["Defective", "Wrong Item", "Changed Mind", "Damaged in Transit", "Not as Described"]

now = datetime.now()
ts  = now.strftime("%Y%m%d_%H%M%S")

print(f"\n=======================================================")
print(f"  Generating Full Multi-Table Batch [{ts}]")
print(f"=======================================================")

# Use in-memory DuckDB to safely read IDs without getting locked out
mem = duckdb.connect()

def get_max_and_list(folder_batch, base_csv, col_id):
    # Combines base file + any existing batch parquet files
    query = f"""
    SELECT DISTINCT {col_id} FROM (
        SELECT {col_id} FROM '{base_csv.replace(chr(92), "/")}'
    """
    if os.path.exists(folder_batch) and any(f.endswith('.parquet') for f in os.listdir(folder_batch)):
        query += f" UNION ALL SELECT {col_id} FROM '{folder_batch.replace(chr(92), "/")}/*.parquet'"
    query += ") WHERE " + col_id + " IS NOT NULL"
    
    rows = [r[0] for r in mem.execute(query).fetchall()]
    return rows

# 1. Customers
cust_batches = os.path.join(DATA_DIR, "customers_batches")
base_cust = os.path.join(DATA_DIR, "customers.csv")
all_existing_cids = get_max_and_list(cust_batches, base_cust, "customer_id")
last_cid_num = max([int(c.replace("CUST","")) for c in all_existing_cids if c.startswith("CUST")] or [0])

# 2. Products
prod_batches = os.path.join(DATA_DIR, "products_batches")
base_prod = os.path.join(DATA_DIR, "products.csv")
all_existing_pids = get_max_and_list(prod_batches, base_prod, "product_id")
last_pid_num = max([int(p.replace("PROD","")) for p in all_existing_pids if p.startswith("PROD")] or [0])

# 3. Orders
ord_batches = os.path.join(DATA_DIR, "orders_batches")
base_ord = os.path.join(DATA_DIR, "orders.csv")
all_existing_oids = get_max_and_list(ord_batches, base_ord, "order_id")
last_oid_num = max([int(o.replace("ORD","")) for o in all_existing_oids if o.startswith("ORD")] or [0])

# 4. Returns
ret_batches = os.path.join(DATA_DIR, "returns_batches")
base_ret = os.path.join(DATA_DIR, "returns.csv")
all_existing_rids = get_max_and_list(ret_batches, base_ret, "return_id")
last_rid_num = max([int(r.replace("RET","")) for r in all_existing_rids if r.startswith("RET")] or [0])

# 5. Month (Aligned with batch timestamp)
target_month_str = now.strftime("%Y-%m")

# ── 1. Create New Customers ───────────────────────────────────────────────────
NUM_NEW_CUST = 50
new_cids, new_cnames, new_emails, new_regions, new_dates, new_tiers = [], [], [], [], [], []
for i in range(1, NUM_NEW_CUST + 1):
    cid = f"CUST{last_cid_num + i:04d}"
    new_cids.append(cid)
    new_cnames.append(f"Customer_{last_cid_num + i}")
    new_emails.append(f"customer{last_cid_num + i}@email.com")
    new_regions.append(random.choice(REGIONS))
    new_dates.append(str(now.date()))
    new_tiers.append(random.choice(TIERS))

os.makedirs(cust_batches, exist_ok=True)
cust_batch_file = os.path.join(cust_batches, f"batch_{ts}.parquet")
pq.write_table(pa.table({
    "customer_id": new_cids,
    "customer_name": new_cnames,
    "email": new_emails,
    "region": new_regions,
    "signup_date": new_dates,
    "loyalty_tier": new_tiers
}), cust_batch_file)
print(f"  [1/5] Customers : +{NUM_NEW_CUST} generated ({new_cids[0]} to {new_cids[-1]})")

# ── 2. Create New Products ────────────────────────────────────────────────────
NUM_NEW_PRODS = 10
new_pids, new_pnames, new_cats, new_prices, new_costs, new_stocks = [], [], [], [], [], []
prod_prices = {}
for i in range(1, NUM_NEW_PRODS + 1):
    pid = f"PROD{last_pid_num + i:04d}"
    cat = random.choice(CATEGORIES)
    cost = round(random.uniform(500, 20000), 2)
    price = round(cost * random.uniform(1.3, 2.5), 2)
    new_pids.append(pid)
    new_pnames.append(f"New Launch Item #{last_pid_num + i}")
    new_cats.append(cat)
    new_prices.append(price)
    new_costs.append(cost)
    new_stocks.append(random.randint(100, 1000))
    prod_prices[pid] = price

os.makedirs(prod_batches, exist_ok=True)
prod_batch_file = os.path.join(prod_batches, f"batch_{ts}.parquet")
pq.write_table(pa.table({
    "product_id": new_pids,
    "product_name": new_pnames,
    "category": new_cats,
    "price": new_prices,
    "cost": new_costs,
    "stock_quantity": new_stocks
}), prod_batch_file)
print(f"  [2/5] Products  : +{NUM_NEW_PRODS} generated ({new_pids[0]} to {new_pids[-1]})")

# Combined pools
pool_cids = all_existing_cids + new_cids
pool_pids = all_existing_pids + new_pids

# ── 3. Create New Orders ──────────────────────────────────────────────────────
NUM_ORDERS = 1000
new_oids, ord_cids, ord_pids, ord_dates = [], [], [], []
ord_qtys, ord_prices, ord_discs, ord_pays, ord_stats = [], [], [], [], []

for i in range(1, NUM_ORDERS + 1):
    oid = f"ORD{last_oid_num + i:05d}"
    cid = random.choice(pool_cids)
    pid = random.choice(pool_pids)
    qty = random.randint(1, 5)
    price = prod_prices.get(pid, round(random.uniform(1000, 25000), 2))
    disc = random.choice([0, 5, 10, 15, 20, 25])
    pay = random.choice(PAYMENT)
    stat = random.choices(STATUS, weights=STATUS_W)[0]

    new_oids.append(oid)
    ord_cids.append(cid)
    ord_pids.append(pid)
    ord_dates.append(str(now.date()))
    ord_qtys.append(qty)
    ord_prices.append(price)
    ord_discs.append(disc)
    ord_pays.append(pay)
    ord_stats.append(stat)

os.makedirs(ord_batches, exist_ok=True)
ord_batch_file = os.path.join(ord_batches, f"batch_{ts}.parquet")
pq.write_table(pa.table({
    "order_id": new_oids,
    "customer_id": ord_cids,
    "product_id": ord_pids,
    "order_date": ord_dates,
    "quantity": ord_qtys,
    "unit_price": ord_prices,
    "discount_pct": ord_discs,
    "payment_method": ord_pays,
    "status": ord_stats
}), ord_batch_file)
print(f"  [3/5] Orders    : +{NUM_ORDERS} generated ({new_oids[0]} to {new_oids[-1]})")

# ── 4. Create New Returns ─────────────────────────────────────────────────────
ret_candidates = [oid for oid, stat in zip(new_oids, ord_stats) if stat in ("Returned", "Cancelled")]
if not ret_candidates:
    ret_candidates = new_oids[:100]

new_rids, ret_oids, ret_dates, ret_reasons, ret_refunds = [], [], [], [], []
for i, oid in enumerate(ret_candidates, 1):
    rid = f"RET{last_rid_num + i:04d}"
    new_rids.append(rid)
    ret_oids.append(oid)
    ret_dates.append(str(now.date()))
    ret_reasons.append(random.choice(REASONS))
    ret_refunds.append(round(random.uniform(500, 30000), 2))

os.makedirs(ret_batches, exist_ok=True)
ret_batch_file = os.path.join(ret_batches, f"batch_{ts}.parquet")
pq.write_table(pa.table({
    "return_id": new_rids,
    "order_id": ret_oids,
    "return_date": ret_dates,
    "reason": ret_reasons,
    "refund_amount": ret_refunds
}), ret_batch_file)
print(f"  [4/5] Returns   : +{len(new_rids)} generated ({new_rids[0]} to {new_rids[-1]})")

# ── 5. Create Next Month Targets ──────────────────────────────────────────────
CAT_BASELINES = {
    "Electronics": 3500000.0,
    "Home & Garden": 750000.0,
    "Clothing": 320000.0,
    "Sports": 280000.0,
    "Beauty": 160000.0,
    "Toys": 140000.0,
    "Books": 50000.0,
}
tgt_batches = os.path.join(DATA_DIR, "targets_batches")
os.makedirs(tgt_batches, exist_ok=True)
tgt_batch_file = os.path.join(tgt_batches, f"batch_{ts}.parquet")
pq.write_table(pa.table({
    "month": [target_month_str] * len(CATEGORIES),
    "category": CATEGORIES,
    "sales_target": [round(CAT_BASELINES.get(c, 300000.0) * random.uniform(0.88, 1.14), 2) for c in CATEGORIES],
    "units_target": [random.randint(150, 500) for _ in CATEGORIES]
}), tgt_batch_file)
print(f"  [5/5] Targets   : +{len(CATEGORIES)} targets for month '{target_month_str}'")

mem.close()

# ── 6. Attempt Ingestion into ecommerce.duckdb ────────────────────────────────
print(f"\n--> Attempting to insert batches into ecommerce.duckdb ...")
try:
    db_con = duckdb.connect(DB_PATH, read_only=False)
    db_con.execute(f"INSERT INTO customers SELECT customer_id, customer_name, email, region, CAST(signup_date AS DATE), loyalty_tier FROM read_parquet('{cust_batch_file.replace(chr(92), "/")}')")
    db_con.execute(f"INSERT INTO products SELECT * FROM read_parquet('{prod_batch_file.replace(chr(92), "/")}')")
    db_con.execute(f"INSERT INTO orders SELECT order_id, customer_id, product_id, CAST(order_date AS DATE), quantity, unit_price, discount_pct, payment_method, status FROM read_parquet('{ord_batch_file.replace(chr(92), "/")}')")
    db_con.execute(f"INSERT INTO returns SELECT return_id, order_id, CAST(return_date AS DATE), reason, refund_amount FROM read_parquet('{ret_batch_file.replace(chr(92), "/")}')")
    db_con.execute(f"INSERT INTO monthly_targets SELECT * FROM read_parquet('{tgt_batch_file.replace(chr(92), "/")}')")

    c = db_con.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    p = db_con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    o = db_con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    r = db_con.execute("SELECT COUNT(*) FROM returns").fetchone()[0]
    t = db_con.execute("SELECT COUNT(*) FROM monthly_targets").fetchone()[0]
    db_con.close()

    print(f"\n[SUCCESS] All 5 tables updated in ecommerce.duckdb!")
    print(f"  • Customers : {c:,}")
    print(f"  • Products  : {p:,}")
    print(f"  • Orders    : {o:,}")
    print(f"  • Returns   : {r:,}")
    print(f"  • Targets   : {t:,}\n")

except Exception as e:
    print(f"\n[NOTE] Batch parquet files are safely stored in your 'data/' landing zones!")
    print(f"       DuckDB is currently open in your CLI/Workbench.")
    print(f"       You can paste this in your DuckDB prompt to insert all batches anytime:")
    print(f"""
INSERT INTO customers SELECT customer_id, customer_name, email, region, CAST(signup_date AS DATE), loyalty_tier FROM read_parquet('data/customers_batches/*.parquet');
INSERT INTO products SELECT * FROM read_parquet('data/products_batches/*.parquet');
INSERT INTO orders SELECT order_id, customer_id, product_id, CAST(order_date AS DATE), quantity, unit_price, discount_pct, payment_method, status FROM read_parquet('data/orders_batches/*.parquet');
INSERT INTO returns SELECT return_id, order_id, CAST(return_date AS DATE), reason, refund_amount FROM read_parquet('data/returns_batches/*.parquet');
INSERT INTO monthly_targets SELECT * FROM read_parquet('data/targets_batches/*.parquet');
    """)
