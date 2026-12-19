# Mutual Fund Analytics Platform

Bluestock Fintech capstone: an end-to-end ETL pipeline, SQL database and dashboard for Indian mutual fund data (AMFI, mfapi.in, NSE/BSE).

## Structure

```
mf-analytics/
├── data/
│   ├── raw/                 # 10 provided CSVs + live NAV pulls from mfapi.in
│   │   └── live_nav/        # brief's scheme codes (corrected/ = correct live codes)
│   └── processed/           # cleaned outputs (Day 2+)
├── notebooks/               # EDA notebooks
├── sql/                     # schema + queries (Day 2+)
├── dashboard/               # Power BI / Tableau files (Day 5)
├── reports/                 # data quality + code-check reports
├── data_ingestion.py        # load, profile and validate the 10 datasets
├── live_nav_fetch.py        # fetch live NAV from api.mfapi.in
└── requirements.txt
```

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Day 1: Data ingestion

```bash
python data_ingestion.py    # shape / dtypes / head + anomalies for all 10 CSVs -> reports/data_quality_summary.md
python live_nav_fetch.py    # live NAV for 6 schemes -> data/raw/live_nav/, reports/live_nav_code_check.md
```

Key findings:
- All 40 `amfi_code`s in `fund_master` exist in `nav_history` (PASS). Transactions, performance and holdings also join cleanly.
- 880 SIP transactions are below the scheme's minimum SIP amount.
- NAV dates follow a plain weekday calendar, so they include market holidays such as 26 Jan and 15 Aug.
- 5 of the 6 scheme codes in the brief belong to different funds on the live mfapi.in API. The "Bluechip"/"Top 100" funds are now called "Large Cap". See `reports/live_nav_code_check.md` for the correct codes.

_Educational project. Not financial advice._
