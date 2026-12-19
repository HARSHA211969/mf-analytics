# Mutual Fund Analytics Platform

**Bluestock Fintech - Capstone Project I.** An end-to-end analytics platform for 40 Indian mutual fund schemes:
an automated ETL pipeline, a SQLite star-schema database, EDA and performance notebooks, risk analytics, and a
4-page interactive dashboard.

| | |
|---|---|
| **Final report** | [`reports/Final_Report.pdf`](reports/Final_Report.pdf) (18 pages) |
| **Slides** | [`reports/Bluestock_MF_Presentation.pptx`](reports/Bluestock_MF_Presentation.pptx) (12 slides) |
| **Dashboard** | `streamlit run dashboard/app.py` - screenshots in [`dashboard/Dashboard.pdf`](dashboard/Dashboard.pdf) |
| **Database** | [`db/bluestock_mf.db`](db/) - schema in [`sql/schema.sql`](sql/schema.sql) |

![Fund Performance page](dashboard/page2_fund_performance.png)

## Quick start

```bash
git clone https://github.com/HARSHA211969/mf-analytics.git && cd mf-analytics
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python run_pipeline.py --notebooks     # rebuilds everything (~40 s); add --offline to skip the live API
streamlit run dashboard/app.py         # dashboard at http://localhost:8501
python scripts/recommender.py --risk Moderate
```

## Project structure

```
mf-analytics/
├── run_pipeline.py              master ETL script (runs every step below)
├── data/
│   ├── raw/                     10 provided CSVs + live_nav/ (mfapi.in pulls)
│   └── processed/               10 cleaned CSVs (clean_*.csv)
├── db/bluestock_mf.db           SQLite star schema (11 tables)
├── sql/
│   ├── schema.sql               CREATE TABLE statements, constraints, indexes
│   ├── queries.sql              10 analytical queries
│   └── query_results.md         their output
├── scripts/
│   ├── data_ingestion.py        Day 1  load, profile, validate the 10 datasets
│   ├── live_nav_fetch.py        Day 1  live NAV from api.mfapi.in, scheme-code check
│   ├── etl_pipeline.py          Day 2  clean + load SQLite
│   ├── run_queries.py           Day 2  run sql/queries.sql
│   ├── make_data_dictionary.py  Day 2  data_dictionary.md
│   ├── compute_metrics.py       Day 4  CAGR, Sharpe, Sortino, alpha/beta, drawdown, scorecard
│   ├── advanced_analytics.py    Day 6  VaR/CVaR, rolling Sharpe, cohorts, SIP continuity, HHI
│   ├── recommender.py           Day 6  top funds for a risk appetite
│   ├── build_report.py          Day 7  Final_Report.pdf
│   ├── build_presentation.js    Day 7  12-slide deck (pptxgenjs)
│   └── viz_style.py, build_*_notebook.py   chart style and notebook builders
├── notebooks/
│   ├── 01_day1_fund_master_exploration.ipynb
│   ├── 03_eda_analysis.ipynb               17 charts + 10 findings
│   ├── 04_performance_analytics.ipynb
│   └── 05_advanced_analytics.ipynb
├── dashboard/                   app.py (Streamlit), 4 page PNGs, Dashboard.pdf
├── reports/
│   ├── charts/                  22 PNG charts + interactive HTML
│   ├── metrics/                 Day 4 CSVs + metric_validation.md
│   ├── advanced/                Day 6 CSVs
│   ├── data_quality_summary.md, live_nav_code_check.md, EDA_Findings.md
│   └── Final_Report.pdf, Bluestock_MF_Presentation.pptx
└── data_dictionary.md
```

## What each day delivered

| Day | Focus | Key outputs |
|---|---|---|
| 1 | Setup + ingestion | `data_ingestion.py`, `live_nav_fetch.py`, data-quality summary |
| 2 | Cleaning + SQL | 10 clean CSVs, `bluestock_mf.db`, `schema.sql`, `queries.sql`, `data_dictionary.md` |
| 3 | EDA | `03_eda_analysis.ipynb`, 17 charts, `EDA_Findings.md` |
| 4 | Performance | `fund_scorecard.csv`, `alpha_beta.csv`, `cagr_report.csv`, benchmark chart |
| 5 | Dashboard | Streamlit app (4 pages, filters, drill-through), `Dashboard.pdf` |
| 6 | Advanced analytics | `var_cvar_report.csv`, `rolling_sharpe_chart.png`, cohorts, `recommender.py`, sector HHI |
| 7 | Report + release | `Final_Report.pdf`, 12-slide deck, `run_pipeline.py`, this README |

## Key findings

- SIP inflows grew **2.7x** to an all-time high of **Rs 31,002 Cr** (Dec 2025); folios doubled to 26.12 crore.
- The top 3 AMCs (SBI, ICICI Prudential, HDFC) hold ~52% of top-10 AUM; liquid funds took ~48% of FY25 inflows.
- Mid-cap funds dominate the risk-adjusted scorecard; small caps carry the worst tail risk (95% daily VaR ~ -2.6%).
- Direct plans cost 0.57 pp less than Regular plans on average.

## Data notes

- **Scheme codes:** 5 of the 6 codes in the Day 1 brief map to different funds on the live mfapi.in API, because
  the funds were renamed from "Bluechip"/"Top 100" to "Large Cap". Both sets are fetched; see `reports/live_nav_code_check.md`.
- **Simulated NAVs:** the provided NAV paths are independent of the index series, so NAV-based beta is ~0. This is
  detected and documented in `reports/metrics/metric_validation.md`, and the dashboard can switch to the provided metrics.
- **Dashboard tool:** Power BI Desktop is Windows-only, so the dashboard uses Streamlit (a bonus option in the brief).
  To publish it, deploy `dashboard/app.py` on [Streamlit Community Cloud](https://share.streamlit.io).

_Educational project. Data from AMFI India, mfapi.in and NSE/BSE. Not investment advice._
