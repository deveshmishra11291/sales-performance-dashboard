-- Oracle SQL Analytical & Reconciliation Queries

-- 1. Executive KPI Reconciliation
SELECT
    COUNT(*)                                        AS total_rows,
    COUNT(DISTINCT order_id)                        AS total_orders,
    ROUND(SUM(sales), 2)                            AS total_sales,
    ROUND(SUM(sales) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM fact_sales;

-- 2. Monthly Sales Trend + Cumulative Running Total View
CREATE OR REPLACE VIEW vw_monthly_sales AS
SELECT
    TO_CHAR(order_date, 'YYYY-MM') AS year_month,
    ROUND(SUM(sales), 2)           AS monthly_sales,
    ROUND(
        SUM(SUM(sales)) OVER (ORDER BY TO_CHAR(order_date, 'YYYY-MM')),
        2
    ) AS running_total
FROM fact_sales
GROUP BY TO_CHAR(order_date, 'YYYY-MM')
ORDER BY year_month;

-- 3. Top 10 Products by Cumulative Revenue using RANK()
SELECT *
FROM (
    SELECT
        p.product_name,
        p.category,
        ROUND(SUM(f.sales), 2)                           AS total_sales,
        RANK() OVER (ORDER BY SUM(f.sales) DESC)         AS sales_rank
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.product_name, p.category
)
WHERE sales_rank <= 10;

-- 4. Regional Performance & Share
SELECT
    r.region_name,
    COUNT(*)                                                    AS row_count,
    COUNT(DISTINCT f.order_id)                                  AS orders,
    ROUND(SUM(f.sales), 2)                                      AS total_sales,
    ROUND(100 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (), 2)    AS sales_share_pct
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region_name
ORDER BY total_sales DESC;

-- 5. Category Revenue Mix
SELECT
    p.category,
    COUNT(*)                                                    AS row_count,
    ROUND(SUM(f.sales), 2)                                      AS total_sales,
    ROUND(100 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (), 2)    AS sales_share_pct
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.category
ORDER BY total_sales DESC;

-- 6. Region & Year Slicer Verification Query (e.g., Region = 'West', Year = '2018')
SELECT
    COUNT(DISTINCT f.order_id)                        AS west_2018_orders,
    ROUND(SUM(f.sales), 2)                            AS west_2018_sales,
    ROUND(SUM(f.sales) / COUNT(DISTINCT f.order_id), 2) AS west_2018_aov
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
WHERE r.region_name = 'West'
  AND TO_CHAR(f.order_date, 'YYYY') = '2018';
