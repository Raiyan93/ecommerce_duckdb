# ISE-2 Data Engineering Combined Case Study: Distributed File Systems & E-Commerce Sales Analytics using DuckDB

**SIES Graduate School of Technology · Department of Artificial Intelligence & Data Science**  
**Course:** Data Engineering (TE AIDS – Semester V – G Division)  
**Guided By:** Dr. Neethu Anna Sabu, Assistant Professor  

---

## 📌 Executive Summary & Submission Overview

This repository and document package provides the complete, unified deliverables for **ISE-2 Case Study Evaluation**:
1. **Theory Case Study (Topic 9 · Unit 05 - Distributed Data Processing)**:  
   *Distributed File Systems (HDFS, GFS, and Amazon S3: Architecture, Data Flow, and Trade-off Comparison)*
2. **Practical Case Study (Topic 11 · Unit 06 - Modern OLAP Engines)**:  
   *E-Commerce Sales Analytics using DuckDB (In-Process OLAP Engine, Columnar Parquet, Star Schema, and Interactive SQL Workbench)*

Both case studies have been merged into a single slide deck and exported to PDF, following the presentation structure and aesthetic guidelines set by the reference submission (`DAG+DUCKDB.pptx`):
- **Merged Presentation (.pptx)**: `Distributed_File_Systems_and_DuckDB_Case_Study.pptx`
- **Merged Presentation (.pdf)**: `Distributed_File_Systems_and_DuckDB_Case_Study.pdf`

---

## 📂 Repository File Directory & Roles

```text
ecommerce_duckdb/
├── data/
│   ├── customers.csv              # 1,050 customers across North, South, East, West, Central
│   ├── products.csv               # 105 products across 7 categories with margins
│   ├── orders.csv                 # 19,000 orders (Fact table with timestamps, quantities, status)
│   ├── returns.csv                # 600 return logs with refund reasons and amounts
│   ├── monthly_targets.parquet    # Columnar monthly sales targets (ZSTD compressed)
│   └── orders.parquet             # Compressed columnar order dataset for benchmark
├── screenshots/                   # High-resolution screenshots of all demo figures
│   ├── fig1_schema_ingestion.png  # Figure 1: Ingestion & Schema Explorer
│   ├── fig2_schema_structure.png  # Figure 2: Column types & relational schema
│   ├── fig3_kpi_cards.png         # Figure 3: Core KPI summary metrics
│   ├── fig4_monthly_trend.png     # Figure 4: Monthly revenue time-series & seasonal surge
│   ├── fig5_category_share.png    # Figure 5: Revenue by category donut chart
│   ├── fig6_sql_workbench.png     # Figure 6: SQL Workbench execution & latency
│   ├── fig7_target_actual.png     # Figure 7: Parquet vs CSV Target vs Actual comparison
│   ├── fig8_returns_breakdown.png # Figure 8: Returns & profit margin analysis
│   └── fig9_speed_benchmark.png   # Figure 9: Speed and compression benchmark card
├── app.py                         # Interactive Streamlit Web UI & Live SQL Workbench
├── analytics.py                   # Core analytical script implementing all 5 syllabus tasks
├── benchmark.py                   # Performance speed test (CSV vs Parquet vs DuckDB)
├── generate_data.py               # Synthetic realistic e-commerce dataset generator
├── transform.py                   # Data transformation & view creation scripts
├── ecommerce.duckdb               # Persistent DuckDB database file (tables + indexes)
├── Distributed_File_Systems_and_DuckDB_Case_Study.pptx # Combined presentation deck
└── Distributed_File_Systems_and_DuckDB_Case_Study.pdf  # Final presentation PDF
```

---

## 📸 Required Screenshots & Figures (What to Upload / Include)

As demonstrated in the evaluation rubric and the reference format (`DAG+DUCKDB.pdf`), the practical case study requires structured evidence figures capturing the pipeline, database schema, analytical execution, and benchmarks.

Below is the complete catalog of required figures:

| Figure # | Title & Topic | Source / View | Key Information Captured |
| :---: | :--- | :--- | :--- |
| **Figure 1** | **Dataset Ingestion & Loading** | `Schema Explorer` | Ingestion of `customers.csv`, `products.csv`, `orders.csv`, and `monthly_targets.parquet` using `read_csv_auto()` and `read_parquet()` with automatic schema inference and zero ETL overhead. |
| **Figure 2** | **Relational Schema Inspection** | `Schema Explorer` | Inspection of field datatypes (`VARCHAR`, `DOUBLE`, `DATE`), column nullability, and primary/foreign key relationships across the star schema. |
| **Figure 3** | **Core Business KPI Dashboard** | `Sales Metrics` | Real-time aggregate KPIs: **13,306 Delivered Orders** (70.0% fulfillment), **1,023 Active Buyers**, **₹245.4M Gross Delivered Revenue**, and **₹18,447 Average Order Value (AOV)**. |
| **Figure 4** | **Monthly Revenue & Volume Trend** | `Sales Metrics` | Monthly revenue progression highlighting seasonal peaks (Diwali / Q4 surge) and weekend volume variations using DuckDB date truncation. |
| **Figure 5** | **Revenue Share by Category & Region** | `Sales Metrics` | Market share distribution showing **Electronics (56.5%)** and **Home & Garden (18.6%)** leading revenues, coupled with sales performance across 5 geographical zones. |
| **Figure 6** | **SQL Workbench & Query Execution** | `SQL Workbench` | Live SQL query execution editor featuring DuckDB's vectorized engine returning results with execution timing badge (**sub-millisecond to ~4 ms**). |
| **Figure 7** | **Target vs Actual (Cross-Format OLAP)** | `Target vs Actual` | In-memory cross-format join between CSV operational orders and Parquet sales targets, visualizing quota achievement rate (**116.3%**). |
| **Figure 8** | **Returns & Customer Value (CLV)** | `Sales Metrics` | Analysis of return rates by category and RFM customer segmentation identifying "Champion" buyers generating over 60% of total revenue. |
| **Figure 9** | **Storage & Latency Benchmark** | `benchmark.py` | Benchmark comparison proving Parquet achieves **86.2% disk storage reduction** and DuckDB in-memory table executes **82.6x faster** than unindexed CSV scans. |

---

## 🎯 Syllabus Task Coverage (Topic 11: E-Commerce Sales Analytics using DuckDB)

The practical case study directly addresses every task specified in the departmental syllabus:

### Task 1: Load CSV / Parquet Files
- DuckDB connects directly to disk files without needing a client-server daemon or ETL ingestion pipeline.
- Implemented using:
  ```sql
  -- Automatic schema inference from CSV
  CREATE TABLE orders AS SELECT * FROM read_csv_auto('data/orders.csv');

  -- Native columnar Parquet reading with zero copy
  CREATE TABLE monthly_targets AS SELECT * FROM read_parquet('data/monthly_targets.parquet');
  ```

### Task 2: Perform SQL Queries
- Filtering by order status (`Delivered`, `Cancelled`, `Returned`).
- Deriving net revenue columns applying item discounts:
  $$\text{Net Revenue} = \text{Unit Price} \times \text{Quantity} \times \left(1 - \frac{\text{Discount \%}}{100}\right)$$
- Temporal filtering across fiscal quarters and seasonal promotional periods.

### Task 3: Calculate Sales Metrics
- **Gross Delivered Revenue**: Aggregate net monetary yield from fulfilled orders.
- **Average Order Value (AOV)**: Revenue per delivered basket size.
- **Monthly Revenue Trajectory**: Tracking sales trends across months using `YEAR(order_date)` and `MONTH(order_date)`.
- **Customer Lifetime Value (CLV)**: Cumulative spending per customer account.

### Task 4: Multi-Table Joins & Aggregations
- **Star Schema Relational Join**:
  ```sql
  SELECT p.category, SUM(o.quantity) AS units, ROUND(SUM(net_revenue), 2) AS revenue
  FROM orders o
  JOIN products p ON o.product_id = p.product_id
  JOIN customers c ON o.customer_id = c.customer_id
  WHERE o.status = 'Delivered'
  GROUP BY p.category
  ORDER BY revenue DESC;
  ```
- Advanced analytical aggregations using `ROLLUP` for hierarchical summaries (Region $\rightarrow$ Category $\rightarrow$ Product).
- Window functions for market share: `ROUND(revenue * 100.0 / SUM(revenue) OVER(), 2) AS market_share_pct`.

### Task 5: Generate Business Insights
- **Cross-Format Target Matching**: In-memory join connecting operational CSV orders to analytical Parquet targets without external ETL.
- **Payment Method Risk Profiling**: Demonstrates that Cash on Delivery (COD) suffers significantly higher cancellation rates compared to prepaid UPI transactions.
- **RFM Customer Segmentation**: Segmenting customers using SQL `NTILE()` to prioritize VIP Champions.

---

## ⚡ Performance Benchmark Results

Tests run on local development environment (Windows x64 · 19,000 Order Fact Dataset · 5-run median):

| Metric | Raw CSV File | Columnar Parquet (ZSTD) | DuckDB In-Memory Table | Improvement Factor |
| :--- | :---: | :---: | :---: | :---: |
| **Disk File Size** | 1.14 MB | **0.16 MB** | 2.26 MB (6 tables + idx) | **86.2% Storage Reduction** |
| **Analytical Scan Latency** | 215.65 ms | **4.62 ms** | **2.61 ms** | **82.6x Speedup** |
| **Compression Ratio** | 1.0x (baseline) | **7.1x smaller** | — | Column-oriented encoding |
| **Memory Footprint** | Large (string parsing) | Minimal (dictionary encoded) | In-process vectorized buffer | Zero serialization penalty |

### Why DuckDB & Parquet Outperform Traditional Databases
1. **Column Projection**: DuckDB only reads columns referenced in the `SELECT` and `WHERE` clauses, completely skipping unused columns on disk.
2. **SIMD Vectorized Execution**: Queries process data in vectors of 2,048 values within CPU L1/L2 cache, eliminating row-by-row interpretative overhead.
3. **Zero Server Overhead**: Embedded in-process directly within Python, eliminating network TCP serialization and socket bottlenecks.

---

## 🖥️ How to Run the Demo Locally

### Prerequisites
- Python 3.10+ (tested on Python 3.13)
- Required packages: `pip install duckdb streamlit pandas pyarrow plotly pillow`

### 1. Generate Datasets (CSV & Parquet)
```powershell
cd "D:\ecommerce_duckdb"
python generate_data.py
```

### 2. Run Headless Core Analytics (Console Verification)
```powershell
python analytics.py
```

### 3. Launch Interactive Streamlit Web UI & SQL Workbench
```powershell
python -m streamlit run app.py --server.port 8501
```
Open your browser at `http://localhost:8501`.

### 4. Run Speed & Storage Benchmark
```powershell
python benchmark.py
```

---

## 📋 Combined Presentation Slide Structure (18 Slides)

| Slide # | Section | Title | Key Contents |
| :---: | :--- | :--- | :--- |
| **1** | Unit 5: Theory | **Cover: Distributed File Systems** | Topic 9 · Team Members · Guide Dr. Neethu Anna Sabu |
| **2** | Unit 5: Theory | **Introduction to Distributed File Systems** | Transparent single namespace, scalability, fault tolerance |
| **3** | Unit 5: Theory | **Need for Distributed File Systems** | Scale-out vs scale-up, hardware failure, I/O bottlenecks |
| **4** | Unit 5: Theory | **HDFS Overview** | 128 MB blocks, 3x replication, WORM model, commodity nodes |
| **5** | Unit 5: Theory | **HDFS Architecture** | NameNode (metadata) vs DataNodes (blocks), data flow |
| **6** | Unit 5: Theory | **HDFS Read & Write Process** | Pipelined block writes, localized reads, checksum validation |
| **7** | Unit 5: Theory | **HDFS vs Google File System (GFS)** | Master vs NameNode, chunk sizes (64 MB vs 128 MB) |
| **8** | Unit 5: Theory | **HDFS vs Amazon S3** | Locality-coupled on-prem cluster vs Decoupled cloud lake |
| **9** | Unit 5: Theory | **Real-world Applications & Use Cases** | Evolution: Hadoop batch $\rightarrow$ Cloud lakes $\rightarrow$ Lakehouses |
| **10** | Unit 5: Theory | **Key Findings & Conclusion** | Workload matching: locality vs elastic storage |
| **11** | Transition | **Theory Summary & Transition** | Bridges distributed storage to in-process OLAP engines |
| **12** | Unit 6: Practical | **Cover: E-Commerce Sales Analytics** | Topic 11 · Presenter roles (Architecture, Pipeline, Metrics, Insights) |
| **13** | Unit 6: Practical | **Practical Overview** | Objective, Dataset, Tools, Key Tasks, and Workflow |
| **14** | Unit 6: Practical | **Code & Explanation: Part 1** | **Figure 1** (Ingestion) & **Figure 2** (Relational Schema) |
| **15** | Unit 6: Practical | **Code & Explanation: Part 2** | **Figure 3** (KPI Dashboard) & **Figure 4** (Monthly Trends) |
| **16** | Unit 6: Practical | **Code & Explanation: Part 3** | **Figure 5** (Category Share) & **Figure 6** (SQL Workbench) |
| **17** | Unit 6: Practical | **Code & Explanation: Part 4** | **Figure 7** (Target vs Actual), **Figure 8** (Returns), **Figure 9** (Benchmark) |
| **18** | Conclusion | **Thank You & Q&A** | Summary citation & SIES GST Department of AIDS |

---

## 🏆 Submission Deliverables Checklist

- [x] **Combined Presentation (.pptx)**: `Distributed_File_Systems_and_DuckDB_Case_Study.pptx`
- [x] **Combined Presentation (.pdf)**: `Distributed_File_Systems_and_DuckDB_Case_Study.pdf`
- [x] **All 9 Figures Exported**: `screenshots/fig1_schema_ingestion.png` through `fig9_speed_benchmark.png`
- [x] **Working Python Code**: `app.py`, `analytics.py`, `generate_data.py`, `benchmark.py`
- [x] **Documentation**: Complete `README.md` with mapping to syllabus and evaluation criteria.
