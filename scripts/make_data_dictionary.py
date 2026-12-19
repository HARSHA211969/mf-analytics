"""
Generate data_dictionary.md from the SQLite schema plus the column notes below.

Run:  python scripts/make_data_dictionary.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "bluestock_mf.db"
OUT = ROOT / "data_dictionary.md"

TABLES = {
    "dim_fund": ("01_fund_master.csv", "AMFI India / AMC factsheets", "One row per scheme and plan (40)."),
    "dim_date": ("generated", "Built by etl_pipeline.py", "Calendar of every day from the first to the last date in the data."),
    "fact_nav": ("02_nav_history.csv", "mfapi.in anchored, simulated forward", "Daily NAV per scheme, business days, Jan 2022 - May 2026."),
    "fact_transactions": ("08_investor_transactions.csv", "Synthetic, real demographic distributions", "SIP, lumpsum and redemption transactions for 5,000 investors."),
    "fact_performance": ("07_scheme_performance.csv", "Computed from NAV history (provided)", "Return and risk metrics per scheme."),
    "fact_portfolio": ("09_portfolio_holdings.csv", "AMC monthly portfolio disclosures", "Top equity holdings per fund as of Dec 2025."),
    "fact_aum": ("03_aum_by_fund_house.csv", "AMFI quarterly AUM reports", "Quarterly AUM for the 10 largest fund houses."),
    "fact_sip_industry": ("04_monthly_sip_inflows.csv", "AMFI Monthly Notes", "Industry-wide monthly SIP flows."),
    "fact_category_inflows": ("05_category_inflows.csv", "AMFI Monthly Notes", "Net inflows by fund category, FY25."),
    "fact_folio_count": ("06_industry_folio_count.csv", "AMFI", "Industry folio counts by asset class."),
    "fact_benchmark": ("10_benchmark_indices.csv", "NSE / BSE / CRISIL", "Daily closing values of 7 benchmark indices."),
}

NOTES = {
    "amfi_code": "AMFI scheme code; unique per scheme and plan. Join key, not meaningful in itself",
    "fund_house": "Asset management company (AMC)",
    "scheme_name": "Official scheme name as in the dataset (pre-2024 SEBI names, e.g. Bluechip)",
    "category": "Asset class: Equity / Debt",
    "sub_category": "SEBI sub-category: Large Cap, Mid Cap, Small Cap, Liquid, Gilt ...",
    "plan": "Regular (with distributor commission) or Direct",
    "launch_date": "Scheme launch date",
    "benchmark": "Official benchmark index",
    "expense_ratio_pct": "Total expense ratio, % per year",
    "exit_load_pct": "Exit load %, 0 for liquid/index funds",
    "min_sip_amount": "Minimum SIP instalment, Rs",
    "min_lumpsum_amount": "Minimum lumpsum investment, Rs",
    "fund_manager": "Primary fund manager",
    "risk_category": "SEBI riskometer level",
    "sebi_category_code": "Internal code: EC01 = Large Cap, EC03 = Small Cap, DC01 = Liquid ...",
    "date_id": "Surrogate date key, yyyymmdd",
    "date": "Calendar date (ISO yyyy-mm-dd)",
    "year": "Calendar year", "quarter": "Calendar quarter 1-4", "month": "Month number, or first day of month in monthly fact tables",
    "month_name": "Short month name", "day": "Day of month", "weekday": "Day name",
    "is_weekday": "1 if Monday-Friday", "fy": "Indian financial year (Apr-Mar), e.g. FY25",
    "nav_date": "NAV date", "nav": "Net asset value per unit, Rs",
    "daily_return_pct": "Day-on-day NAV change, %",
    "tx_id": "Transaction id (assigned during ETL)",
    "investor_id": "Investor id INV000001-INV005000",
    "transaction_date": "Transaction date",
    "transaction_type": "SIP / Lumpsum / Redemption",
    "amount_inr": "Transaction amount, Rs",
    "state": "Investor's state (12 states)", "city": "Investor's city",
    "city_tier": "T30 = top 30 cities, B30 = beyond top 30 (AMFI classification)",
    "age_group": "18-25 / 26-35 / 36-45 / 46-55 / 56+", "gender": "Male / Female",
    "annual_income_lakh": "Annual income, Rs lakh", "payment_mode": "UPI / Net Banking / Mandate / Cheque",
    "kyc_status": "Verified / Pending",
    "below_min_sip": "1 if an SIP is below the scheme's min_sip_amount (flagged in ETL)",
    "as_of_date": "Date the metrics refer to (last NAV date)",
    "return_1yr_pct": "1-year absolute return, %", "return_3yr_pct": "3-year CAGR, %", "return_5yr_pct": "5-year CAGR, %",
    "benchmark_3yr_pct": "Benchmark 3-year CAGR, %", "alpha": "Return above benchmark (3yr), %",
    "beta": "Sensitivity to the market (1.0 = moves with it)", "sharpe_ratio": "Excess return per unit of total risk",
    "sortino_ratio": "Excess return per unit of downside risk", "std_dev_ann_pct": "Annualised standard deviation of daily returns, %",
    "max_drawdown_pct": "Worst peak-to-trough fall, % (negative)", "aum_crore": "Assets under management, Rs crore",
    "morningstar_rating": "1-5 stars (simulated, based on Sharpe)", "risk_grade": "Risk grade label",
    "negative_sharpe_flag": "1 if Sharpe < 0 (ETL flag)", "expense_out_of_range": "1 if expense ratio outside 0.1-2.5% (ETL flag)",
    "stock_symbol": "NSE ticker", "stock_name": "Company name", "sector": "Sector",
    "weight_pct": "Weight in the fund's portfolio, %", "market_value_cr": "Market value of the holding, Rs crore",
    "current_price_inr": "Share price, Rs", "portfolio_date": "Portfolio disclosure date",
    "aum_lakh_crore": "AUM, Rs lakh crore (1 lakh crore = 100,000 crore)", "num_schemes": "Number of schemes managed",
    "sip_inflow_crore": "Monthly SIP inflow, Rs crore", "active_sip_accounts_crore": "Active SIP accounts, crore",
    "new_sip_accounts_lakh": "New SIP registrations, lakh", "sip_aum_lakh_crore": "SIP AUM, Rs lakh crore",
    "yoy_growth_pct": "SIP inflow growth vs same month last year, % (blank for the first 12 months)",
    "net_inflow_crore": "Net inflow (purchases - redemptions), Rs crore",
    "total_folios_crore": "Total folios, crore", "equity_folios_crore": "Equity folios, crore",
    "debt_folios_crore": "Debt folios, crore", "hybrid_folios_crore": "Hybrid folios, crore",
    "others_folios_crore": "Other folios (index, ETF, FoF), crore",
    "index_name": "NIFTY50, NIFTY100, NIFTY_MIDCAP150, BSE_SMALLCAP, NIFTY500, CRISIL_LIQUID, CRISIL_GILT",
    "close_value": "Index closing value",
}
# 'category' in fact_category_inflows means fund category, not asset class
TABLE_NOTES = {("fact_category_inflows", "category"): "Fund category (Large Cap, Liquid, ELSS ...)"}


def main() -> None:
    lines = [
        "# Data Dictionary",
        "",
        "All tables live in `db/bluestock_mf.db` (SQLite) and as CSVs in `data/processed/`. "
        "Dates are stored as ISO text (yyyy-mm-dd). Money is in Rs, and every column name carries its unit "
        "(`_crore`, `_lakh_crore`, `_pct`, `_inr`).",
        "",
        "Units: 1 lakh = 100,000; 1 crore = 10,000,000; 1 lakh crore = 100,000 crore.",
        "",
    ]
    with sqlite3.connect(DB_PATH) as conn:
        for table, (src_file, source, desc) in TABLES.items():
            rows = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            cols = conn.execute(f"PRAGMA table_info({table})").fetchall()
            pks = [c[1] for c in cols if c[5]]
            fks = {r[3]: r[2] for r in conn.execute(f"PRAGMA foreign_key_list({table})").fetchall()}
            lines += [f"## {table}", "",
                      f"{desc} Rows: {rows:,}. Source file: `{src_file}`. Origin: {source}.", "",
                      "| Column | Type | Key | Description |", "|---|---|---|---|"]
            for _, name, ctype, _, _, _ in cols:
                key = "PK" if name in pks else ""
                if name in fks:
                    key = (key + " " if key else "") + f"FK -> {fks[name]}"
                note = TABLE_NOTES.get((table, name), NOTES.get(name, ""))
                lines.append(f"| `{name}` | {ctype} | {key} | {note} |")
            lines.append("")
    OUT.write_text("\n".join(lines))
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
