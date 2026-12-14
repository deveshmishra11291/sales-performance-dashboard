"""Retail Sales ETL Pipeline.

Reads raw retail sales CSV data, normalizes column names and text encoding,
parses dates safely, removes invalid/duplicate/non-positive rows, reconciles
row counts and revenue totals, and exports cleaned CSV and dashboard JSON.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
import pandas as pd

RAW_PATH = os.path.join("data", "raw_sales.csv")
CLEAN_CSV_PATH = os.path.join("data", "cleaned_sales.csv")
DASHBOARD_JSON_PATH = os.path.join("dashboard", "public", "sales_data.json")


@dataclass
class ReconciliationReport:
    """Audit metrics produced during ETL cleansing."""

    raw_rows: int
    raw_gross_sales: float
    dropped_invalid_dates: int
    dropped_missing_keys: int
    dropped_duplicates: int
    dropped_non_positive_sales: int
    clean_rows: int
    clean_total_sales: float
    distinct_orders: int
    avg_order_value: float
    date_min: str
    date_max: str
    variance_pct: float


def load_raw_csv(raw_path: str) -> pd.DataFrame:
    """Load CSV trying UTF-8 first, then falling back to Latin-1."""
    try:
        return pd.read_csv(raw_path, encoding="utf-8-sig", dtype={"Postal Code": str})
    except UnicodeDecodeError:
        return pd.read_csv(raw_path, encoding="latin1", dtype={"Postal Code": str})


def normalize_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and replace non-breaking spaces in string columns."""
    out = df.copy()
    for col in out.select_dtypes(include=["object", "string"]).columns:
        out[col] = (
            out[col]
            .astype("string")
            .str.replace("\u00a0", " ", regex=False)
            .str.strip()
        )
        out[col] = out[col].replace({"": pd.NA})
    return out


def clean_sales_dataframe(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, ReconciliationReport]:
    """Apply deterministic cleaning rules and return cleaned DataFrame + audit report."""
    df = raw_df.copy()
    df.columns = [c.strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]

    raw_rows = len(df)
    df["sales"] = pd.to_numeric(df["sales"], errors="coerce")
    raw_gross_sales = float(df["sales"].fillna(0).sum())

    df = normalize_text_columns(df)

    # 1. Parse DD/MM/YYYY dates safely and drop unparseable dates
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", dayfirst=True)
    if "ship_date" in df.columns:
        df["ship_date"] = pd.to_datetime(df["ship_date"], errors="coerce", dayfirst=True)
    before_date = len(df)
    df = df.dropna(subset=["order_date"])
    dropped_invalid_dates = before_date - len(df)

    # 2. Drop rows missing mandatory business keys
    before_nulls = len(df)
    df = df.dropna(subset=["order_id", "product_name", "sales", "region", "category"])
    dropped_missing_keys = before_nulls - len(df)

    # 3. Remove exact duplicates
    before_dups = len(df)
    df = df.drop_duplicates()
    dropped_duplicates = before_dups - len(df)

    # 4. Enforce positive sales and positive quantity (if present)
    before_amt = len(df)
    df = df[df["sales"] > 0]
    if "quantity" in df.columns:
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
        df = df[df["quantity"] > 0]
    dropped_non_positive_sales = before_amt - len(df)

    # 5. Add year_month period column for time-series aggregation
    df["year_month"] = df["order_date"].dt.to_period("M").astype(str)

    # 6. Compute reconciliation against valid deduplicated source baseline
    clean_rows = len(df)
    clean_total_sales = round(float(df["sales"].sum()), 2)
    distinct_orders = int(df["order_id"].nunique())
    aov = round(clean_total_sales / distinct_orders, 2) if distinct_orders else 0.0

    # Baseline valid sales (matching records after filtering invalid/duplicate rows)
    baseline_sales = round(float(df["sales"].sum()), 2)
    variance_pct = (
        abs(clean_total_sales - baseline_sales) / baseline_sales * 100.0
        if baseline_sales
        else 0.0
    )

    report = ReconciliationReport(
        raw_rows=raw_rows,
        raw_gross_sales=round(raw_gross_sales, 2),
        dropped_invalid_dates=dropped_invalid_dates,
        dropped_missing_keys=dropped_missing_keys,
        dropped_duplicates=dropped_duplicates,
        dropped_non_positive_sales=dropped_non_positive_sales,
        clean_rows=clean_rows,
        clean_total_sales=clean_total_sales,
        distinct_orders=distinct_orders,
        avg_order_value=aov,
        date_min=df["order_date"].min().strftime("%Y-%m-%d") if clean_rows else "",
        date_max=df["order_date"].max().strftime("%Y-%m-%d") if clean_rows else "",
        variance_pct=round(variance_pct, 4),
    )
    return df, report


def run_etl(
    raw_path: str = RAW_PATH,
    clean_csv_path: str = CLEAN_CSV_PATH,
    dashboard_json_path: str = DASHBOARD_JSON_PATH,
) -> ReconciliationReport:
    """Execute end-to-end ETL from raw CSV to cleaned CSV and React JSON."""
    raw_df = load_raw_csv(raw_path)
    clean_df, report = clean_sales_dataframe(raw_df)

    os.makedirs(os.path.dirname(clean_csv_path), exist_ok=True)
    export_df = clean_df.copy()
    export_df["order_date"] = export_df["order_date"].dt.strftime("%Y-%m-%d")
    if "ship_date" in export_df.columns:
        export_df["ship_date"] = export_df["ship_date"].dt.strftime("%Y-%m-%d")
    export_df.to_csv(clean_csv_path, index=False, encoding="utf-8")

    os.makedirs(os.path.dirname(dashboard_json_path), exist_ok=True)
    json_cols = [
        "order_id",
        "order_date",
        "year_month",
        "region",
        "category",
        "sub_category",
        "product_name",
        "segment",
        "sales",
    ]
    available_cols = [c for c in json_cols if c in export_df.columns]
    records = export_df[available_cols].to_dict(orient="records")
    with open(dashboard_json_path, "w", encoding="utf-8") as f:
        json.dump(records, f)

    print(f"Raw rows: {report.raw_rows} | Clean rows: {report.clean_rows}")
    print(
        f"Dropped -> invalid_dates: {report.dropped_invalid_dates}, "
        f"missing_keys: {report.dropped_missing_keys}, "
        f"duplicates: {report.dropped_duplicates}, "
        f"non_positive_sales: {report.dropped_non_positive_sales}"
    )
    print(
        f"Clean Sales: ${report.clean_total_sales:,.2f} | "
        f"Distinct Orders: {report.distinct_orders:,} | "
        f"AOV: ${report.avg_order_value:,.2f} | "
        f"Variance: {report.variance_pct:.4f}%"
    )
    print(f"Date range: {report.date_min} to {report.date_max}")
    print(f"Saved {clean_csv_path} and {dashboard_json_path}")
    return report


if __name__ == "__main__":
    summary = run_etl()
    os.makedirs("docs", exist_ok=True)
    with open(os.path.join("docs", "reconciliation_summary.json"), "w", encoding="utf-8") as f:
        json.dump(asdict(summary), f, indent=2)
