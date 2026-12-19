"""Build notebooks/04_performance_analytics.ipynb."""
from pathlib import Path
import nbformat as nbf
ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# Day 4 - Fund Performance Analytics

Returns, CAGR, Sharpe, Sortino, alpha/beta, max drawdown and a composite scorecard for all 40 schemes,
computed from NAV history by `scripts/compute_metrics.py`.

**Conventions.** 252 trading days a year; periods counted in trading days. Risk-free rate 6.5% (RBI repo proxy).
Sharpe = (Rp - Rf) / std(Rp) x sqrt(252). Sortino uses the std of negative-return days only. Alpha/beta: OLS of daily
fund returns on NIFTY 100 (`scipy.stats.linregress`), alpha = intercept x 252. Max drawdown = min(NAV / running max - 1).
Scorecard ranks are computed within asset class (Equity vs Debt)."""),
code("""import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent / "scripts"))
import pandas as pd, numpy as np, matplotlib.pyplot as plt
import compute_metrics as cm, viz_style as vs
vs.apply(); pd.set_option("display.width", 160); pd.set_option("display.max_columns", 20)
R = cm.build()
m = R["all_metrics"]
print(f"5-year CAGR available for {m.cagr_5yr_pct.notna().sum()} of 40 funds (NAV history is 4.4 years, so 5y is blank)")"""),
md("## CAGR (1y / 3y) and annualised return"),
code("""R["cagr_report"].sort_values("cagr_3yr_pct", ascending=False).round(2).head(15)"""),
md("## Sharpe and Sortino"),
code("""s = m.sort_values("sharpe_ratio")
fig, ax = plt.subplots(figsize=(10, 9))
colors = [vs.SERIES[0] if c == "Equity" else vs.SERIES[1] for c in s.category]
ax.barh(s.scheme_name.str.replace(r" - .*", "", regex=True) + " (" + s.plan.str[0] + ")", s.sharpe_ratio, color=colors, height=0.7)
ax.axvline(0, color=vs.TEXT_2, lw=0.8); ax.grid(axis="y", visible=False)
ax.set_xlabel("Sharpe ratio (Rf 6.5%)"); ax.set_title("Sharpe ratio by scheme")
vs.subtitle(ax, "Blue = equity, orange = debt. (R) Regular, (D) Direct")
vs.save(fig, "18_sharpe_by_scheme"); plt.show()
R["sortino_values"].merge(R["sharpe_values"][["amfi_code", "sharpe_ratio"]]).sort_values("sortino_ratio", ascending=False).round(2).head(10)"""),
md("## Alpha and beta vs NIFTY 100"),
code("""R["alpha_beta"].sort_values("alpha_annual_pct", ascending=False).round(3).head(10)"""),
md("""> **Data caveat.** Beta is ~0 and R-squared ~0 for every fund, because the NAV series in this dataset were simulated
independently of the index series. Alpha therefore comes out close to each fund's own annualised return. See
`reports/metrics/metric_validation.md`; with real NAVs the same code gives meaningful betas (~0.9 for large caps)."""),
code("""print(open(cm.OUT / "metric_validation.md").read())"""),
md("## Maximum drawdown"),
code("""d = m.sort_values("max_drawdown_pct").head(12)
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(d.scheme_name.str.replace(r" - .*", "", regex=True) + " (" + d.plan.str[0] + ")", d.max_drawdown_pct, color=vs.SERIES[7], height=0.65)
for i, (v, p_, t_) in enumerate(zip(d.max_drawdown_pct, d.peak_date, d.trough_date)):
    ax.text(v, i, f" {v:.1f}%  ({p_} to {t_})", va="center", ha="right", fontsize=8, color="white")
ax.invert_yaxis(); ax.grid(axis="y", visible=False); ax.set_xlabel("Max drawdown (%)")
ax.set_title("12 deepest drawdowns and when they happened")
vs.save(fig, "19_max_drawdown"); plt.show()"""),
md("## Fund scorecard (0-100)\nScore = 30% x 3yr-return rank + 25% x Sharpe rank + 20% x alpha rank + 15% x expense-ratio rank (inverse) + 10% x max-drawdown rank (inverse)."),
code("""sc = R["fund_scorecard"]
for cat_ in ["Equity", "Debt"]:
    print(f"\\nTop 5 {cat_} funds")
    print(sc[sc.category == cat_].head(5)[["scheme_name", "cagr_3yr_pct", "sharpe_ratio", "expense_ratio_pct", "max_drawdown_pct", "score", "score_provided_metrics"]].round(2).to_string(index=False))
print("\\nBest and worst per sub-category (by score)")
g = sc.sort_values("score", ascending=False).groupby("sub_category")
print(pd.DataFrame({"best": g.scheme_name.first(), "best_score": g.score.first(), "worst": g.scheme_name.last(), "worst_score": g.score.last()}).to_string())"""),
md("## Benchmark comparison"),
code("""from IPython.display import Image
Image(str(vs.CHART_DIR / "benchmark_chart.png"))"""),
md("""## Takeaways

- Mid-cap funds dominate the NAV-based top 5 (HDFC Mid-Cap, ICICI Pru Midcap, Axis Midcap). Mirae Asset Large Cap ranks #1 on the best Sharpe ratio in the set.
- All five top equity funds beat NIFTY 50 and NIFTY 100 by a wide margin over 3 years in this dataset. Tracking errors of about 19-24% show they behave nothing like the index.
- 5-year CAGR can't be computed: the NAV history covers 4.4 years.
- NAV-based and provided metrics disagree (correlation 0.16 between the two scores). The dashboard shows both, and the report flags it as the main data limitation."""),
]
nb = nbf.v4.new_notebook(); nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, ROOT / "notebooks" / "04_performance_analytics.ipynb")
