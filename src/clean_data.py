# -*- coding: utf-8 -*-
"""
Data cleaning step - GitHub trending repository analysis.

Uses pandas for loading, missing-value removal, full-row deduplication,
inspection and sorting. Every step prints real statistics; standalone runnable.

Run    : python src/clean_data.py
Input  : data/repos_raw.csv
Output : data/repos_clean.csv
"""
import os
import sys

import pandas as pd

# Force UTF-8 stdout so console printing is encoding safe.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "repos_raw.csv")
CLEAN = os.path.join(ROOT, "data", "repos_clean.csv")


def main():
    # 1. Load raw data
    df = pd.read_csv(RAW)
    print("[1] Load data: df = pd.read_csv('data/repos_raw.csv')")
    print("raw row count len(df) =", len(df))
    print("column count =", df.shape[1], ", columns =", list(df.columns))

    print("\nMissing values before cleaning (NaN count per column):")
    print(df.isna().sum().to_string())

    # 2. Drop rows with missing values (empty description)
    raw = len(df)
    df = df.dropna()
    print("\n[2] Drop missing values: df = df.dropna()")
    print("rows after dropna len(df) =", len(df), ", removed", raw - len(df), "rows")

    # 3. Full-row deduplication
    before = len(df)
    df = df.drop_duplicates()
    print("\n[3] Drop duplicate rows: df = df.drop_duplicates()")
    print("rows after dedup len(df) =", len(df), ", removed", before - len(df), "rows")

    # 4. Inspect basic information
    print("\n[4] Basic information: df.info()")
    df.info()

    # Export clean DataFrame (deduplicated, before sorting, original row order)
    df.to_csv(CLEAN, index=False, encoding="utf-8-sig")
    print("\nExported cleaned data -> data/repos_clean.csv "
          "(utf-8-sig, %d rows x %d cols)" % (len(df), df.shape[1]))

    # 5. First / last five rows
    print("\n[5] First five rows: df.head(5)")
    print(df.head(5).to_string())
    print("\nLast five rows: df.tail(5)")
    print(df.tail(5).to_string())

    # 6. Sort by total stars (descending), show first 10 rows
    by_stars = df.sort_values("stars", ascending=False)
    print("\n[6] Top 10 rows sorted by 'stars' descending:")
    print(by_stars.head(10)[["repo_full_name", "stars", "forks", "period_stars",
                             "language", "board_language"]].to_string(index=False))

    # 7. Sort by new stars (descending), show last 8 rows
    by_new = df.sort_values("period_stars", ascending=False)
    print("\n[7] Last 8 rows sorted by 'period_stars' descending:")
    print(by_new.tail(8)[["repo_full_name", "period_stars", "stars",
                          "language", "board_language"]].to_string(index=False))

    # Extra: gather real statistics for the data quality report
    print("\n================ Data quality statistics (cleaned) ================")
    print("\n[Dtype and non-null count per column]")
    for col in df.columns:
        print("  %s: dtype=%s, non-null=%d" % (col, df[col].dtype, df[col].count()))

    print("\n[Numeric columns: min / max / mean / median]")
    for col in ["stars", "forks", "period_stars"]:
        series = df[col]
        print("  %s: min=%s, max=%s, mean=%.2f, median=%s" %
              (col, series.min(), series.max(), series.mean(), series.median()))

    print("\n[Record count per board language] (total %d)" % df["board_language"].nunique())
    print(df["board_language"].value_counts().to_string())

    print("\n[Record count per time window]")
    print(df["time_window"].value_counts().to_string())

    print("\n[Top 10 projects by stars (repo + star count)]")
    for i, (_, row) in enumerate(by_stars.head(10).iterrows(), start=1):
        print("  %2d. %s  %s" % (i, row["repo_full_name"], row["stars"]))


if __name__ == "__main__":
    main()
