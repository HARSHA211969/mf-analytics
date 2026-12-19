# scripts

All pipeline code. `run_pipeline.py` in the project root runs the numbered steps in order.

| Script | Day | Purpose |
|---|---|---|
| `data_ingestion.py` | 1 | Load, profile and validate the 10 raw datasets |
| `live_nav_fetch.py` | 1 | Fetch live NAV from api.mfapi.in, check scheme codes |
| `etl_pipeline.py` | 2 | Clean data, build `db/bluestock_mf.db` |
| `run_queries.py` | 2 | Run `sql/queries.sql` |
| `make_data_dictionary.py` | 2 | Generate `data_dictionary.md` |
| `compute_metrics.py` | 4 | Returns, CAGR, Sharpe, Sortino, alpha/beta, drawdown, scorecard |
| `advanced_analytics.py` | 6 | VaR/CVaR, rolling Sharpe, cohorts, SIP continuity, HHI |
| `recommender.py` | 6 | `--risk Low/Moderate/High` gives the top 3 funds by Sharpe |
| `build_report.py` | 7 | `reports/Final_Report.pdf` |
| `presentation_data.py`, `build_presentation.js` | 7 | 12-slide deck (`node`, needs pptxgenjs) |
| `viz_style.py` | - | Shared chart palette and styling |
| `build_*_notebook.py` | - | Generate the notebooks |
