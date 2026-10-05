"""
E-Commerce DuckDB Data Transformation & Cleaning Script
======================================================
Run this script after loading raw data or generating batches.

What this script performs (The "T" in ELT):
  1. Deduplication: Wipes any duplicate rows across all tables.
  2. Batch Ingestion: Ingests any pending Parquet batches idempotently (no duplicates).
  3. Feature Engineering: Derives net_revenue, gross_profit, and profit_margin_pct.
  4. Analytical View: Builds/refreshes the central multi-table view vw_order_details.
  5. Aggregations: Materializes category_summary.csv for downstream reporting.
"""

import os
import duckdb

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
DB_PATH = os.path.join(BASE, "ecommerce.duckdb")

SEP = "=" * 65

def main():
    print(f"\n{SEP}")
    print("  [DuckDB] E-COMMERCE TRANSFORMATION & CLEANING PIPELINE")
    print(SEP)

    try:
        con = duckdb.connect(DB_PATH, read_only=False)
    except Exception as e:
        print(f"\n[ERROR] Cannot open database in write mode: {e}")
        print("Please close any active write sessions in CLI (.exit) and retry.\n")
        return

    # 1. Deduplication & Cleaning
    print("\n[Step 1/5] Deduplicating base tables ...")
    tables = ['customers', 'products', 'orders', 'returns', 'monthly_targets']
    for tbl in tables:
        before = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        con.execute(f"CREATE OR REPLACE TABLE {tbl} AS SELECT DISTINCT * FROM {tbl}")
        after = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        removed = before - after
        status = f"cleaned ({removed:,} duplicates removed)" if removed > 0 else "clean (0 duplicates)"
        print(f"  * {tbl:<16}: {after:,} rows [{status}]")

    # 2. Batch Ingestion
    print("\n[Step 2/5] Ingesting pending landing zone batches (Zero Duplicates) ...")
    
    cust_batch = os.path.join(DATA_DIR, "customers_batches")
    if os.path.exists(cust_batch) and any(f.endswith('.parquet') for f in os.listdir(cust_batch)):
        con.execute("""
            INSERT INTO customers 
            SELECT src.* FROM (
                SELECT DISTINCT customer_id, customer_name, email, region, CAST(signup_date AS DATE), loyalty_tier 
                FROM read_parquet('data/customers_batches/*.parquet')
            ) src
            WHERE NOT EXISTS (SELECT 1 FROM customers c WHERE c.customer_id = src.customer_id)
        """)

    prod_batch = os.path.join(DATA_DIR, "products_batches")
    if os.path.exists(prod_batch) and any(f.endswith('.parquet') for f in os.listdir(prod_batch)):
        con.execute("""
            INSERT INTO products 
            SELECT src.* FROM (SELECT DISTINCT * FROM read_parquet('data/products_batches/*.parquet')) src
            WHERE NOT EXISTS (SELECT 1 FROM products p WHERE p.product_id = src.product_id)
        """)

    ord_batch = os.path.join(DATA_DIR, "orders_batches")
    if os.path.exists(ord_batch) and any(f.endswith('.parquet') for f in os.listdir(ord_batch)):
        con.execute("""
            INSERT INTO orders 
            SELECT src.* FROM (
                SELECT DISTINCT order_id, customer_id, product_id, CAST(order_date AS DATE), quantity, unit_price, discount_pct, payment_method, status 
                FROM read_parquet('data/orders_batches/*.parquet')
            ) src
            WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.order_id = src.order_id)
        """)

    ret_batch = os.path.join(DATA_DIR, "returns_batches")
    if os.path.exists(ret_batch) and any(f.endswith('.parquet') for f in os.listdir(ret_batch)):
        con.execute("""
            INSERT INTO returns 
            SELECT src.* FROM (
                SELECT DISTINCT return_id, order_id, CAST(return_date AS DATE), reason, refund_amount 
                FROM read_parquet('data/returns_batches/*.parquet')
            ) src
            WHERE NOT EXISTS (SELECT 1 FROM returns r WHERE r.return_id = src.return_id)
        """)

    tgt_batch = os.path.join(DATA_DIR, "targets_batches")
    if os.path.exists(tgt_batch) and any(f.endswith('.parquet') for f in os.listdir(tgt_batch)):
        con.execute("""
            INSERT INTO monthly_targets 
            SELECT src.* FROM (SELECT DISTINCT * FROM read_parquet('data/targets_batches/*.parquet')) src
            WHERE NOT EXISTS (SELECT 1 FROM monthly_targets t WHERE t.month = src.month AND t.category = src.category)
        """)

    print("  [OK] All pending Parquet batches synced without duplicates.")

    # 3. Analytical View
    print("\n[Step 3/5] Building/Refreshing analytical view (vw_order_details) ...")
    con.execute("DROP VIEW IF EXISTS vw_order_details")
    con.execute("""
    CREATE VIEW vw_order_details AS
    SELECT
        o.order_id,
        o.order_date,
        YEAR(o.order_date) AS yr,
        MONTH(o.order_date) AS mo,
        STRFTIME(o.order_date, '%b') AS month_name,
        o.customer_id,
        c.customer_name,
        c.region,
        c.loyalty_tier,
        o.product_id,
        p.product_name,
        p.category,
        o.quantity,
        o.unit_price,
        o.discount_pct,
        ROUND(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0), 2) AS net_revenue,
        p.cost,
        ROUND((o.unit_price * (1 - o.discount_pct / 100.0) - p.cost) * o.quantity, 2) AS gross_profit,
        o.payment_method,
        o.status
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN products  p ON o.product_id  = p.product_id
    """)
    print("  [OK] View vw_order_details created with derived net_revenue and gross_profit.")

    # 4. Data Quality Audit
    print("\n[Step 4/5] Running data quality audit ...")
    null_customers = con.execute("SELECT COUNT(*) FROM orders WHERE customer_id IS NULL").fetchone()[0]
    null_products  = con.execute("SELECT COUNT(*) FROM orders WHERE product_id IS NULL").fetchone()[0]
    invalid_prices = con.execute("SELECT COUNT(*) FROM orders WHERE unit_price <= 0").fetchone()[0]
    print(f"  * Missing customer foreign keys: {null_customers}")
    print(f"  * Missing product foreign keys : {null_products}")
    print(f"  * Invalid prices (<= 0)       : {invalid_prices}")

    # 5. Summary Export
    print("\n[Step 5/5] Exporting transformed summary to CSV ...")
    summary_df = con.execute("""
    SELECT
        category,
        COUNT(DISTINCT order_id) AS total_orders,
        SUM(quantity) AS units_sold,
        ROUND(SUM(net_revenue), 2) AS total_revenue,
        ROUND(SUM(gross_profit), 2) AS total_profit,
        ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_revenue), 0), 2) AS margin_pct
    FROM vw_order_details
    WHERE status = 'Delivered'
    GROUP BY category
    ORDER BY total_revenue DESC
    """).df()

    out_csv = os.path.join(BASE, "category_summary.csv")
    summary_df.to_csv(out_csv, index=False)
    print(f"  [OK] Saved: category_summary.csv")

    counts = {
        "Customers": con.execute("SELECT COUNT(*) FROM customers").fetchone()[0],
        "Products":  con.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        "Orders":    con.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "Returns":   con.execute("SELECT COUNT(*) FROM returns").fetchone()[0],
        "Targets":   con.execute("SELECT COUNT(*) FROM monthly_targets").fetchone()[0],
        "Total Rev": con.execute("SELECT ROUND(SUM(net_revenue), 2) FROM vw_order_details WHERE status = 'Delivered'").fetchone()[0]
    }
    con.close()

    print(f"\n{SEP}")
    print("  [SUCCESS] TRANSFORMATION COMPLETE - DATABASE READY FOR ANALYTICS")
    print(f"{SEP}")
    print(f"  * Total Unique Customers : {counts['Customers']:,}")
    print(f"  * Total Unique Products  : {counts['Products']:,}")
    print(f"  * Total Unique Orders    : {counts['Orders']:,}")
    print(f"  * Total Unique Returns   : {counts['Returns']:,}")
    print(f"  * Total Monthly Targets  : {counts['Targets']:,}")
    print(f"  * Total Delivered Revenue: INR {counts['Total Rev']:,.2f}")
    print(f"{SEP}\n")

if __name__ == "__main__":
    main()
