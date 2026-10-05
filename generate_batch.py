"""
Production Incremental Batch Generator
=======================================
Generates a NEW batch of incoming e-commerce orders into the landing zone
WITHOUT overwriting previous data.

Each run creates a new timestamped file in:
  data/orders_batches\batch_YYYYMMDD_HHMMSS.parquet
"""

import os
import random
from datetime import datetime, timedelta
import pyarrow as pa
import pyarrow.parquet as pq
import duckdb

BASE = os.path.dirname(os.path.abspath(__file__))
BATCH_DIR = os.path.join(BASE, "data", "orders_batches")
DB_PATH = os.path.join(BASE, "ecommerce.duckdb")
os.makedirs(BATCH_DIR, exist_ok=True)

# Read existing product IDs and customer IDs from DuckDB
con = duckdb.connect(DB_PATH, read_only=True)
cust_ids = [r[0] for r in con.execute("SELECT customer_id FROM customers").fetchall()]
prod_info = {r[0]: r[1] for r in con.execute("SELECT product_id, price FROM products").fetchall()}
prod_ids = list(prod_info.keys())
con.close()

# Find the highest existing order number
con = duckdb.connect(DB_PATH, read_only=True)
max_order = con.execute("SELECT MAX(order_id) FROM orders").fetchone()[0]
con.close()

start_num = int(max_order.replace("ORD", "")) + 1 if max_order else 1
BATCH_SIZE = 1000  # Number of new orders in this batch

PAYMENT  = ["Credit Card", "Debit Card", "UPI", "Net Banking", "Wallet"]
STATUS   = ["Delivered", "Returned", "Cancelled", "Pending"]
STATUS_W = [0.70, 0.12, 0.10, 0.08]

now = datetime.now()
timestamp = now.strftime("%Y%m%d_%H%M%S")

rows_oid, rows_cid, rows_pid, rows_date = [], [], [], []
rows_qty, rows_price, rows_disc, rows_pay, rows_stat = [], [], [], [], []

for i in range(BATCH_SIZE):
    oid = f"ORD{start_num + i:05d}"
    cid = random.choice(cust_ids)
    pid = random.choice(prod_ids)
    odate = now.date()
    qty = random.randint(1, 5)
    price = prod_info[pid]
    disc = random.choice([0, 5, 10, 15, 20, 25])
    pay = random.choice(PAYMENT)
    stat = random.choices(STATUS, weights=STATUS_W)[0]

    rows_oid.append(oid)
    rows_cid.append(cid)
    rows_pid.append(pid)
    rows_date.append(str(odate))
    rows_qty.append(qty)
    rows_price.append(price)
    rows_disc.append(disc)
    rows_pay.append(pay)
    rows_stat.append(stat)

# Write as new Parquet batch
batch_file = os.path.join(BATCH_DIR, f"batch_{timestamp}.parquet")
table = pa.table({
    "order_id": rows_oid,
    "customer_id": rows_cid,
    "product_id": rows_pid,
    "order_date": rows_date,
    "quantity": rows_qty,
    "unit_price": rows_price,
    "discount_pct": rows_disc,
    "payment_method": rows_pay,
    "status": rows_stat
})
pq.write_table(table, batch_file)

print(f"\n[OK] New incoming batch landed in storage:")
print(f"     File: data/orders_batches/batch_{timestamp}.parquet")
print(f"     New orders generated: {BATCH_SIZE:,} (from {rows_oid[0]} to {rows_oid[-1]})")

# Now append this new batch into the DuckDB database table!
try:
    write_con = duckdb.connect(DB_PATH, read_only=False)
    write_con.execute(f"""
        INSERT INTO orders 
        SELECT 
            order_id, 
            customer_id, 
            product_id, 
            CAST(order_date AS DATE) AS order_date, 
            quantity, 
            unit_price, 
            discount_pct, 
            payment_method, 
            status 
        FROM read_parquet('{batch_file.replace(chr(92), "/")}')
    """)
    total_now = write_con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    write_con.close()
    print(f"\n[OK] Successfully ingested into DuckDB!")
    print(f"     Total orders in DuckDB now: {total_now:,}\n")
except Exception as e:
    print(f"\n[INFO] Batch saved to disk. (DuckDB is currently in use/locked by another tool: {e})")
    print(f"       You can ingest all batches anytime with:")
    print(f"       INSERT INTO orders SELECT * FROM read_parquet('data/orders_batches/*.parquet');\n")

