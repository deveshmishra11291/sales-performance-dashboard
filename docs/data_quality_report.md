# Data Quality & Reconciliation Report

## 1. Source & Cross-Layer Reconciliation
- **Source Dataset:** Retail Superstore Sales CSV (`data/raw_sales.csv`)
- **Raw Row Count:** `9,820` (9,800 valid records + 20 injected edge-case test records)
- **Cleaned Row Count:** `9,800`
- **Cleaned Total Sales:** `$7,937,045.99`
- **Distinct Orders:** `4,886`
- **Average Order Value (AOV):** `$1,624.45`
- **Date Range:** `2015-01-04` to `2018-12-30`
- **Cross-Layer Variance (CSV vs. SQL Star Schema vs. Dashboard JSON):** `0.0000%` (passes `< 0.1%` threshold)

## 2. Cleaning Rules & Key Test Cases Verified (`tests/test_etl.py`)
1. **Date Format Errors (`dropped_invalid_dates = 5`):** Parsed `Order Date` (`DD/MM/YYYY`) using `pd.to_datetime(..., dayfirst=True, errors="coerce")` and dropped unparseable strings (`32/13/2018`, `invalid-date`, `2018-99-99`, blank, `N/A`).
2. **Null Mandatory Keys (`dropped_missing_keys = 5`):** Dropped rows missing `order_id`, `product_name`, `sales`, `region`, or `category`.
3. **Duplicate Removal (`dropped_duplicates = 5`):** Removed exact duplicate rows via `drop_duplicates()`.
4. **Negative & Zero Amounts (`dropped_non_positive_sales = 5`):** Filtered out non-positive `sales <= 0` records.
5. **Encoding & Header Standardization:** Normalized all 18 headers to `snake_case`, added `year_month` (`YYYY-MM`), and stripped UTF-8 / non-breaking spaces (`\u00a0`) to prevent character mojibake.
