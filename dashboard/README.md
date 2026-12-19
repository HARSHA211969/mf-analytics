# Dashboard

A 4-page interactive dashboard built with **Streamlit + Plotly**, reading `db/bluestock_mf.db`.
Power BI Desktop is Windows-only, so Streamlit (a bonus option in the brief) is used instead.

```bash
streamlit run dashboard/app.py        # opens http://localhost:8501
```

| Page | Contents | Filters |
|---|---|---|
| 1. Industry Overview | KPI cards (AUM, SIP inflow, folios, schemes), top-10 AMC AUM trend, AUM by fund house, folios by asset class, AUM growth | Fund house, year range |
| 2. Fund Performance | Risk-return bubble chart, sortable scorecard (click a row to drill through), NAV vs benchmark | Fund house, category, plan, metric source |
| 3. Investor Analytics | Value by state, SIP/Lumpsum/Redemption split, average SIP by age, monthly transaction count | State, age group, city tier |
| 4. SIP & Market Trends | SIP inflow and NIFTY 50 (two aligned charts, not a dual axis), category inflow heat map, top 5 categories FY25, SIP KPIs | Year range, category |

Every chart has hover tooltips. Static exports: `page1-4_*.png` and `Dashboard.pdf` (regenerate with `python dashboard/export_screenshots.py` while the app runs).

**Publishing:** push the repo to GitHub, then deploy free on [Streamlit Community Cloud](https://share.streamlit.io) by pointing it at `dashboard/app.py`.

**Power BI / Tableau:** to build the same pages there, import the CSVs in `data/processed/` (or connect to `db/bluestock_mf.db` via the SQLite ODBC driver) and join on `amfi_code`.
