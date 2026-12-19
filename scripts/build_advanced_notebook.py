"""Build notebooks/05_advanced_analytics.ipynb."""
from pathlib import Path
import nbformat as nbf
ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# Day 6 - Advanced Analytics + Risk Metrics

Historical VaR/CVaR, rolling Sharpe, investor cohorts, SIP continuity, a simple recommender and sector concentration (HHI).
Logic lives in `scripts/advanced_analytics.py` and `scripts/recommender.py`; outputs go to `reports/advanced/`."""),
code("""import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent / "scripts"))
import pandas as pd
from IPython.display import Image, display
import advanced_analytics as aa, recommender as rec, viz_style as vs
pd.set_option("display.width", 160); pd.set_option("display.max_columns", 20)
R = aa.main()"""),
md("## 1. Historical VaR and CVaR (95%, daily)\nVaR = 5th percentile of daily returns. CVaR = average of the returns at or below that level (the expected loss on a bad day)."),
code("""v = R["var_cvar_report"]
print(v.groupby("category")[["var_95_daily_pct", "cvar_95_daily_pct"]].median().round(2))
v.head(8)[["scheme_name", "var_95_daily_pct", "cvar_95_daily_pct", "worst_day_pct", "var_95_on_1_lakh_inr"]].round(2)"""),
md("## 2. Rolling 90-day Sharpe"),
code("""display(Image(str(vs.CHART_DIR / "rolling_sharpe_chart.png")))
rs = R["rolling_sharpe"]
print(pd.DataFrame({"median": rs.median(), "share_of_days_negative_%": (rs < 0).mean() * 100, "latest": rs.iloc[-1]}).round(2))"""),
md("## 3. Investor cohorts (first transaction year / quarter)"),
code("""R["cohort_analysis"].drop(columns=["total_redeemed_inr"])"""),
md("## 4. SIP continuity\nInvestors with 6+ SIP transactions; average gap between consecutive SIP dates; at-risk if the average gap is over 35 days."),
code("""sc = R["sip_continuity"]
print(f"{len(sc):,} investors with 6+ SIPs | median average gap {sc.avg_gap_days.median():.0f} days | at risk: {sc.at_risk.sum():,} ({sc.at_risk.mean():.0%})")
print(sc.groupby("age_group").at_risk.mean().round(3))
sc.head(5)"""),
md("""> **Caveat.** In this synthetic dataset an investor's SIPs are spread across different funds (about 4 SIPs per investor
over 17 months), not monthly instalments into the same fund. So the 35-day rule flags almost everyone. On real
registrar data you would run the same logic per investor *and* scheme."""),
md("## 5. Fund recommender"),
code("""for risk in ["Low", "Moderate", "High"]:
    print(f"\\n{risk} risk appetite -> grades {rec.RISK_MAP[risk]}")
    print(rec.recommend(risk)[["scheme_name", "plan", "risk_grade", "sharpe_ratio", "return_3yr_pct", "expense_ratio_pct"]].round(2).to_string())
print("\\nDirect plans only, Moderate:")
print(rec.recommend("Moderate", plan="Direct")[["scheme_name", "sharpe_ratio", "expense_ratio_pct"]].round(2).to_string())"""),
md("## 6. Sector concentration (HHI)\nHHI = sum of squared sector weights (0-1). Above 0.25 is highly concentrated; 1/HHI is the 'effective number of sectors'."),
code("""display(Image(str(vs.CHART_DIR / "sector_hhi_chart.png")))
h = R["sector_hhi"]
print(h.concentration.value_counts())
h.head(5)[["scheme_name", "hhi", "effective_sectors", "top_sector", "top_sector_weight_pct"]].round(3)"""),
md("""## Key insights

1. **Small-cap funds carry the highest tail risk.** Their 95% daily VaR is about -2.5% to -2.7%: on 1 day in 20, a Rs 1 lakh holding can lose Rs 2,500-2,700 or more. On those bad days the average loss (CVaR) is about -3.2%. Debt funds' VaR is a small fraction of that.
2. **Risk-adjusted returns swing between regimes.** Every large-cap fund spends long stretches with a negative 90-day Sharpe. SIP-style regular investing smooths these swings. SBI Bluechip (median 1.30) and Nippon India Large Cap (1.34) were the most consistent. Axis Bluechip was the weakest (median 0.05, currently negative).
3. **The 2024 cohort is the investor base.** 96% of investors (4,803) first transacted in 2024, two-thirds of them in Q1 2024. Earlier cohorts have invested far more per head (Rs 5.4 lakh for 2024Q1 vs Rs 0.5 lakh for 2025Q2), mostly because they have had longer. Newer cohorts start with larger average SIPs (Rs 13,900 in 2025Q1 vs Rs 11,000 in 2024).
4. **SIP continuity needs per-scheme data.** 1,362 investors have 6+ SIPs, with a median gap of 65 days, so 98% are flagged at-risk. This is a feature of the synthetic data rather than real churn, and the logic is ready for real registrar data.
5. **Concentration is moderate-to-high across equity funds.** Four funds sit above HHI 0.25: Axis Bluechip (Regular) has 49% in IT, and Mirae Tax Saver and HDFC Mid-Cap (Direct) are about 40% Banking. Most funds behave like a portfolio of only 4-5 effective sectors, because these are top holdings only."""),
]
nb = nbf.v4.new_notebook(); nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, ROOT / "notebooks" / "05_advanced_analytics.ipynb")
