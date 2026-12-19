"""
Day 6 - Simple fund recommender.

Input:  investor risk appetite - Low / Moderate / High
Output: top 3 funds by Sharpe ratio within the matching risk grades

    python scripts/recommender.py --risk Moderate
    python scripts/recommender.py --risk High --plan Direct --source computed

Educational only - not investment advice.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
METRICS = ROOT / "reports" / "metrics" / "all_metrics.csv"

# investor risk appetite -> SEBI risk grades that suit it
RISK_MAP = {
    "Low": ["Low"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}


def load_universe(source: str = "provided") -> pd.DataFrame:
    """Fund list with Sharpe from the provided table (default) or computed from NAV (Day 4)."""
    fm = pd.read_csv(PROCESSED / "clean_fund_master.csv")
    perf = pd.read_csv(PROCESSED / "clean_performance.csv")[
        ["amfi_code", "return_1yr_pct", "return_3yr_pct", "sharpe_ratio", "std_dev_ann_pct",
         "max_drawdown_pct", "aum_crore", "risk_grade"]]
    df = fm.merge(perf, on="amfi_code")
    if source == "computed":
        m = pd.read_csv(METRICS)[["amfi_code", "cagr_3yr_pct", "sharpe_ratio", "volatility_ann_pct", "max_drawdown_pct"]]
        df = df.drop(columns=["return_3yr_pct", "sharpe_ratio", "std_dev_ann_pct", "max_drawdown_pct"]).merge(
            m.rename(columns={"cagr_3yr_pct": "return_3yr_pct", "volatility_ann_pct": "std_dev_ann_pct"}), on="amfi_code")
    return df


def recommend(risk: str, top_n: int = 3, plan: str | None = None, source: str = "provided",
              universe: pd.DataFrame | None = None) -> pd.DataFrame:
    """Top `top_n` funds by Sharpe ratio among funds whose risk grade matches `risk`."""
    risk = risk.strip().title()
    if risk not in RISK_MAP:
        raise ValueError(f"risk must be one of {list(RISK_MAP)}, got {risk!r}")
    df = load_universe(source) if universe is None else universe
    pool = df[df.risk_grade.isin(RISK_MAP[risk])]
    if plan:
        pool = pool[pool.plan.str.lower() == plan.lower()]
    cols = ["scheme_name", "sub_category", "plan", "risk_grade", "sharpe_ratio", "return_3yr_pct",
            "std_dev_ann_pct", "max_drawdown_pct", "expense_ratio_pct", "min_sip_amount"]
    out = pool.sort_values(["sharpe_ratio", "return_3yr_pct"], ascending=False).head(top_n)[cols]
    return out.reset_index(drop=True).rename(index=lambda i: i + 1)


def main() -> None:
    ap = argparse.ArgumentParser(description="Recommend top funds for a risk appetite.")
    ap.add_argument("--risk", default=None, choices=list(RISK_MAP), help="Low / Moderate / High (default: all three)")
    ap.add_argument("--plan", choices=["Regular", "Direct"], help="restrict to one plan")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--source", choices=["provided", "computed"], default="provided",
                    help="Sharpe from 07_scheme_performance (provided) or Day 4 NAV metrics (computed)")
    a = ap.parse_args()
    pd.set_option("display.width", 200)
    for risk in [a.risk] if a.risk else list(RISK_MAP):
        print(f"\n=== {risk} risk appetite  (grades: {', '.join(RISK_MAP[risk])}) ===")
        print(recommend(risk, a.top, a.plan, a.source).round(2).to_string())
    print("\nEducational output only - not investment advice.")


if __name__ == "__main__":
    main()
