# Data Dictionary

All tables live in `db/bluestock_mf.db` (SQLite) and as CSVs in `data/processed/`. Dates are stored as ISO text (yyyy-mm-dd). Money is in Rs, and every column name carries its unit (`_crore`, `_lakh_crore`, `_pct`, `_inr`).

Units: 1 lakh = 100,000; 1 crore = 10,000,000; 1 lakh crore = 100,000 crore.

## dim_fund

One row per scheme and plan (40). Rows: 40. Source file: `01_fund_master.csv`. Origin: AMFI India / AMC factsheets.

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK | AMFI scheme code; unique per scheme and plan. Join key, not meaningful in itself |
| `fund_house` | TEXT |  | Asset management company (AMC) |
| `scheme_name` | TEXT |  | Official scheme name as in the dataset (pre-2024 SEBI names, e.g. Bluechip) |
| `category` | TEXT |  | Asset class: Equity / Debt |
| `sub_category` | TEXT |  | SEBI sub-category: Large Cap, Mid Cap, Small Cap, Liquid, Gilt ... |
| `plan` | TEXT |  | Regular (with distributor commission) or Direct |
| `launch_date` | DATE |  | Scheme launch date |
| `benchmark` | TEXT |  | Official benchmark index |
| `expense_ratio_pct` | REAL |  | Total expense ratio, % per year |
| `exit_load_pct` | REAL |  | Exit load %, 0 for liquid/index funds |
| `min_sip_amount` | INTEGER |  | Minimum SIP instalment, Rs |
| `min_lumpsum_amount` | INTEGER |  | Minimum lumpsum investment, Rs |
| `fund_manager` | TEXT |  | Primary fund manager |
| `risk_category` | TEXT |  | SEBI riskometer level |
| `sebi_category_code` | TEXT |  | Internal code: EC01 = Large Cap, EC03 = Small Cap, DC01 = Liquid ... |

## dim_date

Calendar of every day from the first to the last date in the data. Rows: 1,608. Source file: `generated`. Origin: Built by etl_pipeline.py.

| Column | Type | Key | Description |
|---|---|---|---|
| `date_id` | INTEGER | PK | Surrogate date key, yyyymmdd |
| `date` | DATE |  | Calendar date (ISO yyyy-mm-dd) |
| `year` | INTEGER |  | Calendar year |
| `quarter` | INTEGER |  | Calendar quarter 1-4 |
| `month` | INTEGER |  | Month number, or first day of month in monthly fact tables |
| `month_name` | TEXT |  | Short month name |
| `day` | INTEGER |  | Day of month |
| `weekday` | TEXT |  | Day name |
| `is_weekday` | INTEGER |  | 1 if Monday-Friday |
| `fy` | TEXT |  | Indian financial year (Apr-Mar), e.g. FY25 |

## fact_nav

Daily NAV per scheme, business days, Jan 2022 - May 2026. Rows: 46,000. Source file: `02_nav_history.csv`. Origin: mfapi.in anchored, simulated forward.

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK FK -> dim_fund | AMFI scheme code; unique per scheme and plan. Join key, not meaningful in itself |
| `date_id` | INTEGER | PK FK -> dim_date | Surrogate date key, yyyymmdd |
| `nav_date` | DATE |  | NAV date |
| `nav` | REAL |  | Net asset value per unit, Rs |
| `daily_return_pct` | REAL |  | Day-on-day NAV change, % |

## fact_transactions

SIP, lumpsum and redemption transactions for 5,000 investors. Rows: 32,778. Source file: `08_investor_transactions.csv`. Origin: Synthetic, real demographic distributions.

| Column | Type | Key | Description |
|---|---|---|---|
| `tx_id` | INTEGER | PK | Transaction id (assigned during ETL) |
| `investor_id` | TEXT |  | Investor id INV000001-INV005000 |
| `date_id` | INTEGER | FK -> dim_date | Surrogate date key, yyyymmdd |
| `transaction_date` | DATE |  | Transaction date |
| `amfi_code` | INTEGER | FK -> dim_fund | AMFI scheme code; unique per scheme and plan. Join key, not meaningful in itself |
| `transaction_type` | TEXT |  | SIP / Lumpsum / Redemption |
| `amount_inr` | INTEGER |  | Transaction amount, Rs |
| `state` | TEXT |  | Investor's state (12 states) |
| `city` | TEXT |  | Investor's city |
| `city_tier` | TEXT |  | T30 = top 30 cities, B30 = beyond top 30 (AMFI classification) |
| `age_group` | TEXT |  | 18-25 / 26-35 / 36-45 / 46-55 / 56+ |
| `gender` | TEXT |  | Male / Female |
| `annual_income_lakh` | REAL |  | Annual income, Rs lakh |
| `payment_mode` | TEXT |  | UPI / Net Banking / Mandate / Cheque |
| `kyc_status` | TEXT |  | Verified / Pending |
| `below_min_sip` | INTEGER |  | 1 if an SIP is below the scheme's min_sip_amount (flagged in ETL) |

## fact_performance

Return and risk metrics per scheme. Rows: 40. Source file: `07_scheme_performance.csv`. Origin: Computed from NAV history (provided).

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK FK -> dim_fund | AMFI scheme code; unique per scheme and plan. Join key, not meaningful in itself |
| `as_of_date` | DATE |  | Date the metrics refer to (last NAV date) |
| `return_1yr_pct` | REAL |  | 1-year absolute return, % |
| `return_3yr_pct` | REAL |  | 3-year CAGR, % |
| `return_5yr_pct` | REAL |  | 5-year CAGR, % |
| `benchmark_3yr_pct` | REAL |  | Benchmark 3-year CAGR, % |
| `alpha` | REAL |  | Return above benchmark (3yr), % |
| `beta` | REAL |  | Sensitivity to the market (1.0 = moves with it) |
| `sharpe_ratio` | REAL |  | Excess return per unit of total risk |
| `sortino_ratio` | REAL |  | Excess return per unit of downside risk |
| `std_dev_ann_pct` | REAL |  | Annualised standard deviation of daily returns, % |
| `max_drawdown_pct` | REAL |  | Worst peak-to-trough fall, % (negative) |
| `aum_crore` | REAL |  | Assets under management, Rs crore |
| `expense_ratio_pct` | REAL |  | Total expense ratio, % per year |
| `morningstar_rating` | INTEGER |  | 1-5 stars (simulated, based on Sharpe) |
| `risk_grade` | TEXT |  | Risk grade label |
| `negative_sharpe_flag` | INTEGER |  | 1 if Sharpe < 0 (ETL flag) |
| `expense_out_of_range` | INTEGER |  | 1 if expense ratio outside 0.1-2.5% (ETL flag) |

## fact_portfolio

Top equity holdings per fund as of Dec 2025. Rows: 322. Source file: `09_portfolio_holdings.csv`. Origin: AMC monthly portfolio disclosures.

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK FK -> dim_fund | AMFI scheme code; unique per scheme and plan. Join key, not meaningful in itself |
| `stock_symbol` | TEXT | PK | NSE ticker |
| `stock_name` | TEXT |  | Company name |
| `sector` | TEXT |  | Sector |
| `weight_pct` | REAL |  | Weight in the fund's portfolio, % |
| `market_value_cr` | REAL |  | Market value of the holding, Rs crore |
| `current_price_inr` | REAL |  | Share price, Rs |
| `portfolio_date` | DATE |  | Portfolio disclosure date |

## fact_aum

Quarterly AUM for the 10 largest fund houses. Rows: 90. Source file: `03_aum_by_fund_house.csv`. Origin: AMFI quarterly AUM reports.

| Column | Type | Key | Description |
|---|---|---|---|
| `date` | DATE | PK | Calendar date (ISO yyyy-mm-dd) |
| `fund_house` | TEXT | PK | Asset management company (AMC) |
| `aum_lakh_crore` | REAL |  | AUM, Rs lakh crore (1 lakh crore = 100,000 crore) |
| `aum_crore` | REAL |  | Assets under management, Rs crore |
| `num_schemes` | INTEGER |  | Number of schemes managed |

## fact_sip_industry

Industry-wide monthly SIP flows. Rows: 48. Source file: `04_monthly_sip_inflows.csv`. Origin: AMFI Monthly Notes.

| Column | Type | Key | Description |
|---|---|---|---|
| `month` | DATE | PK | Month number, or first day of month in monthly fact tables |
| `sip_inflow_crore` | REAL |  | Monthly SIP inflow, Rs crore |
| `active_sip_accounts_crore` | REAL |  | Active SIP accounts, crore |
| `new_sip_accounts_lakh` | REAL |  | New SIP registrations, lakh |
| `sip_aum_lakh_crore` | REAL |  | SIP AUM, Rs lakh crore |
| `yoy_growth_pct` | REAL |  | SIP inflow growth vs same month last year, % (blank for the first 12 months) |

## fact_category_inflows

Net inflows by fund category, FY25. Rows: 144. Source file: `05_category_inflows.csv`. Origin: AMFI Monthly Notes.

| Column | Type | Key | Description |
|---|---|---|---|
| `month` | DATE | PK | Month number, or first day of month in monthly fact tables |
| `category` | TEXT | PK | Fund category (Large Cap, Liquid, ELSS ...) |
| `net_inflow_crore` | REAL |  | Net inflow (purchases - redemptions), Rs crore |

## fact_folio_count

Industry folio counts by asset class. Rows: 21. Source file: `06_industry_folio_count.csv`. Origin: AMFI.

| Column | Type | Key | Description |
|---|---|---|---|
| `month` | DATE | PK | Month number, or first day of month in monthly fact tables |
| `total_folios_crore` | REAL |  | Total folios, crore |
| `equity_folios_crore` | REAL |  | Equity folios, crore |
| `debt_folios_crore` | REAL |  | Debt folios, crore |
| `hybrid_folios_crore` | REAL |  | Hybrid folios, crore |
| `others_folios_crore` | REAL |  | Other folios (index, ETF, FoF), crore |

## fact_benchmark

Daily closing values of 7 benchmark indices. Rows: 8,050. Source file: `10_benchmark_indices.csv`. Origin: NSE / BSE / CRISIL.

| Column | Type | Key | Description |
|---|---|---|---|
| `date` | DATE | PK | Calendar date (ISO yyyy-mm-dd) |
| `date_id` | INTEGER | FK -> dim_date | Surrogate date key, yyyymmdd |
| `index_name` | TEXT | PK | NIFTY50, NIFTY100, NIFTY_MIDCAP150, BSE_SMALLCAP, NIFTY500, CRISIL_LIQUID, CRISIL_GILT |
| `close_value` | REAL |  | Index closing value |
