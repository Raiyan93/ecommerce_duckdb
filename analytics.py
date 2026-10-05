"""
E-Commerce Sales Analytics using DuckDB
=========================================
Tasks covered:
  1. Load CSV / Parquet files
  2. Run SQL queries
  3. Calculate sales metrics
  4. Joins & aggregations
  5. Generate business insights
"""

import os
import sys
import duckdb

BASE     = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
DB_PATH  = os.path.join(BASE, "ecommerce.duckdb")

SEP = "=" * 70

def section(title):
    print(f"\n{SEP}")
    print(f"  {title}")
    print(SEP)

def show(df, n=10):
    print(df.to_string(index=False, max_rows=n))

# ─────────────────────────────────────────────────────────────────────────────
# Connect to DuckDB (persistent file-based DB)
# ─────────────────────────────────────────────────────────────────────────────
con = duckdb.connect(DB_PATH)
print(f"\nConnected to DuckDB  ->  {DB_PATH}")

# ─────────────────────────────────────────────────────────────────────────────
# TASK 1 : LOAD CSV / PARQUET
# ─────────────────────────────────────────────────────────────────────────────
section("TASK 1 — LOAD CSV / PARQUET FILES INTO DUCKDB TABLES")

csv_files = {
    "customers": os.path.join(DATA_DIR, "customers.csv"),
    "products":  os.path.join(DATA_DIR, "products.csv"),
    "orders":    os.path.join(DATA_DIR, "orders.csv"),
    "returns":   os.path.join(DATA_DIR, "returns.csv"),
}

for tbl, path in csv_files.items():
    con.execute(f"DROP TABLE IF EXISTS {tbl}")
    con.execute(f"""
        CREATE TABLE {tbl} AS
        SELECT * FROM read_csv_auto('{path.replace(chr(92), '/')}')
    """)
    cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    print(f"  Loaded  {tbl:<12}  ->  {cnt:,} rows")

# Load Parquet (or CSV fallback) for monthly_targets
parquet_path = os.path.join(DATA_DIR, "monthly_targets.parquet")
csv_path     = os.path.join(DATA_DIR, "monthly_targets.csv")
con.execute("DROP TABLE IF EXISTS monthly_targets")
if os.path.exists(parquet_path):
    con.execute(f"""
        CREATE TABLE monthly_targets AS
        SELECT * FROM read_parquet('{parquet_path.replace(chr(92), '/')}')
    """)
    print(f"  Loaded  monthly_targets (Parquet)")
else:
    con.execute(f"""
        CREATE TABLE monthly_targets AS
        SELECT * FROM read_csv_auto('{csv_path.replace(chr(92), '/')}')
    """)
    print(f"  Loaded  monthly_targets (CSV fallback)")

# Quick schema peek
print("\n--- Schema: orders ---")
show(con.execute("DESCRIBE orders").df())

# ─────────────────────────────────────────────────────────────────────────────
# TASK 2 : SQL QUERIES
# ─────────────────────────────────────────────────────────────────────────────
section("TASK 2 — SQL QUERIES")

print("\n[2a] First 5 orders with derived revenue column:")
q = """
SELECT  order_id,
        customer_id,
        product_id,
        order_date,
        quantity,
        ROUND(unit_price * quantity * (1 - discount_pct / 100.0), 2) AS net_revenue
FROM    orders
LIMIT   5
"""
show(con.execute(q).df(), 5)

print("\n[2b] Orders placed in Q4 2024 (October–December):")
q = """
SELECT  COUNT(*)       AS q4_orders,
        SUM(quantity)  AS q4_units
FROM    orders
WHERE   MONTH(order_date) BETWEEN 10 AND 12
  AND   YEAR(order_date) = 2024
"""
show(con.execute(q).df())

print("\n[2c] Payment method distribution:")
q = """
SELECT  payment_method,
        COUNT(*) AS num_orders,
        ROUND(COUNT(*)*100.0 / SUM(COUNT(*)) OVER(), 2) AS pct
FROM    orders
GROUP BY payment_method
ORDER BY num_orders DESC
"""
show(con.execute(q).df())

print("\n[2d] Top 5 most ordered products:")
q = """
SELECT  o.product_id,
        p.product_name,
        p.category,
        SUM(o.quantity) AS total_units
FROM    orders  o
JOIN    products p ON o.product_id = p.product_id
GROUP BY o.product_id, p.product_name, p.category
ORDER BY total_units DESC
LIMIT   5
"""
show(con.execute(q).df())

# ─────────────────────────────────────────────────────────────────────────────
# TASK 3 : SALES METRICS
# ─────────────────────────────────────────────────────────────────────────────
section("TASK 3 — SALES METRICS")

print("\n[3a] Overall KPIs:")
q = """
SELECT
    COUNT(DISTINCT order_id)                                             AS total_orders,
    COUNT(DISTINCT customer_id)                                          AS unique_customers,
    SUM(quantity)                                                        AS total_units_sold,
    ROUND(SUM(unit_price * quantity * (1 - discount_pct/100.0)), 2)     AS gross_revenue,
    ROUND(AVG(unit_price * quantity * (1 - discount_pct/100.0)), 2)     AS avg_order_value,
    ROUND(MAX(unit_price * quantity * (1 - discount_pct/100.0)), 2)     AS max_order_value
FROM orders
WHERE status = 'Delivered'
"""
show(con.execute(q).df())

print("\n[3b] Monthly revenue trend:")
q = """
SELECT
    YEAR(order_date)                                                 AS yr,
    MONTH(order_date)                                                AS mo,
    COUNT(*)                                                         AS orders,
    ROUND(SUM(unit_price*quantity*(1-discount_pct/100.0)), 2)       AS revenue
FROM orders
WHERE status = 'Delivered'
GROUP BY yr, mo
ORDER BY yr, mo
"""
show(con.execute(q).df(), 12)

print("\n[3c] Revenue by category:")
q = """
SELECT
    p.category,
    COUNT(o.order_id)                                               AS orders,
    SUM(o.quantity)                                                 AS units,
    ROUND(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0)),2) AS revenue,
    ROUND(AVG(o.discount_pct), 2)                                  AS avg_discount_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
WHERE o.status = 'Delivered'
GROUP BY p.category
ORDER BY revenue DESC
"""
show(con.execute(q).df())

print("\n[3d] Customer Lifetime Value – Top 10:")
q = """
SELECT
    o.customer_id,
    c.customer_name,
    c.region,
    c.loyalty_tier,
    COUNT(DISTINCT o.order_id)                                          AS orders,
    ROUND(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0)), 2)    AS clv
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.status = 'Delivered'
GROUP BY o.customer_id, c.customer_name, c.region, c.loyalty_tier
ORDER BY clv DESC
LIMIT 10
"""
show(con.execute(q).df())

print("\n[3e] Profit margin by category (revenue - cost):")
q = """
SELECT
    p.category,
    ROUND(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0)), 2)  AS revenue,
    ROUND(SUM(p.cost * o.quantity), 2)                               AS total_cost,
    ROUND(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0))
          - SUM(p.cost*o.quantity), 2)                               AS gross_profit,
    ROUND(
      (SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0))
       - SUM(p.cost*o.quantity))
      / NULLIF(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0)),0) * 100,
    2)                                                               AS profit_margin_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
WHERE o.status = 'Delivered'
GROUP BY p.category
ORDER BY profit_margin_pct DESC
"""
show(con.execute(q).df())

# ─────────────────────────────────────────────────────────────────────────────
# TASK 4 : JOINS & AGGREGATIONS
# ─────────────────────────────────────────────────────────────────────────────
section("TASK 4 — JOINS & AGGREGATIONS")

print("\n[4a] INNER JOIN — Orders enriched with customer + product info:")
q = """
SELECT
    o.order_id,
    c.customer_name,
    c.region,
    p.product_name,
    p.category,
    o.quantity,
    ROUND(o.unit_price*o.quantity*(1-o.discount_pct/100.0),2) AS net_revenue,
    o.status
FROM orders   o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products  p ON o.product_id  = p.product_id
LIMIT 5
"""
show(con.execute(q).df())

print("\n[4b] LEFT JOIN — Orders with return info (NULL if not returned):")
q = """
SELECT
    o.order_id,
    o.status,
    ROUND(o.unit_price*o.quantity*(1-o.discount_pct/100.0),2) AS revenue,
    r.return_id,
    r.reason,
    r.refund_amount
FROM orders  o
LEFT JOIN returns r ON o.order_id = r.order_id
WHERE r.return_id IS NOT NULL
LIMIT 8
"""
show(con.execute(q).df())

print("\n[4c] Return rate & refund impact by category:")
q = """
SELECT
    p.category,
    COUNT(DISTINCT o.order_id)          AS total_orders,
    COUNT(DISTINCT r.return_id)         AS returned,
    ROUND(COUNT(DISTINCT r.return_id)*100.0 /
          NULLIF(COUNT(DISTINCT o.order_id),0), 2)  AS return_rate_pct,
    ROUND(SUM(COALESCE(r.refund_amount,0)), 2)       AS total_refund
FROM orders   o
JOIN products  p ON o.product_id  = p.product_id
LEFT JOIN returns r ON o.order_id = r.order_id
GROUP BY p.category
ORDER BY return_rate_pct DESC
"""
show(con.execute(q).df())

print("\n[4d] Regional sales aggregation with ROLLUP:")
q = """
SELECT
    COALESCE(c.region,'ALL REGIONS')          AS region,
    COALESCE(p.category,'ALL CATEGORIES')     AS category,
    COUNT(o.order_id)                         AS orders,
    ROUND(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0)),2) AS revenue
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products  p ON o.product_id  = p.product_id
WHERE o.status = 'Delivered'
GROUP BY ROLLUP(c.region, p.category)
HAVING region IS NOT NULL OR category IS NULL
ORDER BY region, category NULLS LAST
"""
show(con.execute(q).df(), 20)

print("\n[4e] Target vs Actual sales by category & month (JOIN with Parquet targets):")
q = """
WITH actuals AS (
    SELECT
        STRFTIME(o.order_date, '%Y-%m')   AS month,
        p.category,
        ROUND(SUM(o.unit_price*o.quantity*(1-o.discount_pct/100.0)),2) AS actual_sales,
        SUM(o.quantity)                                                  AS actual_units
    FROM orders o
    JOIN products p ON o.product_id = p.product_id
    WHERE o.status = 'Delivered'
    GROUP BY month, p.category
)
SELECT
    a.month,
    a.category,
    a.actual_sales,
    t.sales_target,
    ROUND((a.actual_sales - t.sales_target),2)                           AS variance,
    ROUND(a.actual_sales*100.0 / NULLIF(t.sales_target,0), 2)           AS achievement_pct
FROM actuals a
JOIN monthly_targets t ON a.month = t.month AND a.category = t.category
ORDER BY a.month, achievement_pct DESC
LIMIT 20
"""
show(con.execute(q).df(), 20)

print("\n[4f] Window Functions — Running revenue total per month:")
q = """
SELECT
    YEAR(order_date)                                                     AS yr,
    MONTH(order_date)                                                    AS mo,
    ROUND(SUM(unit_price*quantity*(1-discount_pct/100.0)),2)            AS monthly_rev,
    ROUND(SUM(SUM(unit_price*quantity*(1-discount_pct/100.0)))
          OVER (ORDER BY YEAR(order_date), MONTH(order_date)
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2)  AS running_total
FROM orders
WHERE status = 'Delivered'
GROUP BY yr, mo
ORDER BY yr, mo
"""
show(con.execute(q).df(), 12)

# ─────────────────────────────────────────────────────────────────────────────
# TASK 5 : BUSINESS INSIGHTS (VIEWS + SUMMARY)
# ─────────────────────────────────────────────────────────────────────────────
section("TASK 5 — BUSINESS INSIGHTS")

# Create a reusable view
con.execute("DROP VIEW IF EXISTS vw_order_details")
con.execute("""
CREATE VIEW vw_order_details AS
SELECT
    o.order_id,
    o.order_date,
    YEAR(o.order_date)   AS yr,
    MONTH(o.order_date)  AS mo,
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
    ROUND(o.unit_price * o.quantity * (1 - o.discount_pct/100.0), 2) AS net_revenue,
    p.cost,
    ROUND((o.unit_price*(1-o.discount_pct/100.0) - p.cost)*o.quantity, 2) AS gross_profit,
    o.payment_method,
    o.status
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products  p ON o.product_id  = p.product_id
""")

print("\n[5a] Top performing region by revenue:")
q = """
SELECT region,
       COUNT(DISTINCT order_id)  AS orders,
       ROUND(SUM(net_revenue),2) AS revenue
FROM   vw_order_details
WHERE  status = 'Delivered'
GROUP BY region
ORDER BY revenue DESC
"""
show(con.execute(q).df())

print("\n[5b] Loyalty tier contribution:")
q = """
SELECT
    loyalty_tier,
    COUNT(DISTINCT customer_id)                        AS customers,
    COUNT(DISTINCT order_id)                           AS orders,
    ROUND(SUM(net_revenue),2)                          AS revenue,
    ROUND(AVG(net_revenue),2)                          AS avg_order_value,
    ROUND(SUM(net_revenue)*100.0/SUM(SUM(net_revenue)) OVER(),2) AS revenue_pct
FROM vw_order_details
WHERE status = 'Delivered'
GROUP BY loyalty_tier
ORDER BY revenue DESC
"""
show(con.execute(q).df())

print("\n[5c] Repeat customer rate:")
q = """
SELECT
    repeat_buyers,
    total_buyers,
    ROUND(repeat_buyers*100.0/total_buyers,2) AS repeat_rate_pct
FROM (
    SELECT
        COUNT(*) FILTER (WHERE orders > 1) AS repeat_buyers,
        COUNT(*) AS total_buyers
    FROM (
        SELECT customer_id, COUNT(DISTINCT order_id) AS orders
        FROM vw_order_details
        WHERE status = 'Delivered'
        GROUP BY customer_id
    )
)
"""
show(con.execute(q).df())

print("\n[5d] Top 5 insight: Day-of-week revenue pattern:")
q = """
SELECT
    DAYNAME(order_date)                              AS day_of_week,
    COUNT(order_id)                                  AS orders,
    ROUND(SUM(net_revenue),2)                        AS revenue,
    ROUND(AVG(net_revenue),2)                        AS avg_rev_per_order
FROM vw_order_details
WHERE status = 'Delivered'
GROUP BY day_of_week, DAYOFWEEK(order_date)
ORDER BY DAYOFWEEK(order_date)
"""
show(con.execute(q).df())

print("\n[5e] Cancellation & loss analysis:")
q = """
SELECT
    status,
    COUNT(*)                     AS count,
    ROUND(SUM(net_revenue),2)    AS potential_revenue_lost
FROM vw_order_details
WHERE status IN ('Cancelled','Returned')
GROUP BY status
"""
show(con.execute(q).df())

print("\n[5f] Product with highest discount yet highest revenue:")
q = """
SELECT
    product_name,
    category,
    ROUND(AVG(discount_pct),2)         AS avg_discount,
    SUM(quantity)                       AS units_sold,
    ROUND(SUM(net_revenue),2)           AS revenue
FROM vw_order_details
WHERE status = 'Delivered'
GROUP BY product_name, category
ORDER BY revenue DESC
LIMIT 10
"""
show(con.execute(q).df())

# ─────────────────────────────────────────────────────────────────────────────
# Save final summary table to CSV
# ─────────────────────────────────────────────────────────────────────────────
section("EXPORT — Saving category summary to CSV")
q = """
SELECT
    category,
    COUNT(DISTINCT order_id)  AS orders,
    SUM(quantity)             AS units,
    ROUND(SUM(net_revenue),2) AS revenue,
    ROUND(SUM(gross_profit),2)AS profit,
    ROUND(SUM(gross_profit)*100.0/NULLIF(SUM(net_revenue),0),2) AS margin_pct
FROM vw_order_details
WHERE status = 'Delivered'
GROUP BY category
ORDER BY revenue DESC
"""
df = con.execute(q).df()
out = os.path.join(BASE, "category_summary.csv")
df.to_csv(out, index=False)
print(f"\n  Saved -> {out}")
show(df)

con.close()
print(f"\n\nDone!  Database saved at  {DB_PATH}\n")

