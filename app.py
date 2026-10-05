"""
E-Commerce DuckDB OLAP Analytics & SQL Workbench (Streamlit Web UI)
===================================================================
A visual analytical dashboard and live SQL workbench powered by DuckDB.
Implements all Case Study Tasks:
  1. Load CSV/Parquet
  2. SQL Queries
  3. Calculate Sales Metrics
  4. Joins and Aggregations
  5. Generate Business Insights
"""

import os
import time
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="E-Commerce Sales Analytics — DuckDB",
    page_icon="🦆",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "ecommerce.duckdb")

def query_df(sql):
    """Executes query and immediately releases connection to prevent Windows file locks."""
    with duckdb.connect(DB_PATH, read_only=True) as con:
        return con.execute(sql).df()


# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #1B2838;
        color: #CBD5E1;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span:not([data-baseweb="select"] *) {
        color: #CBD5E1;
    }
    section[data-testid="stSidebar"] .sidebar-title {
        color: #F8FAFC !important;
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin-bottom: 0.15rem;
    }
    section[data-testid="stSidebar"] .sidebar-subtitle {
        color: #94A3B8 !important;
        font-size: 0.78rem;
        font-weight: 400;
        margin-bottom: 1rem;
    }
    section[data-testid="stSidebar"] .sidebar-detail {
        color: #94A3B8 !important;
        font-size: 0.78rem;
        font-weight: 400;
        margin-top: 0.4rem;
    }
    /* Sleek badge for code tag in sidebar (fixes white-on-white) */
    section[data-testid="stSidebar"] code {
        background-color: #0F172A !important;
        color: #38BDF8 !important;
        border: 1px solid #334155 !important;
        border-radius: 4px !important;
        padding: 0.15rem 0.45rem !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
    }
    section[data-testid="stSidebar"] hr {
        border-color: #334155 !important;
        margin: 1rem 0;
    }
    section[data-testid="stSidebar"] label {
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94A3B8 !important;
    }
    section[data-testid="stSidebar"] .stRadio > div {
        gap: 2px !important;
    }
    section[data-testid="stSidebar"] .stRadio > div > label {
        text-transform: none !important;
        letter-spacing: 0 !important;
        font-weight: 500 !important;
        font-size: 0.88rem !important;
        color: #CBD5E1 !important;
        padding: 0.45rem 0.6rem !important;
        border-radius: 6px !important;
        transition: background 0.15s ease;
    }
    section[data-testid="stSidebar"] .stRadio > div > label:hover {
        background: #253346 !important;
    }
    section[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"] {
        background: #334155 !important;
        color: #F8FAFC !important;
    }
    
    /* High-contrast dark selectbox in sidebar (fixes white-on-white) */
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #0F172A !important;
        border: 1px solid #334155 !important;
        border-radius: 6px !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] * {
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] svg {
        fill: #94A3B8 !important;
    }

    /* Dropdown popover list styling */
    div[data-baseweb="popover"] ul {
        background-color: #0F172A !important;
    }
    div[data-baseweb="popover"] li {
        color: #F1F5F9 !important;
        background-color: #0F172A !important;
    }
    div[data-baseweb="popover"] li:hover,
    div[data-baseweb="popover"] li[aria-selected="true"] {
        background-color: #1E293B !important;
        color: #38BDF8 !important;
    }

    /* Page headers */
    .page-title {
        font-size: 1.7rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.15rem;
        letter-spacing: -0.02em;
    }
    .page-desc {
        color: #64748B;
        font-size: 0.92rem;
        margin-bottom: 1.3rem;
        line-height: 1.45;
    }

    /* Metric cards */
    div[data-testid="stMetric"] {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 0.75rem 1rem;
    }
    div[data-testid="stMetric"] label {
        color: #64748B !important;
        font-size: 0.76rem !important;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        font-weight: 600 !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #0F172A !important;
        font-weight: 700 !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        border-bottom: 2px solid #E2E8F0;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 0.6rem 1.2rem;
        border-radius: 0;
        font-weight: 500;
        font-size: 0.88rem;
        color: #64748B;
        border-bottom: 2px solid transparent;
        margin-bottom: -2px;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        color: #0F172A;
        border-bottom-color: #3B82F6;
        font-weight: 600;
    }

    /* General cleanup */
    .block-container { padding-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.markdown('<div class="sidebar-title">DuckDB OLAP</div>', unsafe_allow_html=True)
st.sidebar.markdown(
    '<div class="sidebar-subtitle">E-Commerce Sales Analytics Engine</div>',
    unsafe_allow_html=True
)
st.sidebar.markdown(
    f'<div class="sidebar-detail">In-process columnar engine &middot; <code>{os.path.basename(DB_PATH)}</code></div>',
    unsafe_allow_html=True
)
st.sidebar.markdown("---")

nav = st.sidebar.radio(
    "NAVIGATE",
    [
        "Sales Metrics & Analytics",
        "SQL Workbench",
        "Target vs Actual",
        "Schema Explorer"
    ],
    index=0
)

# ── Prewritten Queries Matching Case Study Requirements ────────────────────────
PRESETS = {
    "-- Select a preset query --": "SELECT * FROM orders LIMIT 10;",

    "Core Business KPIs": """SELECT
    COUNT(DISTINCT order_id) AS delivered_orders,
    COUNT(DISTINCT customer_id) AS unique_customers,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(net_revenue), 2) AS gross_delivered_revenue,
    ROUND(AVG(net_revenue), 2) AS average_order_value_aov,
    ROUND(MAX(net_revenue), 2) AS largest_single_order
FROM vw_order_details
WHERE status = 'Delivered';""",

    "Customer Lifetime Value (Top 10)": """SELECT
    c.customer_id,
    c.customer_name,
    c.region,
    c.loyalty_tier,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)), 2) AS customer_lifetime_value
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.status = 'Delivered'
GROUP BY c.customer_id, c.customer_name, c.region, c.loyalty_tier
ORDER BY customer_lifetime_value DESC
LIMIT 10;""",

    "Category Profitability & Margins": """SELECT
    p.category,
    COUNT(DISTINCT o.order_id) AS orders_count,
    ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)), 2) AS revenue,
    ROUND(SUM(p.cost * o.quantity), 2) AS procurement_cost,
    ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)) - SUM(p.cost * o.quantity), 2) AS gross_profit,
    ROUND((SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)) - SUM(p.cost * o.quantity)) 
          / NULLIF(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)), 0) * 100, 2) AS profit_margin_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
WHERE o.status = 'Delivered'
GROUP BY p.category
ORDER BY profit_margin_pct DESC;""",

    "3-Table INNER JOIN": """SELECT 
    o.order_id,
    c.customer_name,
    c.region,
    p.product_name,
    p.category,
    o.quantity,
    ROUND(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0), 2) AS net_revenue,
    o.payment_method,
    o.status
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE o.status = 'Delivered'
LIMIT 15;""",

    "LEFT JOIN — Returns & Refunds": """SELECT 
    p.category,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT r.return_id) AS returned_count,
    ROUND(COUNT(DISTINCT r.return_id) * 100.0 / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS return_rate_pct,
    ROUND(SUM(COALESCE(r.refund_amount, 0)), 2) AS total_refund_amount
FROM orders o
JOIN products p ON o.product_id = p.product_id
LEFT JOIN returns r ON o.order_id = r.order_id
GROUP BY p.category
ORDER BY return_rate_pct DESC;""",

    "Multi-Level ROLLUP": """SELECT
    COALESCE(c.region, '--- ALL REGIONS ---') AS region,
    COALESCE(p.category, '--- ALL CATEGORIES ---') AS category,
    COUNT(o.order_id) AS orders_count,
    ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)), 2) AS total_revenue
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE o.status = 'Delivered'
GROUP BY ROLLUP(c.region, p.category)
ORDER BY region, category;""",

    "Window Function — Running Revenue": """SELECT
    STRFTIME(order_date, '%Y-%m') AS month,
    COUNT(order_id) AS orders,
    ROUND(SUM(unit_price * quantity * (1 - discount_pct / 100.0)), 2) AS monthly_revenue,
    ROUND(SUM(SUM(unit_price * quantity * (1 - discount_pct / 100.0))) OVER (
        ORDER BY STRFTIME(order_date, '%Y-%m')
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ), 2) AS cumulative_running_total
FROM orders
WHERE status = 'Delivered'
GROUP BY month
ORDER BY month;""",

    "Day-of-Week Patterns": """SELECT
    DAYNAME(order_date) AS day_of_week,
    COUNT(order_id) AS total_orders,
    ROUND(SUM(net_revenue), 2) AS revenue,
    ROUND(AVG(net_revenue), 2) AS avg_revenue_per_order
FROM vw_order_details
WHERE status = 'Delivered'
GROUP BY day_of_week, DAYOFWEEK(order_date)
ORDER BY DAYOFWEEK(order_date);""",

    "Repeat Buyer Rate": """SELECT
    repeat_customers,
    total_customers,
    ROUND(repeat_customers * 100.0 / total_customers, 2) AS repeat_buyer_rate_pct
FROM (
    SELECT 
        COUNT(*) FILTER (WHERE orders_count > 1) AS repeat_customers,
        COUNT(*) AS total_customers
    FROM (
        SELECT customer_id, COUNT(DISTINCT order_id) AS orders_count 
        FROM orders 
        WHERE status = 'Delivered' 
        GROUP BY customer_id
    )
);""",

    "Target vs Actual (CSV + Parquet)": """WITH actuals AS (
    SELECT
        STRFTIME(o.order_date, '%Y-%m') AS month,
        p.category,
        ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)), 2) AS actual_sales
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
    ROUND(a.actual_sales - t.sales_target, 2) AS variance,
    ROUND(a.actual_sales * 100.0 / NULLIF(t.sales_target, 0), 2) AS achievement_pct
FROM actuals a
JOIN monthly_targets t ON a.month = t.month AND a.category = t.category
ORDER BY a.month, achievement_pct DESC
LIMIT 20;"""
}

st.sidebar.markdown("---")
st.sidebar.markdown(
    '<div style="font-size:0.72rem;font-weight:600;text-transform:uppercase;'
    'letter-spacing:0.05em;color:#94A3B8 !important;margin-bottom:0.4rem;">Preset Queries</div>',
    unsafe_allow_html=True
)
preset_choice = st.sidebar.selectbox(
    "Load into Workbench",
    list(PRESETS.keys()),
    label_visibility="collapsed"
)


# ═════════════════════════════════════════════════════════════════════════════
# 1. SALES METRICS & VISUAL ANALYTICS
# ═════════════════════════════════════════════════════════════════════════════
if nav == "Sales Metrics & Analytics":
    # ── Time Period Filter (Visible & Active ONLY on Sales Metrics page) ───────
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        '<div style="font-size:0.72rem;font-weight:600;text-transform:uppercase;'
        'letter-spacing:0.05em;color:#94A3B8 !important;margin-bottom:0.4rem;">Time Period</div>',
        unsafe_allow_html=True
    )
    selected_year = st.sidebar.selectbox(
        "Select Year",
        ["All (2024 – Oct 2026)", "2024", "2025", "2026 (YTD Oct)"],
        index=0
    )

    if selected_year == "2024":
        DATE_FILTER = "AND YEAR(order_date) = 2024"
        DATE_FILTER_O = "AND YEAR(o.order_date) = 2024"
        PERIOD_LABEL = "2024 (Jan–Dec)"
    elif selected_year == "2025":
        DATE_FILTER = "AND YEAR(order_date) = 2025"
        DATE_FILTER_O = "AND YEAR(o.order_date) = 2025"
        PERIOD_LABEL = "2025 (Jan–Dec)"
    elif selected_year == "2026 (YTD Oct)":
        DATE_FILTER = "AND YEAR(order_date) = 2026"
        DATE_FILTER_O = "AND YEAR(o.order_date) = 2026"
        PERIOD_LABEL = "2026 (Jan–Oct)"
    else:
        DATE_FILTER = ""
        DATE_FILTER_O = ""
        PERIOD_LABEL = "2024–2026 (Through Oct 2026)"

    st.markdown('<div class="page-title">Sales Metrics & Aggregations</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="page-desc">Key performance indicators computed via DuckDB in-process OLAP engine. '
        f'Analyzing <b>{PERIOD_LABEL}</b> across operational orders.</div>',
        unsafe_allow_html=True
    )

    # Core Metrics Cards
    kpis = query_df(f"""
    SELECT
        COUNT(DISTINCT order_id) FILTER (WHERE status = 'Delivered') AS delivered_orders,
        COUNT(DISTINCT order_id) AS all_orders,
        COUNT(DISTINCT customer_id) FILTER (WHERE status = 'Delivered') AS active_buyers,
        (SELECT COUNT(*) FROM customers) AS total_registered_customers,
        ROUND(COALESCE(SUM(unit_price * quantity * (1 - discount_pct/100.0)) FILTER (WHERE status = 'Delivered'), 0), 2) AS gross_revenue,
        ROUND(COALESCE(AVG(unit_price * quantity * (1 - discount_pct/100.0)) FILTER (WHERE status = 'Delivered'), 0), 2) AS aov,
        COALESCE(SUM(quantity) FILTER (WHERE status = 'Delivered'), 0) AS units_sold
    FROM orders
    WHERE 1=1 {DATE_FILTER}
    """).iloc[0]

    all_ord_cnt = int(kpis['all_orders'])
    del_ord_cnt = int(kpis['delivered_orders'])
    act_buy_cnt = int(kpis['active_buyers'])
    tot_reg_cnt = int(kpis['total_registered_customers'])
    fulfill_rate = (del_ord_cnt * 100.0 / all_ord_cnt) if all_ord_cnt > 0 else 0.0
    conversion_rate = (act_buy_cnt * 100.0 / tot_reg_cnt) if tot_reg_cnt > 0 else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.metric(
            "Delivered Orders",
            f"{del_ord_cnt:,}",
            help=f"{del_ord_cnt:,} fulfilled orders out of {all_ord_cnt:,} total orders placed ({fulfill_rate:.1f}% fulfillment rate)"
        )
        st.caption(f"{fulfill_rate:.1f}% of {all_ord_cnt:,} placed")
    with c2:
        st.metric(
            "Active Buyers",
            f"{act_buy_cnt:,}",
            help=f"{act_buy_cnt:,} buyers with delivered orders out of {tot_reg_cnt:,} registered customer accounts"
        )
        st.caption(f"{conversion_rate:.1f}% of {tot_reg_cnt:,} registered")
    with c3:
        st.metric(
            "Gross Revenue",
            f"₹{kpis['gross_revenue']:,.0f}",
            help="Realized revenue from delivered orders after customer discounts"
        )
        st.caption("Delivered sales (net of discount)")
    with c4:
        st.metric(
            "Avg Order Value",
            f"₹{kpis['aov']:,.0f}",
            help="Average realized revenue per delivered order"
        )
        st.caption("Per delivered order")
    with c5:
        st.metric(
            "Units Sold",
            f"{int(kpis['units_sold']):,}",
            help="Total merchandise units successfully delivered"
        )
        st.caption("Fulfilled merchandise units")

    st.markdown("---")

    # Monthly Trends and Category Revenue
    row1_c1, row1_c2 = st.columns([6, 4])
    with row1_c1:
        st.markdown("**Monthly Revenue Trend**")
        monthly_df = query_df(f"""
            SELECT 
                STRFTIME(order_date, '%Y-%m') AS month,
                ROUND(SUM(unit_price * quantity * (1 - discount_pct/100.0)), 2) AS revenue
            FROM orders
            WHERE status = 'Delivered' {DATE_FILTER}
            GROUP BY month
            ORDER BY month
        """)
        fig_trend = px.bar(
            monthly_df, x="month", y="revenue", text_auto='.2s',
            labels={"month": "Month", "revenue": "Revenue (₹)"},
            color_discrete_sequence=["#3B82F6"]
        )
        fig_trend.update_layout(
            plot_bgcolor="#FAFAFA", paper_bgcolor="white",
            margin=dict(t=20, b=40, l=40, r=20),
            xaxis=dict(tickangle=-45, type="category", fixedrange=False),
            yaxis=dict(gridcolor="#F1F5F9", rangemode="tozero", fixedrange=True)
        )
        fig_trend.update_traces(textposition="outside")
        st.plotly_chart(fig_trend, use_container_width=True)

    with row1_c2:
        st.markdown("**Revenue by Category**")
        cat_df = query_df(f"""
            SELECT p.category, ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct/100.0)), 2) AS revenue
            FROM orders o
            JOIN products p ON o.product_id = p.product_id
            WHERE o.status = 'Delivered' {DATE_FILTER_O}
            GROUP BY p.category
            ORDER BY revenue DESC
        """)
        fig_pie = px.pie(
            cat_df, names="category", values="revenue", hole=0.45,
            color_discrete_sequence=["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899", "#6366F1"]
        )
        fig_pie.update_layout(
            margin=dict(t=20, b=20, l=20, r=20),
            legend=dict(font=dict(size=11))
        )
        fig_pie.update_traces(textinfo="label+percent", textfont_size=11)
        st.plotly_chart(fig_pie, use_container_width=True)

    # Regional and Margin
    row2_c1, row2_c2 = st.columns(2)
    with row2_c1:
        st.markdown("**Regional Sales (Orders ⨝ Customers)**")
        reg_df = query_df(f"""
            SELECT c.region, ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct/100.0)), 2) AS revenue
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            WHERE o.status = 'Delivered' {DATE_FILTER_O}
            GROUP BY c.region
            ORDER BY revenue DESC
        """)
        fig_reg = px.bar(
            reg_df, x="region", y="revenue", color="region",
            text_auto='.2s',
            color_discrete_sequence=["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]
        )
        fig_reg.update_layout(
            showlegend=False,
            plot_bgcolor="#FAFAFA", paper_bgcolor="white",
            margin=dict(t=20, b=40, l=40, r=20),
            xaxis=dict(fixedrange=False),
            yaxis=dict(gridcolor="#F1F5F9", rangemode="tozero", fixedrange=True)
        )
        fig_reg.update_traces(textposition="outside")
        st.plotly_chart(fig_reg, use_container_width=True)

    with row2_c2:
        st.markdown("**Profit Margin by Category**")
        margin_df = query_df(f"""
            SELECT 
                p.category,
                ROUND((SUM(o.unit_price * o.quantity * (1 - o.discount_pct/100.0)) - SUM(p.cost * o.quantity)) 
                      / NULLIF(SUM(o.unit_price * o.quantity * (1 - o.discount_pct/100.0)), 0) * 100, 2) AS margin_pct
            FROM orders o
            JOIN products p ON o.product_id = p.product_id
            WHERE o.status = 'Delivered' {DATE_FILTER_O}
            GROUP BY p.category
            ORDER BY margin_pct DESC
        """)
        fig_margin = px.bar(
            margin_df, x="margin_pct", y="category", orientation="h",
            color="margin_pct", color_continuous_scale=["#DCFCE7", "#16A34A"],
            text="margin_pct"
        )
        fig_margin.update_layout(
            plot_bgcolor="#FAFAFA", paper_bgcolor="white",
            margin=dict(t=20, b=40, l=40, r=20),
            xaxis=dict(gridcolor="#F1F5F9", title="Margin %", rangemode="tozero", fixedrange=True),
            yaxis=dict(title=""),
            coloraxis_showscale=False
        )
        fig_margin.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        st.plotly_chart(fig_margin, use_container_width=True)

# ═════════════════════════════════════════════════════════════════════════════
# 2. SQL WORKBENCH
# ═════════════════════════════════════════════════════════════════════════════
elif nav == "SQL Workbench":
    st.markdown('<div class="page-title">SQL Workbench</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-desc">Execute joins, aggregations, window functions, and analytical queries '
        'directly on DuckDB. Select a preset from the sidebar or write your own.</div>',
        unsafe_allow_html=True
    )

    query_to_load = PRESETS.get(preset_choice, "SELECT * FROM orders LIMIT 10;")
    if preset_choice == "-- Select a preset query --":
        query_to_load = "SELECT * FROM orders LIMIT 10;"

    sql_input = st.text_area("SQL Editor", value=query_to_load, height=190)

    c_run, c_space = st.columns([2, 8])
    with c_run:
        exec_btn = st.button("Execute", type="primary", use_container_width=True)

    if exec_btn:
        try:
            t0 = time.perf_counter()
            res_df = query_df(sql_input)
            t_ms = (time.perf_counter() - t0) * 1000

            st.success(f"Returned **{len(res_df):,} rows** in **{t_ms:.1f} ms**")
            st.dataframe(res_df, use_container_width=True)

            csv_data = res_df.to_csv(index=False).encode('utf-8')
            st.download_button("Export CSV", csv_data, "query_result.csv", "text/csv")
        except Exception as e:
            st.error(f"SQL Error: {e}")

# ═════════════════════════════════════════════════════════════════════════════
# 3. TARGET VS ACTUAL (Parquet Cross-Format Join)
# ═════════════════════════════════════════════════════════════════════════════
elif nav == "Target vs Actual":
    st.markdown(
        '<div class="page-title">Target vs Actual Revenue</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="page-desc">Cross-format OLAP join: operational orders (loaded from CSV) '
        'matched against monthly targets (loaded from Parquet). DuckDB joins both formats in-memory '
        'with zero ETL overhead.</div>',
        unsafe_allow_html=True
    )

    tgt_query = """
    WITH actuals AS (
        SELECT
            STRFTIME(o.order_date, '%Y-%m') AS month,
            p.category,
            ROUND(SUM(o.unit_price * o.quantity * (1 - o.discount_pct / 100.0)), 2) AS actual_sales,
            SUM(o.quantity) AS actual_units
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE o.status = 'Delivered'
        GROUP BY month, p.category
    )
    SELECT
        a.month,
        a.category,
        a.actual_sales,
        a.actual_units,
        t.sales_target,
        t.units_target,
        ROUND(a.actual_sales - t.sales_target, 2) AS variance,
        ROUND(a.actual_sales * 100.0 / NULLIF(t.sales_target, 0), 2) AS achievement_pct
    FROM actuals a
    JOIN monthly_targets t ON a.month = t.month AND a.category = t.category
    ORDER BY a.month, a.category;
    """
    df_compare = query_df(tgt_query)

    if df_compare.empty:
        st.warning("No matching data found between orders and monthly targets.")
    else:
        # Filter controls
        f_col1, f_col2 = st.columns([1, 1])
        with f_col1:
            all_cats = ["All Categories (Combined)"] + sorted(df_compare["category"].unique().tolist())
            picked_cat = st.selectbox("Category Scope", all_cats, index=0)
        with f_col2:
            year_choices = ["All (2024 – Oct 2026)", "2024", "2025", "2026"]
            picked_year = st.selectbox("Filter Year", year_choices, index=0)

        # Apply Year Filter
        filtered_df = df_compare.copy()
        if picked_year != "All (2024 – Oct 2026)":
            filtered_df = filtered_df[filtered_df["month"].str.startswith(picked_year)]

        # Prepare timeline dataset
        if picked_cat == "All Categories (Combined)":
            timeline_df = filtered_df.groupby("month", as_index=False).agg({
                "actual_sales": "sum",
                "sales_target": "sum",
                "actual_units": "sum",
                "units_target": "sum"
            })
            timeline_df["variance"] = timeline_df["actual_sales"] - timeline_df["sales_target"]
            timeline_df["achievement_pct"] = (
                timeline_df["actual_sales"] * 100.0 / timeline_df["sales_target"].replace(0, pd.NA)
            ).round(2)
            active_cat_label = "All Categories"
        else:
            timeline_df = filtered_df[filtered_df["category"] == picked_cat].copy()
            active_cat_label = picked_cat

        # KPI Summary Cards
        tot_target = timeline_df["sales_target"].sum()
        tot_actual = timeline_df["actual_sales"].sum()
        tot_var = tot_actual - tot_target
        tot_ach = (tot_actual * 100.0 / tot_target) if tot_target > 0 else 0.0

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Total Target", f"₹{tot_target:,.0f}")
        with m2:
            st.metric("Total Actual", f"₹{tot_actual:,.0f}")
        with m3:
            st.metric("Net Variance", f"₹{tot_var:+,.0f}", delta=f"{tot_var:+,.0f}")
        with m4:
            st.metric("Achievement Rate", f"{tot_ach:.1f}%")

        st.markdown("---")

        # Tabs for diverse analytical perspectives
        tab_timeline, tab_by_cat, tab_table = st.tabs([
            "Monthly Timeline (Target vs Actual)",
            "Category Breakdown",
            "Performance Data Table"
        ])

        # ── TAB 1: Monthly Timeline ───────────────────────────────────────────
        with tab_timeline:
            st.markdown(
                f"**Monthly Performance vs Targets: {active_cat_label} ({picked_year})**"
            )

            # Build high-contrast grouped bar chart with anchored zero-baseline
            fig_timeline = go.Figure()

            # Target Bar (Sleek slate-grey with solid border for guaranteed contrast)
            fig_timeline.add_trace(go.Bar(
                x=timeline_df["month"],
                y=timeline_df["sales_target"],
                name="Sales Target (Parquet)",
                marker=dict(
                    color="#94A3B8",
                    line=dict(color="#475569", width=1.5)
                ),
                text=[f"₹{v/1e6:.2f}M" if v >= 1e6 else f"₹{v/1e3:.0f}k" for v in timeline_df["sales_target"]],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Target: ₹%{y:,.2f}<extra></extra>"
            ))

            # Actual Sales Bar (Vibrant royal blue)
            fig_timeline.add_trace(go.Bar(
                x=timeline_df["month"],
                y=timeline_df["actual_sales"],
                name="Actual Sales (Orders)",
                marker=dict(
                    color="#2563EB",
                    line=dict(color="#1D4ED8", width=1.5)
                ),
                text=[f"₹{v/1e6:.2f}M" if v >= 1e6 else f"₹{v/1e3:.0f}k" for v in timeline_df["actual_sales"]],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Actual Sales: ₹%{y:,.2f}<extra></extra>"
            ))

            # Robust layout ensuring zooming never clips or hides the grey bar
            fig_timeline.update_layout(
                barmode="group",
                bargap=0.22,
                bargroupgap=0.08,
                plot_bgcolor="#FAFAFA",
                paper_bgcolor="white",
                margin=dict(t=45, b=40, l=60, r=20),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="center",
                    x=0.5,
                    font=dict(size=12, color="#1E293B"),
                    itemclick="toggle",
                    itemdoubleclick=False
                ),
                xaxis=dict(
                    title="Month",
                    tickangle=-45,
                    type="category",
                    fixedrange=False
                ),
                yaxis=dict(
                    title="Amount (₹)",
                    rangemode="tozero",
                    fixedrange=True,
                    gridcolor="#F1F5F9"
                ),
                height=520
            )
            st.plotly_chart(fig_timeline, use_container_width=True)

        # ── TAB 2: Category Breakdown ─────────────────────────────────────────
        with tab_by_cat:
            # Month selector for category breakdown
            available_months = ["All Selected Months"] + sorted(filtered_df["month"].unique().tolist())
            chosen_mo = st.selectbox("Inspect Month", available_months, index=0)

            if chosen_mo == "All Selected Months":
                cat_chart_df = filtered_df.groupby("category", as_index=False).agg({
                    "actual_sales": "sum",
                    "sales_target": "sum"
                })
            else:
                cat_chart_df = filtered_df[filtered_df["month"] == chosen_mo].copy()

            fig_cat = go.Figure()
            fig_cat.add_trace(go.Bar(
                x=cat_chart_df["category"],
                y=cat_chart_df["sales_target"],
                name="Sales Target (Parquet)",
                marker=dict(color="#94A3B8", line=dict(color="#475569", width=1.5)),
                text=[f"₹{v/1e6:.2f}M" if v >= 1e6 else f"₹{v/1e3:.0f}k" for v in cat_chart_df["sales_target"]],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Target: ₹%{y:,.2f}<extra></extra>"
            ))
            fig_cat.add_trace(go.Bar(
                x=cat_chart_df["category"],
                y=cat_chart_df["actual_sales"],
                name="Actual Sales (Orders)",
                marker=dict(color="#2563EB", line=dict(color="#1D4ED8", width=1.5)),
                text=[f"₹{v/1e6:.2f}M" if v >= 1e6 else f"₹{v/1e3:.0f}k" for v in cat_chart_df["actual_sales"]],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Actual Sales: ₹%{y:,.2f}<extra></extra>"
            ))
            fig_cat.update_layout(
                barmode="group",
                bargap=0.25,
                bargroupgap=0.08,
                plot_bgcolor="#FAFAFA",
                paper_bgcolor="white",
                margin=dict(t=45, b=40, l=60, r=20),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="center",
                    x=0.5,
                    font=dict(size=12, color="#1E293B"),
                    itemclick="toggle",
                    itemdoubleclick=False
                ),
                xaxis=dict(title="Category", fixedrange=False),
                yaxis=dict(title="Amount (₹)", rangemode="tozero", fixedrange=True, gridcolor="#F1F5F9"),
                height=500
            )
            st.plotly_chart(fig_cat, use_container_width=True)

        # ── TAB 3: Data Table ─────────────────────────────────────────────────
        with tab_table:
            st.markdown("**Target vs Actual Performance Ledger**")
            table_display = filtered_df if picked_cat == "All Categories (Combined)" else filtered_df[filtered_df["category"] == picked_cat]
            summary_cols = ["month", "category", "actual_sales", "sales_target", "variance", "achievement_pct"]
            
            st.dataframe(
                table_display[summary_cols].style.format({
                    "actual_sales": "₹{:,.0f}",
                    "sales_target": "₹{:,.0f}",
                    "variance": "₹{:,.0f}",
                    "achievement_pct": "{:.1f}%"
                }),
                use_container_width=True,
                height=450
            )

            # Export button
            csv_exp = table_display[summary_cols].to_csv(index=False).encode('utf-8')
            st.download_button(
                "Export Performance Data (CSV)",
                csv_exp,
                "target_vs_actual_performance.csv",
                "text/csv"
            )

# ═════════════════════════════════════════════════════════════════════════════
# 4. DATABASE & SCHEMA EXPLORER
# ═════════════════════════════════════════════════════════════════════════════
elif nav == "Schema Explorer":
    st.markdown('<div class="page-title">Schema Explorer</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-desc">Browse DuckDB tables, inspect column types, and preview sample rows.</div>',
        unsafe_allow_html=True
    )

    tables_df = query_df("SHOW TABLES")
    selected_tbl = st.selectbox("Table", tables_df['name'].tolist())

    if selected_tbl:
        cnt = query_df(f"SELECT COUNT(*) FROM {selected_tbl}").iloc[0, 0]
        st.caption(f"{cnt:,} rows")

        t1, t2 = st.tabs(["Schema", "Preview (20 rows)"])
        with t1:
            st.dataframe(query_df(f"DESCRIBE {selected_tbl}"), use_container_width=True)
        with t2:
            st.dataframe(query_df(f"SELECT * FROM {selected_tbl} LIMIT 20"), use_container_width=True)
