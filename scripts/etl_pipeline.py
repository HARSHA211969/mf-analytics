"""
Day 2 - Clean the 10 raw datasets and load them into a SQLite star schema.

Steps
  1. Clean each dataset (dates, types, duplicates, business rules)
  2. Save data/processed/clean_<name>.csv
  3. Build db/bluestock_mf.db from sql/schema.sql and load every table

Run:  python scripts/etl_pipeline.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DB_PATH = ROOT / "db" / "bluestock_mf.db"
SCHEMA = ROOT / "sql" / "schema.sql"


def _strip(df: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace in every text column."""
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].str.strip()
    return df


def _log(name: str, before: int, df: pd.DataFrame, note: str = "") -> None:
    print(f"  {name:<24} {before:>7,} -> {len(df):>7,} rows  {note}")


def clean_fund_master() -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "01_fund_master.csv"))
    n = len(df)
    df["launch_date"] = pd.to_datetime(df["launch_date"], errors="coerce")
    df = df.drop_duplicates("amfi_code")
    _log("fund_master", n, df)
    return df


def clean_nav(valid_codes: set[int]) -> pd.DataFrame:
    """Parse dates, sort, de-duplicate, reindex to business days, forward-fill, validate NAV > 0."""
    df = pd.read_csv(RAW / "02_nav_history.csv")
    n = len(df)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "nav"])
    df = df[df["amfi_code"].isin(valid_codes)]
    df = df.drop_duplicates(["amfi_code", "date"], keep="last")
    df = df[df["nav"] > 0]

    filled = []
    for code, g in df.groupby("amfi_code"):
        idx = pd.bdate_range(g["date"].min(), g["date"].max(), name="date")
        g = g.set_index("date").reindex(idx)
        g["amfi_code"] = code
        g["nav_filled"] = g["nav"].isna()
        g["nav"] = g["nav"].ffill()
        filled.append(g.reset_index())
    df = pd.concat(filled, ignore_index=True).sort_values(["amfi_code", "date"])
    df["daily_return_pct"] = df.groupby("amfi_code")["nav"].pct_change() * 100
    _log("nav_history", n, df, f"({int(df['nav_filled'].sum())} gaps forward-filled)")
    return df[["amfi_code", "date", "nav", "daily_return_pct", "nav_filled"]]


def clean_aum() -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "03_aum_by_fund_house.csv"))
    n = len(df)
    df["date"] = pd.to_datetime(df["date"])
    df = df.drop_duplicates(["date", "fund_house"])
    _log("aum_by_fund_house", n, df)
    return df


def clean_sip() -> pd.DataFrame:
    df = pd.read_csv(RAW / "04_monthly_sip_inflows.csv")
    n = len(df)
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m")
    df = df.sort_values("month").drop_duplicates("month")
    # recompute YoY so the column is consistent; the first 12 months stay blank by design
    df["yoy_growth_pct"] = (df["sip_inflow_crore"].pct_change(12) * 100).round(2)
    _log("monthly_sip_inflows", n, df)
    return df


def clean_category_inflows() -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "05_category_inflows.csv"))
    n = len(df)
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m")
    df = df.drop_duplicates(["month", "category"])
    _log("category_inflows", n, df)
    return df


def clean_folios() -> pd.DataFrame:
    df = pd.read_csv(RAW / "06_industry_folio_count.csv")
    n = len(df)
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m")
    df = df.drop_duplicates("month").sort_values("month")
    _log("industry_folio_count", n, df)
    return df


def clean_performance() -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "07_scheme_performance.csv"))
    n = len(df)
    num_cols = [c for c in df.columns if c.endswith(("_pct", "_ratio")) or c in
                ("alpha", "beta", "aum_crore", "morningstar_rating")]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["negative_sharpe_flag"] = (df["sharpe_ratio"] < 0).astype(int)
    df["expense_out_of_range"] = (~df["expense_ratio_pct"].between(0.1, 2.5)).astype(int)
    df["as_of_date"] = pd.Timestamp("2026-05-29")  # last NAV date in the dataset
    df = df.drop_duplicates("amfi_code")
    _log("scheme_performance", n, df,
         f"(negative Sharpe: {df['negative_sharpe_flag'].sum()}, "
         f"expense out of 0.1-2.5%: {df['expense_out_of_range'].sum()})")
    return df


def clean_transactions(fund_master: pd.DataFrame) -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "08_investor_transactions.csv"))
    n = len(df)
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df = df.dropna(subset=["transaction_date"])
    type_map = {"sip": "SIP", "lumpsum": "Lumpsum", "lump sum": "Lumpsum", "redemption": "Redemption"}
    df["transaction_type"] = df["transaction_type"].str.lower().map(type_map)
    df["kyc_status"] = df["kyc_status"].str.title()
    df = df[df["transaction_type"].notna() & (df["amount_inr"] > 0)]
    df = df[df["amfi_code"].isin(fund_master["amfi_code"])]
    df = df.drop_duplicates()
    df = df.merge(fund_master[["amfi_code", "min_sip_amount"]], on="amfi_code", how="left")
    df["below_min_sip"] = ((df["transaction_type"] == "SIP") &
                           (df["amount_inr"] < df["min_sip_amount"])).astype(int)
    df = df.drop(columns="min_sip_amount").sort_values(["transaction_date", "investor_id"])
    df.insert(0, "tx_id", np.arange(1, len(df) + 1))
    _log("investor_transactions", n, df, f"({df['below_min_sip'].sum()} SIPs below scheme minimum flagged)")
    return df


def clean_holdings() -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "09_portfolio_holdings.csv"))
    n = len(df)
    df["portfolio_date"] = pd.to_datetime(df["portfolio_date"])
    df = df.drop_duplicates(["amfi_code", "stock_symbol"])
    _log("portfolio_holdings", n, df)
    return df


def clean_benchmarks() -> pd.DataFrame:
    df = _strip(pd.read_csv(RAW / "10_benchmark_indices.csv"))
    n = len(df)
    df["date"] = pd.to_datetime(df["date"])
    df = df[df["close_value"] > 0].drop_duplicates(["date", "index_name"])
    df = df.sort_values(["index_name", "date"])
    _log("benchmark_indices", n, df)
    return df


def build_dim_date(*date_series: pd.Series) -> pd.DataFrame:
    all_dates = pd.concat([s for s in date_series]).dropna()
    rng = pd.date_range(all_dates.min(), all_dates.max(), freq="D")
    d = pd.DataFrame({"date": rng})
    d["date_id"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["date"].dt.year
    d["quarter"] = d["date"].dt.quarter
    d["month"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["day"] = d["date"].dt.day
    d["weekday"] = d["date"].dt.day_name()
    d["is_weekday"] = (d["date"].dt.dayofweek < 5).astype(int)
    fy_end = d["year"] + (d["month"] >= 4).astype(int)
    d["fy"] = "FY" + (fy_end % 100).astype(str).str.zfill(2)
    return d[["date_id", "date", "year", "quarter", "month", "month_name", "day", "weekday", "is_weekday", "fy"]]


def date_id(s: pd.Series) -> pd.Series:
    return s.dt.strftime("%Y%m%d").astype(int)


def to_sql_dates(df: pd.DataFrame) -> pd.DataFrame:
    """SQLite has no date type; store ISO yyyy-mm-dd text."""
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].dt.strftime("%Y-%m-%d")
    return out


def main() -> dict[str, pd.DataFrame]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    print("Cleaning datasets")
    fm = clean_fund_master()
    clean = {
        "fund_master": fm,
        "nav": clean_nav(set(fm["amfi_code"])),
        "aum": clean_aum(),
        "sip": clean_sip(),
        "category_inflows": clean_category_inflows(),
        "folio_count": clean_folios(),
        "performance": clean_performance(),
        "transactions": clean_transactions(fm),
        "portfolio": clean_holdings(),
        "benchmarks": clean_benchmarks(),
    }

    print("\nSaving clean CSVs")
    for name, df in clean.items():
        path = PROCESSED / f"clean_{name}.csv"
        to_sql_dates(df).to_csv(path, index=False)
        print(f"  {path.relative_to(ROOT)}")

    dim_date = build_dim_date(clean["nav"]["date"], clean["transactions"]["transaction_date"],
                              clean["benchmarks"]["date"])

    print(f"\nLoading {DB_PATH.relative_to(ROOT)}")
    if DB_PATH.exists():
        DB_PATH.unlink()
    engine = create_engine(f"sqlite:///{DB_PATH}")
    with engine.begin() as conn:
        conn.connection.executescript(SCHEMA.read_text())

    nav = clean["nav"].assign(date_id=lambda d: date_id(d["date"])).rename(columns={"date": "nav_date"})
    tx = clean["transactions"].assign(date_id=lambda d: date_id(d["transaction_date"]))
    bench = clean["benchmarks"].assign(date_id=lambda d: date_id(d["date"]))
    perf_cols = ["amfi_code", "as_of_date", "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
                 "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio", "sortino_ratio",
                 "std_dev_ann_pct", "max_drawdown_pct", "aum_crore", "expense_ratio_pct",
                 "morningstar_rating", "risk_grade", "negative_sharpe_flag", "expense_out_of_range"]

    tables = {
        "dim_fund": fm,
        "dim_date": dim_date,
        "fact_nav": nav[["amfi_code", "date_id", "nav_date", "nav", "daily_return_pct"]],
        "fact_transactions": tx[["tx_id", "investor_id", "date_id", "transaction_date", "amfi_code",
                                 "transaction_type", "amount_inr", "state", "city", "city_tier",
                                 "age_group", "gender", "annual_income_lakh", "payment_mode",
                                 "kyc_status", "below_min_sip"]],
        "fact_performance": clean["performance"][perf_cols],
        "fact_portfolio": clean["portfolio"],
        "fact_aum": clean["aum"],
        "fact_sip_industry": clean["sip"],
        "fact_category_inflows": clean["category_inflows"],
        "fact_folio_count": clean["folio_count"],
        "fact_benchmark": bench[["date", "date_id", "index_name", "close_value"]],
    }
    with engine.begin() as conn:
        for name, df in tables.items():
            to_sql_dates(df).to_sql(name, conn, if_exists="append", index=False, chunksize=5000)
        for name in tables:
            n = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            print(f"  {name:<22} {n:>7,} rows")
        bad_fk = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        print(f"  foreign key violations: {len(bad_fk)}")
    return clean


if __name__ == "__main__":
    main()
