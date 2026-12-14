# Power BI Deliverable (`PBIR / PBIP` + DAX Measures)

> **Platform Note:** Power BI Desktop is a Windows-only application and cannot natively compile a binary `.pbix` file on macOS. This folder provides the **Power BI Project (`PBIP` / `PBIR`)** report specification matching the 1920x1080 11-visual layout (5 KPI cards, 3 slicers, 3 charts) along with the exact DAX measures and Power Query connection steps to export a `.pbix` file on Windows.

## 11 Visuals on Page 1 (`1920 x 1080`)
- **5 KPI Cards (`cardVisual`):** `Total Sales`, `Total Orders`, `Avg Order Value`, `Top Region`, `Top Category`
- **3 Slicers (`slicer`):** `dim_region[region_name]`, `dim_product[category]`, `fact_sales[order_date].[Year]`
- **3 Charts:**
  - `lineChart`: Monthly Sales Trend (`year_month` vs `Total Sales`)
  - `barChart`: Top 10 Products by Sales (`product_name` Top 10 filter by `Total Sales`)
  - `clusteredColumnChart`: Sales by Region & Category (`region_name` + `category` legend)

## Core DAX Measures
```dax
Total Sales = SUM(fact_sales[sales])

Total Orders = DISTINCTCOUNT(fact_sales[order_id])

Avg Order Value = DIVIDE([Total Sales], [Total Orders], 0)

Top Region =
MAXX(
    TOPN(1, VALUES(dim_region[region_name]), [Total Sales], DESC),
    dim_region[region_name]
)

Top Category =
MAXX(
    TOPN(1, VALUES(dim_product[category]), [Total Sales], DESC),
    dim_product[category]
)
```

## Opening & Saving as `.pbix` on Windows
1. Open **Power BI Desktop** on Windows and enable **Power BI Project (.pbip) save option** under *Options -> Preview features*.
2. Load `data/cleaned_sales.csv` (or connect to Oracle DB tables `fact_sales`, `dim_product`, `dim_region`).
3. Create the 5 DAX measures above and place the 11 visuals defined in `sales_dashboard.Report/definition/pages/ReportSectionPage1/page.json`.
4. Save as `powerbi/sales_dashboard.pbix`.
