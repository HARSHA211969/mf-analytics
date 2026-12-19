# sql

- `schema.sql` - star schema: `dim_fund`, `dim_date` and 9 fact tables, with constraints and indexes.
- `queries.sql` - 10 analytical queries (top funds by AUM, monthly NAV, SIP YoY, transactions by state, low-cost funds, AMC growth, FY25 category inflows, best fund per category, SIP by age and tier, fund vs NIFTY 100).
- `query_results.md` - output of every query (`python scripts/run_queries.py`).

Run manually: `sqlite3 db/bluestock_mf.db < sql/queries.sql`
