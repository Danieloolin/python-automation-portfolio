#!/usr/bin/env python3
"""
Excel / CSV Processor
Cleans and transforms tabular data: removes duplicates, fills missing
values, normalizes formats, and generates a summary report.

Usage:
    python excel_processor.py input.csv
    python excel_processor.py input.xlsx --output cleaned_data.xlsx
    python excel_processor.py input.csv --fillna mean --dtypes str,int,float
"""

import sys
import csv
import argparse
from pathlib import Path
from datetime import datetime

try:
    import pandas as pd
except ImportError:
    print("[ERROR] pandas not installed. Run: pip install pandas openpyxl")
    sys.exit(1)


def load_file(filepath: str) -> pd.DataFrame:
    """Load CSV or Excel file into a DataFrame."""
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(filepath, engine="openpyxl")
    elif suffix == ".csv":
        return pd.read_csv(filepath, encoding="utf-8", errors="replace")
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def clean_data(df: pd.DataFrame, fill_strategy: str = "drop",
                strip_text: bool = True) -> pd.DataFrame:
    """
    Clean a DataFrame:
    - Strip whitespace from string columns
    - Remove duplicate rows
    - Handle missing values
    - Normalize column names
    """
    df = df.copy()

    # Normalize column names: lowercase, replace spaces with underscores
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
        .str.replace(r"[^\w_]", "", regex=True)
    )

    # Strip whitespace from string columns
    if strip_text:
        for col in df.select_dtypes(include=["object"]).columns:
            df[col] = df[col].astype(str).str.strip()

    # Remove exact duplicate rows
    before_dedup = len(df)
    df = df.drop_duplicates()
    removed = before_dedup - len(df)
    if removed > 0:
        print(f"  [CLEAN] Removed {removed} duplicate rows")

    # Handle missing values
    missing = df.isnull().sum().sum()
    if missing > 0:
        print(f"  [CLEAN] Found {missing} missing values")

        if fill_strategy == "drop":
            df = df.dropna()
            print(f"  [CLEAN] Dropped rows with missing values")
        elif fill_strategy == "mean":
            for col in df.select_dtypes(include=["float", "int"]).columns:
                df[col] = df[col].fillna(df[col].mean())
            print(f"  [CLEAN] Filled numeric missing values with mean")
        elif fill_strategy == "zero":
            df = df.fillna(0)
            print(f"  [CLEAN] Filled missing values with 0")
        elif fill_strategy == "forward":
            df = df.fillna(method="ffill")
            print(f"  [CLEAN] Forward-filled missing values")

    return df


def generate_summary(df: pd.DataFrame) -> dict:
    """Generate a statistical summary of the DataFrame."""
    summary = {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "duplicate_rows": df.duplicated().sum(),
        "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
        "columns": list(df.columns),
    }

    numeric = df.select_dtypes(include=["float", "int"])
    if not numeric.empty:
        summary["numeric_stats"] = {
            col: {
                "min": round(numeric[col].min(), 2),
                "max": round(numeric[col].max(), 2),
                "mean": round(numeric[col].mean(), 2),
                "nulls": int(numeric[col].isnull().sum()),
            }
            for col in numeric.columns
        }

    text = df.select_dtypes(include=["object"])
    if not text.empty:
        summary["text_columns"] = {
            col: {"unique": int(text[col].nunique()), "nulls": int(text[col].isnull().sum())}
            for col in text.columns
        }

    return summary


def print_summary_report(summary: dict):
    """Print a formatted summary report."""
    print(f"\n{'='*55}")
    print(f"  Data Summary Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*55}")
    print(f"  Total rows:    {summary['total_rows']}")
    print(f"  Total columns: {summary['total_columns']}")
    print(f"  Duplicates:     {summary['duplicate_rows']}")
    print(f"  Memory:         {summary['memory_usage_mb']} MB")
    print(f"\n  Columns: {', '.join(summary['columns'])}")

    if "numeric_stats" in summary:
        print(f"\n  Numeric Columns:")
        for col, stats in summary["numeric_stats"].items():
            print(f"    {col}: min={stats['min']}, max={stats['max']}, "
                  f"mean={stats['mean']}, nulls={stats['nulls']}")

    if "text_columns" in summary:
        print(f"\n  Text Columns:")
        for col, info in summary["text_columns"].items():
            print(f"    {col}: unique={info['unique']}, nulls={info['nulls']}")

    print(f"{'='*55}\n")


def save_file(df: pd.DataFrame, output_path: str, report_mode: bool = False):
    """Save DataFrame to CSV or Excel."""
    path = Path(output_path)
    suffix = path.suffix.lower()

    if report_mode:
        # Save both data and summary report
        report_path = path.with_suffix(".txt")
        summary = generate_summary(df)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(f"Data Processing Report\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"Total rows: {summary['total_rows']}\n")
            f.write(f"Total columns: {summary['total_columns']}\n")
            f.write(f"Columns: {', '.join(summary['columns'])}\n")
        print(f"[OK] Report saved to {report_path}")

    if suffix in (".xlsx", ".xls"):
        df.to_excel(output_path, index=False, engine="openpyxl")
    else:
        df.to_csv(output_path, index=False, encoding="utf-8")

    print(f"[OK] Cleaned data saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Excel / CSV Data Processor")
    parser.add_argument("input", help="Input file (CSV or Excel)")
    parser.add_argument("--output", "-o", help="Output file path")
    parser.add_argument("--fillna", choices=["drop", "mean", "zero", "forward"],
                        default="drop", help="How to handle missing values")
    parser.add_argument("--report", action="store_true",
                        help="Generate a .txt summary report")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"[ERROR] File not found: {args.input}")
        sys.exit(1)

    print(f"[INFO] Loading {args.input} ...")
    df = load_file(args.input)
    print(f"[INFO] Loaded {len(df)} rows, {len(df.columns)} columns")

    df = clean_data(df, fill_strategy=args.fillna)

    summary = generate_summary(df)
    print_summary_report(summary)

    if args.output:
        save_file(df, args.output, report_mode=args.report)
    else:
        # Default: save as cleaned_ + filename
        stem = Path(args.input).stem
        suffix = Path(args.input).suffix
        default_out = f"cleaned_{stem}.csv"
        save_file(df, default_out, report_mode=args.report)


if __name__ == "__main__":
    main()
