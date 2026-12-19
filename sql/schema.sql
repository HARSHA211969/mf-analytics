-- Bluestock MF Analytics - SQLite star schema
-- Dimensions: dim_fund, dim_date
-- Facts: fact_nav, fact_transactions, fact_performance, fact_portfolio,
--        fact_aum, fact_sip_industry, fact_category_inflows, fact_folio_count,
--        fact_benchmark

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_portfolio;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_sip_industry;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_folio_count;
DROP TABLE IF EXISTS fact_benchmark;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

CREATE TABLE dim_fund (
    amfi_code           INTEGER PRIMARY KEY,
    fund_house          TEXT NOT NULL,
    scheme_name         TEXT NOT NULL,
    category            TEXT NOT NULL,          -- Equity / Debt
    sub_category        TEXT NOT NULL,          -- Large Cap, Mid Cap, Liquid ...
    plan                TEXT NOT NULL CHECK (plan IN ('Regular', 'Direct')),
    launch_date         DATE,
    benchmark           TEXT,
    expense_ratio_pct   REAL CHECK (expense_ratio_pct > 0),
    exit_load_pct       REAL,
    min_sip_amount      INTEGER,
    min_lumpsum_amount  INTEGER,
    fund_manager        TEXT,
    risk_category       TEXT,
    sebi_category_code  TEXT
);

CREATE TABLE dim_date (
    date_id     INTEGER PRIMARY KEY,                -- yyyymmdd
    date        DATE NOT NULL UNIQUE,
    year        INTEGER NOT NULL,
    quarter     INTEGER NOT NULL,
    month       INTEGER NOT NULL,
    month_name  TEXT NOT NULL,
    day         INTEGER NOT NULL,
    weekday     TEXT NOT NULL,
    is_weekday  INTEGER NOT NULL,                   -- 1 = Mon-Fri
    fy          TEXT NOT NULL                       -- Indian financial year, e.g. FY25
);

CREATE TABLE fact_nav (
    amfi_code         INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
    date_id           INTEGER NOT NULL REFERENCES dim_date(date_id),
    nav_date          DATE NOT NULL,
    nav               REAL NOT NULL CHECK (nav > 0),
    daily_return_pct  REAL,
    PRIMARY KEY (amfi_code, date_id)
);

CREATE TABLE fact_transactions (
    tx_id               INTEGER PRIMARY KEY,
    investor_id         TEXT NOT NULL,
    date_id             INTEGER NOT NULL REFERENCES dim_date(date_id),
    transaction_date    DATE NOT NULL,
    amfi_code           INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
    transaction_type    TEXT NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr          INTEGER NOT NULL CHECK (amount_inr > 0),
    state               TEXT,
    city                TEXT,
    city_tier           TEXT,
    age_group           TEXT,
    gender              TEXT,
    annual_income_lakh  REAL,
    payment_mode        TEXT,
    kyc_status          TEXT,
    below_min_sip       INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE fact_performance (
    amfi_code             INTEGER PRIMARY KEY REFERENCES dim_fund(amfi_code),
    as_of_date            DATE,
    return_1yr_pct        REAL,
    return_3yr_pct        REAL,
    return_5yr_pct        REAL,
    benchmark_3yr_pct     REAL,
    alpha                 REAL,
    beta                  REAL,
    sharpe_ratio          REAL,
    sortino_ratio         REAL,
    std_dev_ann_pct       REAL,
    max_drawdown_pct      REAL,
    aum_crore             REAL,
    expense_ratio_pct     REAL,
    morningstar_rating    INTEGER,
    risk_grade            TEXT,
    negative_sharpe_flag  INTEGER NOT NULL DEFAULT 0,
    expense_out_of_range  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE fact_portfolio (
    amfi_code          INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
    stock_symbol       TEXT NOT NULL,
    stock_name         TEXT,
    sector             TEXT,
    weight_pct         REAL,
    market_value_cr    REAL,
    current_price_inr  REAL,
    portfolio_date     DATE,
    PRIMARY KEY (amfi_code, stock_symbol)
);

CREATE TABLE fact_aum (
    date            DATE NOT NULL,
    fund_house      TEXT NOT NULL,
    aum_lakh_crore  REAL,
    aum_crore       REAL,
    num_schemes     INTEGER,
    PRIMARY KEY (date, fund_house)
);

CREATE TABLE fact_sip_industry (
    month                      DATE PRIMARY KEY,  -- first day of month
    sip_inflow_crore           REAL,
    active_sip_accounts_crore  REAL,
    new_sip_accounts_lakh      REAL,
    sip_aum_lakh_crore         REAL,
    yoy_growth_pct             REAL
);

CREATE TABLE fact_category_inflows (
    month             DATE NOT NULL,
    category          TEXT NOT NULL,
    net_inflow_crore  REAL,
    PRIMARY KEY (month, category)
);

CREATE TABLE fact_folio_count (
    month                 DATE PRIMARY KEY,
    total_folios_crore    REAL,
    equity_folios_crore   REAL,
    debt_folios_crore     REAL,
    hybrid_folios_crore   REAL,
    others_folios_crore   REAL
);

CREATE TABLE fact_benchmark (
    date         DATE NOT NULL,
    date_id      INTEGER NOT NULL REFERENCES dim_date(date_id),
    index_name   TEXT NOT NULL,
    close_value  REAL NOT NULL,
    PRIMARY KEY (date, index_name)
);

CREATE INDEX idx_nav_code_date   ON fact_nav (amfi_code, nav_date);
CREATE INDEX idx_nav_date        ON fact_nav (nav_date);
CREATE INDEX idx_tx_code         ON fact_transactions (amfi_code);
CREATE INDEX idx_tx_date         ON fact_transactions (transaction_date);
CREATE INDEX idx_tx_investor     ON fact_transactions (investor_id);
CREATE INDEX idx_bench_idx_date  ON fact_benchmark (index_name, date);
