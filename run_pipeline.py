"""
Master pipeline: rebuilds every output of the project from data/raw/.

    python run_pipeline.py                 # full run (fetches live NAV from mfapi.in)
    python run_pipeline.py --offline       # skip the live API step
    python run_pipeline.py --notebooks     # also re-execute the Jupyter notebooks

Steps
  1. data_ingestion      profile + validate the 10 raw CSVs
  2. live_nav_fetch      live NAV from api.mfapi.in (skipped with --offline)
  3. etl_pipeline        clean -> data/processed/, load db/bluestock_mf.db
  4. run_queries         10 SQL queries -> sql/query_results.md
  5. data_dictionary     data_dictionary.md
  6. compute_metrics     Day 4 performance metrics + scorecard
  7. advanced_analytics  Day 6 VaR, cohorts, HHI ...
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
STEPS = [
    ("Data ingestion & validation", "data_ingestion.py", False),
    ("Live NAV fetch (mfapi.in)", "live_nav_fetch.py", True),
    ("Clean + load SQLite", "etl_pipeline.py", False),
    ("SQL queries", "run_queries.py", False),
    ("Data dictionary", "make_data_dictionary.py", False),
    ("Performance metrics", "compute_metrics.py", False),
    ("Advanced analytics", "advanced_analytics.py", False),
]
NOTEBOOKS = ["01_day1_fund_master_exploration.ipynb", "03_eda_analysis.ipynb",
             "04_performance_analytics.ipynb", "05_advanced_analytics.ipynb"]


def run(cmd: list[str], cwd: Path) -> None:
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout[-2000:], res.stderr[-3000:], sep="\n")
        raise SystemExit(f"FAILED: {' '.join(cmd)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="skip the live mfapi.in fetch")
    ap.add_argument("--notebooks", action="store_true", help="re-execute the notebooks too")
    a = ap.parse_args()

    t0 = time.time()
    for i, (label, script, needs_net) in enumerate(STEPS, 1):
        if needs_net and a.offline:
            print(f"[{i}/{len(STEPS)}] {label:<32} skipped (--offline)")
            continue
        t = time.time()
        run([sys.executable, str(SCRIPTS / script)], ROOT)
        print(f"[{i}/{len(STEPS)}] {label:<32} done in {time.time() - t:5.1f}s")

    if a.notebooks:
        for nb in NOTEBOOKS:
            t = time.time()
            run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", nb],
                ROOT / "notebooks")
            print(f"      notebook {nb:<40} done in {time.time() - t:5.1f}s")

    print(f"\nPipeline finished in {time.time() - t0:.0f}s. Database: db/bluestock_mf.db")
    print("Dashboard: streamlit run dashboard/app.py")


if __name__ == "__main__":
    main()
