"""
Day 1 - Data ingestion for the Bluestock Mutual Fund Analytics capstone.

What it does
  1. Loads the 10 provided CSV datasets from data/raw/
  2. Prints .shape, .dtypes and .head() for each
  3. Runs anomaly checks (nulls, duplicates, bad dates, non-positive values,
     dataset-specific rules) and prints them
  4. Explores fund_master (fund houses, categories, sub-categories, risk grades)
     and the AMFI scheme-code structure
  5. Validates that every amfi_code in fund_master exists in nav_history
     (and cross-checks the other datasets that carry amfi_code)
  6. Writes reports/data_quality_summary.md

Run:  python scripts/data_ingestion.py
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REPORT_PATH = ROOT / "reports" / "data_quality_summary.md"

# file name -> (short name, date columns, key columns that must be unique)
DATASETS = {
    "01_fund_master.csv": ("fund_master", ["launch_date"], ["amfi_code"]),
    "02_nav_history.csv": ("nav_history", ["date"], ["amfi_code", "date"]),
    "03_aum_by_fund_house.csv": ("aum_by_fund_house", ["date"], ["date", "fund_house"]),
    "04_monthly_sip_inflows.csv": ("monthly_sip_inflows", ["month"], ["month"]),
    "05_category_inflows.csv": ("category_inflows", ["month"], ["month", "category"]),
    "06_industry_folio_count.csv": ("industry_folio_count", ["month"], ["month"]),
    "07_scheme_performance.csv": ("scheme_performance", [], ["amfi_code"]),
    "08_investor_transactions.csv": ("investor_transactions", ["transaction_date"], []),
    "09_portfolio_holdings.csv": ("portfolio_holdings", ["portfolio_date"], ["amfi_code", "stock_symbol"]),
    "10_benchmark_indices.csv": ("benchmark_indices", ["date"], ["date", "index_name"]),
}

# columns where a value <= 0 is an anomaly
MUST_BE_POSITIVE = {
    "nav", "amount_inr", "aum_crore", "aum_lakh_crore", "num_schemes", "close_value",
    "sip_inflow_crore", "active_sip_accounts_crore", "total_folios_crore",
    "expense_ratio_pct", "min_sip_amount", "min_lumpsum_amount", "weight_pct",
    "market_value_cr", "current_price_inr",
}

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 30)


def banner(text: str) -> None:
    print("\n" + "=" * 90)
    print(text)
    print("=" * 90)


def load_all() -> dict[str, pd.DataFrame]:
    missing = [f for f in DATASETS if not (RAW_DIR / f).exists()]
    if missing:
        sys.exit(f"Missing files in {RAW_DIR}: {missing}")
    frames = {}
    for fname, (name, _, _) in DATASETS.items():
        frames[name] = pd.read_csv(RAW_DIR / fname)
    return frames


def describe(name: str, df: pd.DataFrame) -> None:
    banner(f"{name}  ->  shape {df.shape}")
    print("\n.dtypes")
    print(df.dtypes.to_string())
    print("\n.head()")
    print(df.head().to_string())


def find_anomalies(name: str, df: pd.DataFrame, date_cols: list[str], keys: list[str]) -> list[str]:
    notes: list[str] = []

    nulls = df.isna().sum()
    for col, n in nulls[nulls > 0].items():
        notes.append(f"`{col}` has {n:,} nulls ({n / len(df):.1%})")

    n_dup = int(df.duplicated().sum())
    if n_dup:
        notes.append(f"{n_dup:,} fully duplicated rows")

    if keys:
        n_key_dup = int(df.duplicated(subset=keys).sum())
        if n_key_dup:
            notes.append(f"{n_key_dup:,} duplicate keys on {keys}")

    for col in date_cols:
        parsed = pd.to_datetime(df[col], errors="coerce")
        bad = int(parsed.isna().sum() - df[col].isna().sum())
        if bad:
            notes.append(f"`{col}`: {bad:,} values are not valid dates")
        if parsed.notna().any():
            notes.append(f"`{col}` range: {parsed.min():%Y-%m-%d} to {parsed.max():%Y-%m-%d}")
        if parsed.max() > pd.Timestamp(datetime.now()):
            notes.append(f"`{col}` has dates in the future")

    for col in df.columns:
        if col in MUST_BE_POSITIVE and pd.api.types.is_numeric_dtype(df[col]):
            n_bad = int((df[col] <= 0).sum())
            if n_bad:
                notes.append(f"`{col}` has {n_bad:,} values <= 0")

    for col in df.select_dtypes(include=["object", "string"]).columns:
        stripped = df[col].dropna().astype(str)
        n_ws = int((stripped != stripped.str.strip()).sum())
        if n_ws:
            notes.append(f"`{col}` has {n_ws:,} values with leading/trailing spaces")

    notes += specific_checks(name, df)
    return notes


def specific_checks(name: str, df: pd.DataFrame) -> list[str]:
    notes: list[str] = []
    if name == "nav_history":
        per_code = df.groupby("amfi_code").size()
        notes.append(
            f"{per_code.size} schemes, {per_code.min()}-{per_code.max()} NAV rows each"
        )
        dates = pd.to_datetime(df["date"])
        weekend = int((dates.dt.dayofweek >= 5).sum())
        notes.append(f"{weekend:,} NAV rows fall on a weekend")
        # Market holidays: NSE is shut on Republic Day (26 Jan) and Independence Day (15 Aug)
        holiday = dates.dt.strftime("%m-%d").isin(["01-26", "08-15"]) & (dates.dt.dayofweek < 5)
        if holiday.any():
            notes.append(
                f"{int(holiday.sum()):,} NAV rows on 26 Jan / 15 Aug (market holidays) - "
                "dates look like a plain weekday calendar, not the NSE trading calendar"
            )
        d = df.sort_values(["amfi_code", "date"]).copy()
        d["ret"] = d.groupby("amfi_code")["nav"].pct_change()
        jumps = d[d["ret"].abs() > 0.10]
        if len(jumps):
            notes.append(f"{len(jumps):,} day-on-day NAV moves larger than 10% (possible spikes)")
    if name == "investor_transactions":
        notes.append(f"transaction_type values: {df['transaction_type'].value_counts().to_dict()}")
        notes.append(f"kyc_status values: {df['kyc_status'].value_counts().to_dict()}")
        notes.append(f"{df['investor_id'].nunique():,} unique investors")
        sip = df[df["transaction_type"] == "SIP"]["amount_inr"]
        notes.append(f"SIP amount range: Rs {sip.min():,} to Rs {sip.max():,}")
    if name == "portfolio_holdings":
        w = df.groupby("amfi_code")["weight_pct"].sum()
        off = w[(w - 100).abs() > 0.05]
        notes.append(
            f"{w.size} funds with holdings; weights sum to {w.min():.2f}-{w.max():.2f}%"
            + (f"; {off.size} funds off 100% by >0.05pp" if off.size else "")
        )
    if name == "benchmark_indices":
        notes.append(f"indices: {df['index_name'].value_counts().to_dict()}")
    if name == "monthly_sip_inflows":
        n = int(df["yoy_growth_pct"].isna().sum())
        if n:
            notes.append(
                f"`yoy_growth_pct` is blank for the first {n} months - expected, "
                "there is no prior year to compare against"
            )
    if name == "scheme_performance":
        notes.append(f"{int((df['sharpe_ratio'] < 0).sum())} schemes with negative Sharpe")
        out = df[(df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5)]
        if len(out):
            notes.append(f"{len(out)} schemes with expense ratio outside 0.1%-2.5%")
    return notes


def explore_fund_master(fm: pd.DataFrame) -> list[str]:
    banner("FUND MASTER EXPLORATION")
    lines: list[str] = []
    for col in ["fund_house", "category", "sub_category", "risk_category", "plan"]:
        counts = fm[col].value_counts()
        print(f"\n{col}: {counts.size} unique")
        print(counts.to_string())
        lines.append(f"- **{col}** ({counts.size}): " + ", ".join(f"{k} ({v})" for k, v in counts.items()))

    print("\nCategory x sub-category")
    print(pd.crosstab(fm["sub_category"], fm["category"]).to_string())

    # AMFI scheme code structure
    codes = fm["amfi_code"].astype(str)
    print("\nAMFI scheme code structure")
    print(f"  lengths: {codes.str.len().value_counts().to_dict()}  (AMFI codes are numeric IDs, usually 6 digits)")
    print("  AMFI assigns one code per scheme *and* plan/option, so Regular and Direct")
    print("  versions of the same fund have different codes:")
    fm2 = fm.assign(base=fm["scheme_name"].str.replace(
        r"\s*-\s*(Regular|Direct)( Plan)?\s*-\s*Growth", "", regex=True))
    pairs = fm2.groupby("base").filter(lambda g: g["plan"].nunique() > 1)
    print(pairs[["base", "plan", "amfi_code"]].sort_values(["base", "plan"]).to_string(index=False))
    print("\n  The code itself carries no meaning (it does not encode AMC, category or plan);")
    print("  it is a running ID, so always join on it and never parse it.")
    ranges = fm.groupby("fund_house")["amfi_code"].agg(["min", "max", "count"])
    print(ranges.to_string())
    lines.append(f"- AMFI codes: all {codes.str.len().unique().tolist()} digits; "
                 f"{pairs['base'].nunique()} funds appear as both a Regular and a Direct plan, each with its own code")
    return lines


def validate_codes(frames: dict[str, pd.DataFrame]) -> tuple[list[str], bool]:
    banner("AMFI CODE VALIDATION")
    fm_codes = set(frames["fund_master"]["amfi_code"])
    nav_codes = set(frames["nav_history"]["amfi_code"])
    lines: list[str] = []

    missing_in_nav = sorted(fm_codes - nav_codes)
    extra_in_nav = sorted(nav_codes - fm_codes)
    ok = not missing_in_nav
    msg = (f"fund_master -> nav_history: {len(fm_codes & nav_codes)}/{len(fm_codes)} codes found"
           + ("  PASS" if ok else f"  FAIL, missing: {missing_in_nav}"))
    print(msg)
    lines.append(f"- {msg}")
    if extra_in_nav:
        lines.append(f"- nav_history has codes not in fund_master: {extra_in_nav}")
        print(f"nav_history codes not in fund_master: {extra_in_nav}")

    for name in ["scheme_performance", "investor_transactions", "portfolio_holdings"]:
        codes = set(frames[name]["amfi_code"])
        orphan = sorted(codes - fm_codes)
        m = (f"{name} -> fund_master: {len(codes)} codes, "
             + ("all found  PASS" if not orphan else f"{len(orphan)} not in fund_master: {orphan}"))
        print(m)
        lines.append(f"- {m}")

    # Business rule: an SIP should not be below the scheme's minimum SIP amount
    tx = frames["investor_transactions"].merge(
        frames["fund_master"][["amfi_code", "min_sip_amount"]], on="amfi_code", how="left")
    below = tx[(tx["transaction_type"] == "SIP") & (tx["amount_inr"] < tx["min_sip_amount"])]
    if len(below):
        m = (f"{len(below):,} SIP transactions are below the scheme's min_sip_amount "
             f"(lowest Rs {below['amount_inr'].min():,})")
        print(m)
        lines.append(f"- {m}")
    return lines, ok


def write_report(frames, anomalies, fm_lines, code_lines, codes_ok) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    total_rows = sum(len(df) for df in frames.values())
    out = [
        "# Day 1 - Data Quality Summary",
        "",
        f"_Generated by `data_ingestion.py` on {datetime.now():%Y-%m-%d %H:%M}_",
        "",
        "## Overview",
        "",
        f"All 10 datasets loaded: {total_rows:,} rows in total. "
        f"AMFI code validation: **{'PASS' if codes_ok else 'FAIL'}**.",
        "",
        "| Dataset | Rows | Columns | Nulls | Duplicate rows |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, df in frames.items():
        out.append(f"| {name} | {len(df):,} | {df.shape[1]} | {int(df.isna().sum().sum()):,} | "
                   f"{int(df.duplicated().sum()):,} |")
    out += ["", "## AMFI code validation", ""] + code_lines
    out += ["", "## Fund master", ""] + fm_lines
    out += ["", "## Findings by dataset", ""]
    for name, notes in anomalies.items():
        out.append(f"### {name}")
        out += [f"- {n}" for n in notes] or ["- No issues found"]
        out.append("")
    out += [
        "## Things to handle on Day 2",
        "",
        "- Convert every date column from text to datetime (all load as `object`).",
        "- Treat blank `yoy_growth_pct` in the first year of SIP data as expected, not as missing data.",
        "- NAV dates follow a plain weekday calendar; decide whether to align them to NSE trading days before joining with benchmark indices.",
        "- Fund names use old SEBI-era names (\"Bluechip\", \"Top 100\"); these schemes are now named \"Large Cap\". "
        "See `reports/live_nav_code_check.md`.",
    ]
    REPORT_PATH.write_text("\n".join(out) + "\n")
    print(f"\nData quality summary written to {REPORT_PATH.relative_to(ROOT)}")


def main() -> None:
    frames = load_all()
    anomalies = {}
    for fname, (name, date_cols, keys) in DATASETS.items():
        df = frames[name]
        describe(name, df)
        notes = find_anomalies(name, df, date_cols, keys)
        anomalies[name] = notes
        print("\nAnomalies / notes")
        for n in notes or ["none found"]:
            print(f"  - {n}")

    fm_lines = explore_fund_master(frames["fund_master"])
    code_lines, codes_ok = validate_codes(frames)
    write_report(frames, anomalies, fm_lines, code_lines, codes_ok)


if __name__ == "__main__":
    main()
