"""Automated ETL, data-quality, and cross-layer reconciliation tests."""

import json
import os
import sqlite3
import sys

import pandas as pd

sys.path.insert(0, os.path.abspath("python"))
from clean_sales import clean_sales_dataframe  # noqa: E402


def test_cleaning_key_test_cases():
    """Verify null rows, duplicates, negative/zero sales, date errors, and NBSP handling."""
    sample = pd.DataFrame(
        [
            # Valid row with NBSP character
            {
                "Row ID": 1,
                "Order ID": "CA-2018-100001",
                "Order Date": "15/11/2018",
                "Region": "West",
                "Category": "Technology",
                "Product Name": "Logitech\u00a0P710e Speakerphone",
                "Sales": "250.50",
            },
            # Exact duplicate of row 1
            {
                "Row ID": 1,
                "Order ID": "CA-2018-100001",
                "Order Date": "15/11/2018",
                "Region": "West",
                "Category": "Technology",
                "Product Name": "Logitech\u00a0P710e Speakerphone",
                "Sales": "250.50",
            },
            # Null Order ID
            {
                "Row ID": 2,
                "Order ID": "",
                "Order Date": "16/11/2018",
                "Region": "East",
                "Category": "Furniture",
                "Product Name": "Office Chair",
                "Sales": "400.00",
            },
            # Negative amount
            {
                "Row ID": 3,
                "Order ID": "CA-2018-100002",
                "Order Date": "17/11/2018",
                "Region": "South",
                "Category": "Office Supplies",
                "Product Name": "Paper",
                "Sales": "-45.00",
            },
            # Zero amount
            {
                "Row ID": 4,
                "Order ID": "CA-2018-100003",
                "Order Date": "18/11/2018",
                "Region": "Central",
                "Category": "Office Supplies",
                "Product Name": "Binders",
                "Sales": "0",
            },
            # Malformed date
            {
                "Row ID": 5,
                "Order ID": "CA-2018-100004",
                "Order Date": "32/13/2018",
                "Region": "West",
                "Category": "Technology",
                "Product Name": "Copier",
                "Sales": "900.00",
            },
        ]
    )

    cleaned, report = clean_sales_dataframe(sample)
    assert len(cleaned) == 1
    assert report.dropped_invalid_dates == 1
    assert report.dropped_missing_keys == 1
    assert report.dropped_duplicates == 1
    assert report.dropped_non_positive_sales == 2
    assert cleaned.iloc[0]["product_name"] == "Logitech P710e Speakerphone"
    assert cleaned.iloc[0]["year_month"] == "2018-11"
    assert round(float(cleaned["sales"].sum()), 2) == 250.50


def test_cross_layer_reconciliation_csv_sql_json():
    """Reconcile cleaned CSV, SQLite Star Schema simulation, and dashboard JSON."""
    csv_df = pd.read_csv("data/cleaned_sales.csv")
    with open("dashboard/public/sales_data.json", encoding="utf-8") as f:
        json_records = json.load(f)
    json_df = pd.DataFrame(json_records)

    assert len(csv_df) == 9800
    assert len(json_df) == 9800
    assert csv_df["sales"].gt(0).all()
    assert csv_df["order_id"].isna().sum() == 0
    assert csv_df["product_name"].isna().sum() == 0

    csv_total = round(float(csv_df["sales"].sum()), 2)
    json_total = round(float(json_df["sales"].sum()), 2)
    assert csv_total == json_total
    assert csv_df["order_id"].nunique() == json_df["order_id"].nunique()

    # Load into SQLite Star Schema mirroring sql/01_ddl.sql and run window/join analytics
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE dim_product (
            product_id   TEXT PRIMARY KEY,
            product_name TEXT NOT NULL,
            category     TEXT NOT NULL,
            sub_category TEXT NOT NULL
        );
        CREATE TABLE dim_region (
            region_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            region_name TEXT UNIQUE NOT NULL
        );
        CREATE TABLE fact_sales (
            row_id     INTEGER PRIMARY KEY,
            order_id   TEXT NOT NULL,
            order_date TEXT NOT NULL,
            product_id TEXT NOT NULL REFERENCES dim_product(product_id),
            region_id  INTEGER NOT NULL REFERENCES dim_region(region_id),
            sales      REAL NOT NULL CHECK (sales > 0)
        );
        """
    )

    products = csv_df[["product_id", "product_name", "category", "sub_category"]].drop_duplicates()
    products.to_sql("dim_product", conn, if_exists="append", index=False)

    regions = pd.DataFrame({"region_name": sorted(csv_df["region"].unique())})
    regions.to_sql("dim_region", conn, if_exists="append", index=False)

    region_map = dict(conn.execute("SELECT region_name, region_id FROM dim_region").fetchall())
    facts = pd.DataFrame(
        {
            "row_id": csv_df["row_id"],
            "order_id": csv_df["order_id"],
            "order_date": csv_df["order_date"],
            "product_id": csv_df["product_id"],
            "region_id": csv_df["region"].map(region_map),
            "sales": csv_df["sales"],
        }
    )
    facts.to_sql("fact_sales", conn, if_exists="append", index=False)

    sql_rows, sql_orders, sql_total = conn.execute(
        "SELECT COUNT(*), COUNT(DISTINCT order_id), ROUND(SUM(sales), 2) FROM fact_sales"
    ).fetchone()
    assert sql_rows == len(csv_df)
    assert sql_orders == csv_df["order_id"].nunique()
    assert sql_total == csv_total

    # Verify RANK() Top 10 query and Region Slicer query
    top10 = conn.execute(
        """
        SELECT * FROM (
            SELECT p.product_name, ROUND(SUM(f.sales), 2) AS total_sales,
                   RANK() OVER (ORDER BY SUM(f.sales) DESC) AS sales_rank
            FROM fact_sales f
            JOIN dim_product p ON f.product_id = p.product_id
            GROUP BY p.product_name
        ) WHERE sales_rank <= 10
        """
    ).fetchall()
    assert len(top10) == 10
    assert top10[0][0] == "Canon imageCLASS 2200 Advanced Copier"

    west_2018_orders, west_2018_sales = conn.execute(
        """
        SELECT COUNT(DISTINCT f.order_id), ROUND(SUM(f.sales), 2)
        FROM fact_sales f
        JOIN dim_region r ON f.region_id = r.region_id
        WHERE r.region_name = 'West' AND substr(f.order_date, 1, 4) = '2018'
        """
    ).fetchone()
    expected_west_2018 = csv_df[(csv_df["region"] == "West") & (csv_df["year_month"].str.startswith("2018"))]
    assert west_2018_orders == expected_west_2018["order_id"].nunique()
    assert west_2018_sales == round(float(expected_west_2018["sales"].sum()), 2)
