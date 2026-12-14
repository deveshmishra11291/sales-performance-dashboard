# Sales Performance Dashboard

**Live Interactive Dashboard:** https://sales-performance-dashboard-dusky-two.vercel.app/  
**GitHub Repository:** https://github.com/deveshmishra11291/sales-performance-dashboard

End-to-end retail sales analytics pipeline and interactive reporting system: Python (`pandas`) ETL cleansing & reconciliation, Oracle SQL star schema & window analytics, Power BI (`PBIR`/`PBIP`) visual specification, and a React + Vite + Recharts interactive web dashboard deployed on Vercel.

## Problem Statement
Analyze 4 years of US retail sales transactions (`2015-01-04` through `2018-12-30`) to track monthly revenue trends, regional performance, category revenue mix, and top-selling products while reconciling row counts and dollar totals identically across CSV, SQL star schema, Power BI, and the React web dashboard.

## Reconciled KPI Summary
- **Total Sales:** `$7,937,045.99` (sum of valid `sales > 0`)
- **Total Orders:** `4,886` (count of distinct `order_id`)
- **Average Order Value (AOV):** `$1,624.45` (`Total Sales / Total Orders`)
- **Top Region:** `West` (`$2,571,197.90` / `32.39%` share)
- **Top Category:** `Technology` (`$4,717,777.27` / `59.44%` share)

## Tech Stack
- **Data Engineering & ETL:** Python 3.13 (`pandas`, `pytest`)
- **Database & Analytics:** Oracle SQL (3-table Star Schema DDL, `vw_monthly_sales` running total view, `RANK()` Top-N & regional share window functions)
- **Web Dashboard:** React 19, Vite 6, Recharts 3
- **BI Reporting:** Power BI PBIR/PBIP specification & DAX measures (`powerbi/`)

## Project Structure
- `data/` — Raw retail CSV (`raw_sales.csv`, 9,820 rows including 20 test anomalies) and cleaned CSV (`cleaned_sales.csv`, 9,800 rows)
- `python/` — `generate_dataset.py` (synthetic dataset generator) and `clean_sales.py` (ETL, cleansing, reconciliation, CSV & JSON export)
- `sql/` — `01_ddl.sql` (Oracle SQL Star Schema DDL) and `02_analysis_queries.sql` (views, `RANK()`, regional/category aggregations, slicer checks)
- `tests/` — `test_etl.py` (`pytest` verification of null/duplicate/negative/date test cases & CSV-SQL-JSON reconciliation)
- `dashboard/` — Vite + React + Recharts interactive dashboard
- `powerbi/` — Power BI PBIR/PBIP visual definition & DAX guide
- `docs/` — Data quality report, star schema ER diagram, executive insights summary, screenshots, and Project Dossier PDF report

## Run Locally
1. Clean & reconcile data:
   ```bash
   venv/bin/python python/clean_sales.py
   ```
2. Run automated ETL & SQL reconciliation tests:
   ```bash
   venv/bin/pytest -v
   ```
3. Start interactive React dashboard:
   ```bash
   cd dashboard && npm install && npm run dev
   ```
