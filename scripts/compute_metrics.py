"""
Day 4 - Fund performance and risk metrics computed from NAV history.

Outputs (reports/metrics/):
  returns_computed.csv  daily returns for every fund
  cagr_report.csv       1y / 3y / 5y CAGR and annualised return
  sharpe_values.csv     Sharpe ratio (Rf = 6.5%)
  sortino_values.csv    Sortino ratio
  alpha_beta.csv        OLS alpha & beta vs NIFTY 100, plus tracking error
  max_drawdown.csv      max drawdown with peak / trough / recovery dates
  fund_scorecard.csv    composite 0-100 score
  reports/charts/benchmark_chart.png

Conventions
  * 252 trading days a year; periods are counted in rows (trading days), not calendar days.
  * Risk-free rate 6.5% a year (RBI repo-rate proxy), converted to a daily rate.
  * Metrics use the full NAV history (Jan 2022 - May 2026) unless the name says otherwise.

Run:  python scripts/compute_metrics.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import viz_style as vs

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "metrics"

TRADING_DAYS = 252
RF_ANNUAL = 0.065
RF_DAILY = (1 + RF_ANNUAL) ** (1 / TRADING_DAYS) - 1
MARKET_INDEX = "NIFTY100"

# fund_master.benchmark -> index available in 10_benchmark_indices.csv (closest proxy)
BENCHMARK_PROXY = {
    "NIFTY 100 TRI": "NIFTY100", "NIFTY 50 TRI": "NIFTY50", "NIFTY 500 TRI": "NIFTY500",
    "NIFTY Midcap 150 TRI": "NIFTY_MIDCAP150", "NIFTY Midcap 50 TRI": "NIFTY_MIDCAP150",
    "NIFTY Large Midcap 250 TRI": "NIFTY500", "BSE 250 SmallCap TRI": "BSE_SMALLCAP",
    "CRISIL Liquid Fund AI Index": "CRISIL_LIQUID", "CRISIL Short Term Bond Index": "CRISIL_GILT",
    "CRISIL Dynamic Gilt Index": "CRISIL_GILT",
}


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    fm = pd.read_csv(PROCESSED / "clean_fund_master.csv")
    nav = pd.read_csv(PROCESSED / "clean_nav.csv", parse_dates=["date"])
    bench = pd.read_csv(PROCESSED / "clean_benchmarks.csv", parse_dates=["date"])
    nav_w = nav.pivot(index="date", columns="amfi_code", values="nav").sort_index()
    bench_w = bench.pivot(index="date", columns="index_name", values="close_value").sort_index()
    return fm, nav_w, bench_w


def daily_returns(nav_w: pd.DataFrame) -> pd.DataFrame:
    """daily_return = nav_t / nav_(t-1) - 1"""
    return nav_w.pct_change().iloc[1:]


def annualised_return(r: pd.Series) -> float:
    """(1 + daily_return).prod() ** (252 / n) - 1"""
    r = r.dropna()
    return (1 + r).prod() ** (TRADING_DAYS / len(r)) - 1


def cagr(nav: pd.Series, years: int) -> float:
    """CAGR over the last `years` years, counted as 252 trading days per year."""
    nav = nav.dropna()
    n = years * TRADING_DAYS
    if len(nav) <= n:
        return np.nan
    return (nav.iloc[-1] / nav.iloc[-1 - n]) ** (1 / years) - 1


def sharpe(r: pd.Series) -> float:
    """(Rp - Rf) / std(Rp), annualised with sqrt(252)."""
    ex = r.dropna() - RF_DAILY
    return ex.mean() / r.std() * np.sqrt(TRADING_DAYS)


def sortino(r: pd.Series) -> float:
    """(Rp - Rf) / downside std, where downside std uses only negative-return days."""
    r = r.dropna()
    downside = r[r < 0].std()
    return (r.mean() - RF_DAILY) / downside * np.sqrt(TRADING_DAYS)


def alpha_beta(r: pd.Series, m: pd.Series) -> dict:
    """OLS of fund returns on market returns: beta = slope, alpha = intercept * 252."""
    d = pd.concat([r, m], axis=1, keys=["f", "m"]).dropna()
    res = stats.linregress(d["m"], d["f"])
    return {"beta": res.slope, "alpha_annual_pct": res.intercept * TRADING_DAYS * 100,
            "r_squared": res.rvalue ** 2, "beta_p_value": res.pvalue}


def tracking_error(r: pd.Series, b: pd.Series) -> float:
    d = (r - b).dropna()
    return d.std() * np.sqrt(TRADING_DAYS)


def max_drawdown(nav: pd.Series) -> dict:
    """max_dd = min(NAV / running_max - 1), with the dates of the worst episode."""
    nav = nav.dropna()
    dd = nav / nav.cummax() - 1
    trough = dd.idxmin()
    peak = nav[:trough].idxmax()
    after = nav[trough:]
    recovered = after[after >= nav[peak]]
    rec_date = recovered.index[0] if len(recovered) else pd.NaT
    return {"max_drawdown_pct": dd.min() * 100, "peak_date": peak.date(), "trough_date": trough.date(),
            "recovery_date": rec_date.date() if pd.notna(rec_date) else None,
            "days_peak_to_trough": int((nav.index.get_loc(trough) - nav.index.get_loc(peak))),
            "recovered": pd.notna(rec_date)}


def pct_rank(s: pd.Series, ascending: bool = True) -> pd.Series:
    """0-100 percentile rank; higher is better when ascending=True."""
    return s.rank(pct=True, ascending=ascending) * 100


def build() -> dict[str, pd.DataFrame]:
    OUT.mkdir(parents=True, exist_ok=True)
    fm, nav_w, bench_w = load()
    rets = daily_returns(nav_w)
    bret = bench_w.pct_change().iloc[1:]
    info = fm.set_index("amfi_code")[["scheme_name", "fund_house", "category", "sub_category", "plan",
                                      "benchmark", "expense_ratio_pct", "risk_category"]]

    # 1. returns
    long = rets.stack().rename("daily_return").reset_index()
    long["daily_return_pct"] = long["daily_return"] * 100
    long.to_csv(OUT / "returns_computed.csv", index=False)

    rows = []
    for code in nav_w.columns:
        r, nav = rets[code], nav_w[code]
        bidx = BENCHMARK_PROXY[info.loc[code, "benchmark"]]
        ab = alpha_beta(r, bret[MARKET_INDEX])
        dd = max_drawdown(nav)
        rows.append({
            "amfi_code": code,
            "return_1yr_pct": cagr(nav, 1) * 100,
            "cagr_3yr_pct": cagr(nav, 3) * 100,
            "cagr_5yr_pct": cagr(nav, 5) * 100,
            "annualised_return_pct": annualised_return(r) * 100,
            "volatility_ann_pct": r.std() * np.sqrt(TRADING_DAYS) * 100,
            "sharpe_ratio": sharpe(r),
            "sortino_ratio": sortino(r),
            **ab,
            "tracking_error_nifty100_pct": tracking_error(r, bret[MARKET_INDEX]) * 100,
            "own_benchmark_index": bidx,
            "tracking_error_own_bench_pct": tracking_error(r, bret[bidx]) * 100,
            "excess_3yr_vs_own_bench_pct": (cagr(nav, 3) - cagr(bench_w[bidx], 3)) * 100,
            **dd,
        })
    m = info.join(pd.DataFrame(rows).set_index("amfi_code")).reset_index()

    # 2-6. individual reports
    base = ["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]
    reports = {
        "cagr_report": m[base + ["return_1yr_pct", "cagr_3yr_pct", "cagr_5yr_pct", "annualised_return_pct"]],
        "sharpe_values": m[base + ["annualised_return_pct", "volatility_ann_pct", "sharpe_ratio"]],
        "sortino_values": m[base + ["annualised_return_pct", "sortino_ratio"]],
        "alpha_beta": m[base + ["alpha_annual_pct", "beta", "r_squared", "beta_p_value",
                                "tracking_error_nifty100_pct", "own_benchmark_index",
                                "tracking_error_own_bench_pct", "excess_3yr_vs_own_bench_pct"]],
        "max_drawdown": m[base + ["max_drawdown_pct", "peak_date", "trough_date", "recovery_date",
                                  "days_peak_to_trough", "recovered"]],
    }

    # 7. scorecard: ranks computed within asset class (Equity vs Debt) so a liquid fund
    #    is not scored against a small-cap fund
    g = m.groupby("category")
    m["rank_3yr_return"] = g["cagr_3yr_pct"].transform(pct_rank)
    m["rank_sharpe"] = g["sharpe_ratio"].transform(pct_rank)
    m["rank_alpha"] = g["alpha_annual_pct"].transform(pct_rank)
    m["rank_expense_inv"] = g["expense_ratio_pct"].transform(lambda s: pct_rank(s, ascending=False))
    m["rank_max_dd_inv"] = g["max_drawdown_pct"].transform(pct_rank)  # less negative = better
    m["score"] = (0.30 * m["rank_3yr_return"] + 0.25 * m["rank_sharpe"] + 0.20 * m["rank_alpha"]
                  + 0.15 * m["rank_expense_inv"] + 0.10 * m["rank_max_dd_inv"]).round(1)
    m["rank_in_category"] = m.groupby("category")["score"].rank(ascending=False, method="min").astype(int)
    m["rank_in_sub_category"] = m.groupby("sub_category")["score"].rank(ascending=False, method="min").astype(int)

    # Same formula on the provided 07_scheme_performance.csv metrics, for comparison.
    # The NAV series in this dataset are simulated independently of the indices, so NAV-based
    # beta is ~0 and alpha ~ the fund's own return; the provided metrics are the more realistic
    # view of each fund. Both scores are kept and the gap is reported.
    prov = pd.read_csv(PROCESSED / "clean_performance.csv").set_index("amfi_code")
    pm = m.set_index("amfi_code").join(prov[["return_3yr_pct", "sharpe_ratio", "alpha", "beta",
                                             "max_drawdown_pct"]], rsuffix="_provided")
    gp = pm.groupby("category")
    pm["score_provided_metrics"] = (
        0.30 * gp["return_3yr_pct"].transform(pct_rank)
        + 0.25 * gp["sharpe_ratio_provided"].transform(pct_rank)
        + 0.20 * gp["alpha"].transform(pct_rank)
        + 0.15 * gp["expense_ratio_pct"].transform(lambda s: pct_rank(s, ascending=False))
        + 0.10 * gp["max_drawdown_pct_provided"].transform(pct_rank)).round(1)
    m["score_provided_metrics"] = pm["score_provided_metrics"].values
    m["provided_return_3yr_pct"] = pm["return_3yr_pct"].values
    m["provided_sharpe"] = pm["sharpe_ratio_provided"].values
    m["provided_beta"] = pm["beta_provided"].values
    reports["fund_scorecard"] = m[base + ["category", "cagr_3yr_pct", "sharpe_ratio", "alpha_annual_pct",
                                          "expense_ratio_pct", "max_drawdown_pct", "rank_3yr_return",
                                          "rank_sharpe", "rank_alpha", "rank_expense_inv", "rank_max_dd_inv",
                                          "score", "rank_in_category", "rank_in_sub_category",
                                          "score_provided_metrics"]
                                  ].sort_values(["category", "score"], ascending=[False, False])
    reports["all_metrics"] = m

    for name, df in reports.items():
        df.round(4).to_csv(OUT / f"{name}.csv", index=False)
    validation_note(m)
    benchmark_chart(m, nav_w, bench_w)
    return reports


def validation_note(m: pd.DataFrame) -> None:
    """Compare NAV-computed metrics with the provided scheme_performance table."""
    c3 = m["cagr_3yr_pct"].corr(m["provided_return_3yr_pct"])
    cs = m["sharpe_ratio"].corr(m["provided_sharpe"])
    cscore = m["score"].corr(m["score_provided_metrics"])
    lines = [
        "# Metric validation: NAV-computed vs provided",
        "",
        "| Check | Value |", "|---|---:|",
        f"| Median beta vs NIFTY 100 (NAV-computed) | {m['beta'].median():.3f} |",
        f"| Median R-squared vs NIFTY 100 | {m['r_squared'].median():.4f} |",
        f"| Median beta (provided table) | {m['provided_beta'].median():.2f} |",
        f"| Correlation: computed vs provided 3yr return | {c3:.2f} |",
        f"| Correlation: computed vs provided Sharpe | {cs:.2f} |",
        f"| Correlation: NAV score vs provided-metrics score | {cscore:.2f} |",
        "",
        "**What this means.** The formulas follow the brief (OLS on NIFTY 100 daily returns, alpha = intercept x 252). "
        "But the NAV series in `02_nav_history.csv` were simulated independently of the index series in "
        "`10_benchmark_indices.csv` (and of each other: average pairwise correlation ~0.00). So NAV-based beta is ~0, "
        "R-squared is ~0, and alpha is roughly the fund's own annualised return. The provided "
        "`07_scheme_performance.csv` reflects real-world behaviour (beta ~0.9) and does not match the NAV file.",
        "",
        "`fund_scorecard.csv` therefore carries both `score` (brief's method, NAV-computed) and "
        "`score_provided_metrics` (same weights, provided metrics). With real NAV data both would agree.",
    ]
    (OUT / "metric_validation.md").write_text("\n".join(lines) + "\n")


def benchmark_chart(m: pd.DataFrame, nav_w: pd.DataFrame, bench_w: pd.DataFrame) -> None:
    """Top 5 equity funds by score vs NIFTY 50 and NIFTY 100 over the last 3 years."""
    vs.apply()
    start = nav_w.index[-1 - 3 * TRADING_DAYS]
    top = m[m.category == "Equity"].nlargest(5, "score")
    fig, ax = plt.subplots(figsize=(11, 5.4))
    lines = []
    for i, (_, f) in enumerate(top.iterrows()):
        s = nav_w.loc[start:, f.amfi_code]
        s = s / s.iloc[0] * 100
        ax.plot(s.index, s, color=vs.SERIES[i], lw=1.8)
        lines.append((s.iloc[-1], f"{f.scheme_name.split(' - ')[0]} ({f.plan[0]})  TE {f.tracking_error_nifty100_pct:.1f}%", vs.TEXT))
    for idx, ls in [("NIFTY50", "--"), ("NIFTY100", ":")]:
        b = bench_w.loc[start:, idx]
        b = b / b.iloc[0] * 100
        ax.plot(b.index, b, color=vs.TEXT_2, lw=1.6, ls=ls)
        lines.append((b.iloc[-1], idx.replace("NIFTY", "NIFTY "), vs.TEXT_2))
    lines.sort(key=lambda t: -t[0])
    y_prev = None
    span = ax.get_ylim()[1] - ax.get_ylim()[0]
    for v, label, col in lines:
        y = v if y_prev is None else min(v, y_prev - span * 0.045)
        ax.text(nav_w.index[-1] + pd.Timedelta(days=12), y, label, va="center", fontsize=8, color=col)
        y_prev = y
    ax.set_xlim(start, nav_w.index[-1] + pd.Timedelta(days=330))
    ax.set_ylabel(f"Indexed ({start:%b %Y} = 100)")
    ax.set_title("Top 5 equity funds by scorecard vs NIFTY 50 and NIFTY 100, last 3 years")
    vs.subtitle(ax, "TE = annualised tracking error vs NIFTY 100. R = Regular plan, D = Direct.")
    vs.save(fig, "benchmark_chart")
    plt.close(fig)


if __name__ == "__main__":
    r = build()
    sc = r["fund_scorecard"]
    print(sc.head(10)[["scheme_name", "category", "cagr_3yr_pct", "sharpe_ratio", "score"]].to_string(index=False))
    print(f"\nWrote {len(r)} files to {OUT.relative_to(ROOT)} and reports/charts/benchmark_chart.png")
