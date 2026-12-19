# data

- `raw/` - the 10 provided CSVs (`01_fund_master.csv` ... `10_benchmark_indices.csv`) and `live_nav/`, NAV pulled from api.mfapi.in by `scripts/live_nav_fetch.py` (`live_nav/corrected/` holds the correct current codes).
- `processed/` - cleaned outputs of `scripts/etl_pipeline.py` (`clean_*.csv`), also loaded into `db/bluestock_mf.db`.

Raw files are never edited; rerun `python run_pipeline.py` to regenerate `processed/`.
