"""Build notebooks/03_eda_analysis.ipynb (run it with nbconvert --execute)."""

from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
md("""# Day 3 - Exploratory Data Analysis

Bluestock Mutual Fund Analytics capstone. This notebook explores NAV, AUM, SIP and investor data from the cleaned
datasets (`data/processed/`). Every chart is also saved as a PNG in `reports/charts/`.

**Note on the data:** NAVs from 2022 onward are anchored to real values and simulated forward, and investor
transactions are synthetic (see the project brief). Trends describe this dataset, not the live market."""),
code("""import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent / "scripts"))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.colors import LogNorm
import seaborn as sns
import plotly.express as px

import viz_style as vs
vs.apply()

P = Path.cwd().parent / "data" / "processed"
fm   = pd.read_csv(P / "clean_fund_master.csv")
nav  = pd.read_csv(P / "clean_nav.csv", parse_dates=["date"])
aum  = pd.read_csv(P / "clean_aum.csv", parse_dates=["date"])
sip  = pd.read_csv(P / "clean_sip.csv", parse_dates=["month"])
cat  = pd.read_csv(P / "clean_category_inflows.csv", parse_dates=["month"])
fol  = pd.read_csv(P / "clean_folio_count.csv", parse_dates=["month"])
perf = pd.read_csv(P / "clean_performance.csv")
tx   = pd.read_csv(P / "clean_transactions.csv", parse_dates=["transaction_date"])
port = pd.read_csv(P / "clean_portfolio.csv")
bench = pd.read_csv(P / "clean_benchmarks.csv", parse_dates=["date"])
nav = nav.merge(fm[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]], on="amfi_code")
charts = []
print({k: len(v) for k, v in dict(fm=fm, nav=nav, aum=aum, sip=sip, cat=cat, fol=fol, perf=perf, tx=tx, port=port, bench=bench).items()})"""),

md("## 1. NAV trends, 2022-2026\nAll 40 schemes indexed to 100 on the first day so funds with very different NAV levels can be compared. The interactive Plotly version below has every scheme; the static chart groups them by asset class."),
code("""nav["indexed"] = nav.groupby("amfi_code")["nav"].transform(lambda s: s / s.iloc[0] * 100)
n100 = bench[bench.index_name == "NIFTY100"].set_index("date")["close_value"]
yr = n100.resample("YE").last().pct_change() * 100

# worst Nifty 100 drawdown from 2024 onward = the correction to highlight
n24 = n100[n100.index >= "2024-01-01"]
dd = n24 / n24.cummax() - 1
trough = dd.idxmin(); peak = n24[:trough].idxmax()

fig, ax = plt.subplots(figsize=(11, 5.2))
for code_, g in nav.groupby("amfi_code"):
    ax.plot(g["date"], g["indexed"], color=vs.MUTED, lw=0.6, alpha=0.6)
for (c, colr) in [("Equity", vs.SERIES[0]), ("Debt", vs.SERIES[1])]:
    m = nav[nav.category == c].groupby("date")["indexed"].median()
    ax.plot(m.index, m.values, color=colr, lw=2.4)
    ax.text(m.index[-1], m.iloc[-1], f"  {c} median", color=vs.TEXT, va="center", fontsize=9)
ax.axvspan(pd.Timestamp("2023-01-01"), pd.Timestamp("2023-12-31"), color=vs.SERIES[2], alpha=0.08)
ax.text(pd.Timestamp("2023-06-30"), ax.get_ylim()[1]*0.97, f"2023 rally\\nNifty 100 {yr.loc['2023'].iloc[0]:+.0f}%", ha="center", va="top", fontsize=9, color=vs.TEXT_2)
ax.axvspan(peak, trough, color=vs.SERIES[7], alpha=0.08)
ax.text(peak + (trough - peak) / 2, ax.get_ylim()[1]*0.97, f"Correction\\nNifty 100 {dd.min()*100:.0f}%", ha="center", va="top", fontsize=9, color=vs.TEXT_2)
ax.set_title("NAV trend of all 40 schemes (indexed, Jan 2022 = 100)")
vs.subtitle(ax, "Grey: each scheme. COVID recovery (2020-21) is before this dataset starts.")
ax.set_ylabel("Indexed NAV"); ax.set_xlim(nav.date.min(), nav.date.max() + pd.Timedelta(days=150))
charts.append(vs.save(fig, "01_nav_trend")); plt.show()
print(f"Correction window: {peak:%d %b %Y} to {trough:%d %b %Y}")

px.line(nav, x="date", y="indexed", color="scheme_name", title="NAV trend, all 40 schemes (interactive)",
        labels={"indexed": "Indexed NAV", "date": ""}).update_layout(showlegend=False, height=450).write_html(
        vs.CHART_DIR / "01_nav_trend_interactive.html", include_plotlyjs="cdn")"""),

md("## 2. AUM growth by fund house"),
code("""a = aum.copy(); a["year"] = a.date.dt.year
yearly = a.sort_values("date").groupby(["year", "fund_house"]).last().reset_index()
order = yearly[yearly.year == 2025].sort_values("aum_lakh_crore", ascending=False).fund_house.tolist()
fig, ax = plt.subplots(figsize=(11, 5))
w = 0.2; x = np.arange(len(order))
for i, y in enumerate(sorted(yearly.year.unique())):
    v = yearly[yearly.year == y].set_index("fund_house").loc[order, "aum_lakh_crore"]
    ax.bar(x + (i - 1.5) * w, v, w * 0.92, color=vs.BLUE_RAMP[2 + i], label=str(y))
ax.annotate("SBI: Rs 12.5 lakh crore", xy=(0 + 1.5 * w, 12.5), xytext=(1.2, 12.3), fontsize=9, color=vs.TEXT,
            arrowprops=dict(arrowstyle="-", color=vs.TEXT_2, lw=0.8))
ax.set_xticks(x, [f.replace(" Mutual Fund", "").replace(" MF", "") for f in order], rotation=25, ha="right")
ax.set_ylabel("AUM (Rs lakh crore)"); ax.legend(ncol=4, loc="upper right")
ax.set_title("AUM by fund house, 2022-2025"); vs.subtitle(ax, "Latest reported quarter in each year")
charts.append(vs.save(fig, "02_aum_by_amc")); plt.show()"""),

md("## 3. Monthly SIP inflows"),
code("""fig, ax = plt.subplots(figsize=(11, 4.6))
ax.plot(sip.month, sip.sip_inflow_crore, color=vs.SERIES[0])
last = sip.iloc[-1]
ax.scatter([last.month], [last.sip_inflow_crore], s=50, color=vs.SERIES[0], edgecolor="white", linewidth=2, zorder=3)
ax.annotate(f"Rs {last.sip_inflow_crore:,.0f} Cr\\nall-time high, Dec 2025", (last.month, last.sip_inflow_crore),
            xytext=(-150, -8), textcoords="offset points", fontsize=9, va="center")
ax.yaxis.set_major_formatter(mtick.FuncFormatter(vs.crore)); ax.set_ylabel("SIP inflow (Rs crore)")
ax.set_title("Monthly SIP inflows, Jan 2022 - Dec 2025")
vs.subtitle(ax, f"Up {last.sip_inflow_crore / sip.sip_inflow_crore.iloc[0]:.1f}x in four years")
charts.append(vs.save(fig, "03_sip_inflow_trend")); plt.show()
px.line(sip, x="month", y="sip_inflow_crore", title="Monthly SIP inflow (Rs crore)", markers=True).write_html(
    vs.CHART_DIR / "03_sip_inflow_interactive.html", include_plotlyjs="cdn")"""),

md("## 4. Category-wise net inflows (FY25)"),
code("""h = cat.pivot(index="category", columns="month", values="net_inflow_crore")
h = h.loc[h.sum(axis=1).sort_values(ascending=False).index]
h.columns = [d.strftime("%b %y") for d in h.columns]
fig, ax = plt.subplots(figsize=(11, 5.4))
sns.heatmap(h, ax=ax, cmap=sns.blend_palette(vs.BLUE_RAMP, as_cmap=True), norm=LogNorm(),
            linewidths=2, linecolor="white", cbar_kws={"label": "Net inflow (Rs crore, log scale)"},
            annot=h.round(-2) / 1000, fmt=".1f", annot_kws={"fontsize": 7})
ax.set_xlabel(""); ax.set_ylabel(""); ax.grid(False)
ax.set_title("Net inflows by category, Apr 2024 - Mar 2025"); vs.subtitle(ax, "Cell labels in Rs thousand crore")
charts.append(vs.save(fig, "04_category_heatmap")); plt.show()"""),

md("## 5. Investor demographics"),
code("""inv = tx.drop_duplicates("investor_id")
ages = inv.age_group.value_counts().sort_index()
s = tx[tx.transaction_type == "SIP"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.4]})
a1.pie(ages, labels=[f"{k}\\n{v/ages.sum():.0%}" for k, v in ages.items()], colors=vs.SERIES[:5],
       wedgeprops=dict(width=0.38, edgecolor="white", linewidth=2), startangle=90, counterclock=False,
       textprops=dict(fontsize=9, color=vs.TEXT))
a1.set_title("Investors by age group"); a1.text(0, 0, f"{len(inv):,}\\ninvestors", ha="center", va="center", fontsize=10)
sns.boxplot(data=s, x="age_group", y="amount_inr", order=ages.index, ax=a2, color=vs.BLUE_RAMP[1],
            linecolor=vs.BLUE_RAMP[5], fliersize=1.5, width=0.5)
a2.set_yscale("log"); a2.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"Rs {v:,.0f}"))
a2.set_xlabel("Age group"); a2.set_ylabel("SIP amount (log scale)"); a2.set_title("SIP amount by age group")
charts.append(vs.save(fig, "05_demographics")); plt.show()
print(s.groupby("age_group").amount_inr.median())"""),

md("## 6. Geographic distribution"),
code("""st = s.groupby("state").amount_inr.sum().sort_values() / 1e7
tier = tx.groupby("city_tier").amount_inr.sum()
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.6, 1]})
a1.barh(st.index, st.values, color=vs.SERIES[0], height=0.65)
for i, v in enumerate(st.values): a1.text(v, i, f" {v:.1f}", va="center", fontsize=8, color=vs.TEXT_2)
a1.set_xlabel("SIP amount (Rs crore)"); a1.set_title("SIP amount by state"); a1.grid(axis="y", visible=False)
a2.pie(tier, labels=[f"{k}\\n{v/tier.sum():.0%}" for k, v in tier.items()], colors=vs.SERIES[:2],
       wedgeprops=dict(width=0.38, edgecolor="white", linewidth=2), startangle=90, textprops=dict(fontsize=10))
a2.set_title("All transactions: T30 vs B30 cities")
charts.append(vs.save(fig, "06_geo_distribution")); plt.show()"""),

md("## 7. Folio count growth"),
code("""fig, ax = plt.subplots(figsize=(11, 4.6))
for i, c in enumerate(["equity", "debt", "hybrid", "others"]):
    ax.plot(fol.month, fol[f"{c}_folios_crore"], color=vs.SERIES[i + 1], lw=1.6)
    ax.text(fol.month.iloc[-1], fol[f"{c}_folios_crore"].iloc[-1], f"  {c.title()}", va="center", fontsize=9)
ax.plot(fol.month, fol.total_folios_crore, color=vs.SERIES[0], lw=2.6)
ax.text(fol.month.iloc[-1], fol.total_folios_crore.iloc[-1], "  Total", va="center", fontsize=9, fontweight="bold")
ax.annotate(f"{fol.total_folios_crore.iloc[0]:.2f} Cr", (fol.month.iloc[0], fol.total_folios_crore.iloc[0]), xytext=(0, 8), textcoords="offset points", fontsize=9)
ax.annotate(f"{fol.total_folios_crore.iloc[-1]:.2f} Cr", (fol.month.iloc[-1], fol.total_folios_crore.iloc[-1]), xytext=(-40, 8), textcoords="offset points", fontsize=9)
ax.set_ylabel("Folios (crore)"); ax.set_xlim(fol.month.min(), fol.month.max() + pd.Timedelta(days=120))
ax.set_title("Mutual fund folios, Jan 2022 - Dec 2025")
charts.append(vs.save(fig, "07_folio_growth")); plt.show()
px.area(fol.melt("month", ["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]),
        x="month", y="value", color="variable", title="Folios by asset class (crore)").write_html(
        vs.CHART_DIR / "07_folio_interactive.html", include_plotlyjs="cdn")"""),

md("## 8. Correlation of daily returns (10 funds)"),
code("""sel = [125497, 119551, 120503, 118632, 120841, 119092, 119598, 120505, 148568, 120507]
r = nav[nav.amfi_code.isin(sel)].pivot(index="date", columns="amfi_code", values="daily_return_pct")
names = fm.set_index("amfi_code").scheme_name.str.replace(r" Fund.*", "", regex=True)
corr = r.corr(); corr.index = corr.columns = [names[c] for c in corr.columns]
fig, ax = plt.subplots(figsize=(9, 7.5))
sns.heatmap(corr, ax=ax, cmap=vs.DIVERGING, vmin=-1, vmax=1, center=0, annot=True, fmt=".2f",
            annot_kws={"fontsize": 8}, linewidths=2, linecolor="white", square=True, cbar_kws={"shrink": 0.7})
ax.grid(False); ax.set_title("Correlation of daily returns, 10 selected funds")
charts.append(vs.save(fig, "08_correlation_matrix")); plt.show()
off = corr.where(~np.eye(len(corr), dtype=bool)).stack()
print(f"Average pairwise correlation: {off.mean():.2f}; highest {off.max():.2f}; lowest {off.min():.2f}")"""),

md("## 9. Sector allocation across equity portfolios"),
code("""sec = port.groupby("sector").market_value_cr.sum().sort_values(ascending=False)
top = pd.concat([sec.iloc[:7], pd.Series({"Other": sec.iloc[7:].sum()})])
fig, ax = plt.subplots(figsize=(7.5, 6))
ax.pie(top, labels=[f"{k}\\n{v/top.sum():.0%}" for k, v in top.items()], colors=vs.SERIES[:7] + [vs.MUTED],
       wedgeprops=dict(width=0.38, edgecolor="white", linewidth=2), startangle=90, counterclock=False,
       textprops=dict(fontsize=9))
ax.text(0, 0, f"Rs {top.sum():,.0f} Cr\\nin top holdings", ha="center", va="center", fontsize=10)
ax.set_title("Sector allocation, equity fund top holdings (Dec 2025)")
charts.append(vs.save(fig, "09_sector_allocation")); plt.show()
print((sec / sec.sum() * 100).round(1))"""),

md("## 10-17. Additional views"),
code("""# 10. Transaction mix by month
m = tx.groupby([pd.Grouper(key="transaction_date", freq="MS"), "transaction_type"]).amount_inr.sum().unstack() / 1e7
fig, ax = plt.subplots(figsize=(11, 4.4))
for i, c in enumerate(["SIP", "Lumpsum", "Redemption"]):
    ax.plot(m.index, m[c], color=vs.SERIES[i]); ax.text(m.index[-1], m[c].iloc[-1], f"  {c}", va="center", fontsize=9)
ax.set_ylabel("Amount (Rs crore)"); ax.set_title("Monthly transaction value by type")
ax.set_xlim(m.index.min(), m.index.max() + pd.Timedelta(days=45))
charts.append(vs.save(fig, "10_transaction_mix")); plt.show()

# 11. Payment mode share
pm = tx.payment_mode.value_counts(normalize=True).sort_values() * 100
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.barh(pm.index, pm.values, color=vs.SERIES[0], height=0.6)
for i, v in enumerate(pm.values): ax.text(v, i, f" {v:.1f}%", va="center", fontsize=9)
ax.set_xlabel("% of transactions"); ax.set_title("Payment modes"); ax.grid(axis="y", visible=False)
charts.append(vs.save(fig, "11_payment_modes")); plt.show()"""),
code("""# 12. Benchmark indices, indexed
b = bench.pivot(index="date", columns="index_name", values="close_value")
b = b / b.iloc[0] * 100
fig, ax = plt.subplots(figsize=(11, 4.8))
order_b = b.iloc[-1].sort_values(ascending=False).index
for i, c in enumerate(order_b):
    ax.plot(b.index, b[c], color=vs.SERIES[i], lw=1.6)
ends = b.iloc[-1][order_b]
ypos = ends.values.copy()
for i in range(1, len(ypos)):  # keep end labels apart
    ypos[i] = min(ypos[i], ypos[i - 1] - 13)
for (c, v), y in zip(ends.items(), ypos):
    ax.text(b.index[-1] + pd.Timedelta(days=10), y, f"{c} {v:.0f}", va="center", fontsize=8)
ax.set_xlim(b.index.min(), b.index.max() + pd.Timedelta(days=260))
ax.set_ylabel("Indexed (Jan 2022 = 100)"); ax.set_title("Benchmark indices, indexed to Jan 2022")
charts.append(vs.save(fig, "12_benchmarks")); plt.show()"""),
code("""# 13. Distribution of daily returns, equity vs debt
fig, ax = plt.subplots(figsize=(10, 4.2))
for i, c in enumerate(["Equity", "Debt"]):
    v = nav[nav.category == c].daily_return_pct.dropna().clip(-4, 4)
    ax.hist(v, bins=120, color=vs.SERIES[i], alpha=0.55, density=True, label=f"{c} (sd {v.std():.2f}%)")
ax.set_xlabel("Daily return (%)"); ax.set_ylabel("Density"); ax.legend()
ax.set_title("Daily return distribution: equity vs debt funds")
charts.append(vs.save(fig, "13_return_distribution")); plt.show()

# 14. Expense ratio, Direct vs Regular
fig, ax = plt.subplots(figsize=(9, 4))
sns.stripplot(data=fm, x="expense_ratio_pct", y="category", hue="plan", palette=vs.SERIES[:2], size=8,
              jitter=0.18, ax=ax, edgecolor="white", linewidth=1)
ax.set_xlabel("Expense ratio (%)"); ax.set_ylabel(""); ax.set_title("Expense ratio by plan")
ax.legend(title=None)
charts.append(vs.save(fig, "14_expense_ratio")); plt.show()
print(fm.groupby("plan").expense_ratio_pct.mean())"""),
code("""# 15. Risk vs return (from provided scheme_performance)
pp = perf.drop(columns="category").merge(fm[["amfi_code", "category"]], on="amfi_code")
fig, ax = plt.subplots(figsize=(10, 5.5))
for i, c in enumerate(["Equity", "Debt"]):
    d = pp[pp.category == c]
    ax.scatter(d.std_dev_ann_pct, d.return_3yr_pct, s=d.aum_crore / 150, color=vs.SERIES[i], alpha=0.75,
               edgecolor="white", linewidth=2, label=c)
lab = pp.assign(fund=pp.scheme_name.str.split(" - ").str[0]).sort_values("return_3yr_pct", ascending=False).drop_duplicates("fund").head(3)
for k, (_, r_) in enumerate(lab.iterrows()):
    ax.annotate(r_.fund, (r_.std_dev_ann_pct, r_.return_3yr_pct), xytext=(-12, 10 - 14 * k),
                textcoords="offset points", fontsize=8, ha="right")
ax.set_xlabel("Volatility (annualised std dev, %)"); ax.set_ylabel("3-year CAGR (%)"); ax.legend(loc="lower right")
ax.set_title("Risk vs return, 40 schemes"); vs.subtitle(ax, "Bubble size = AUM")
charts.append(vs.save(fig, "15_risk_return")); plt.show()

# 16. New SIP registrations
fig, ax = plt.subplots(figsize=(11, 4))
ax.bar(sip.month, sip.new_sip_accounts_lakh, width=22, color=vs.SERIES[0])
spike = sip.loc[sip.new_sip_accounts_lakh.idxmax()]
ax.annotate(f"{spike.new_sip_accounts_lakh:.0f} lakh in {spike.month:%b %Y}\\n(vs ~{sip.new_sip_accounts_lakh.median():.0f} lakh typical)",
            (spike.month, spike.new_sip_accounts_lakh), xytext=(-170, -10), textcoords="offset points", fontsize=9,
            arrowprops=dict(arrowstyle="-", color=vs.TEXT_2, lw=0.8))
ax.set_ylabel("New SIP accounts (lakh)"); ax.set_title("New SIP registrations per month")
charts.append(vs.save(fig, "16_new_sip_accounts")); plt.show()

# 17. Average SIP by income band
s2 = s.assign(income=pd.cut(s.annual_income_lakh, [0, 5, 10, 25, 50, 1000], labels=["<5L", "5-10L", "10-25L", "25-50L", "50L+"]))
inc = s2.groupby("income", observed=True).amount_inr.mean()
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(inc.index.astype(str), inc.values, color=vs.SERIES[0], width=0.6)
for i, v in enumerate(inc.values): ax.text(i, v, f"Rs {v:,.0f}", ha="center", va="bottom", fontsize=9)
ax.set_xlabel("Annual income"); ax.set_ylabel("Average SIP (Rs)"); ax.set_title("Average SIP by income band")
charts.append(vs.save(fig, "17_sip_by_income")); plt.show()
print(f"{len(charts)} PNG charts saved to reports/charts/")"""),

md("""## EDA findings - 10 key takeaways

1. **Equity roughly doubled, debt grew steadily.** The median equity scheme's NAV ended at about 2.1x its Jan 2022 level, against 1.3x for the median debt scheme. Equity carried about 6x the daily volatility (1.11% vs 0.18% standard deviation).
2. **Two distinct market phases.** The dataset shows a 2023 rally followed by a Feb-Oct 2024 correction of about 26% in the Nifty 100. Mid caps (Nifty Midcap 150, 3.4x) and small caps (BSE SmallCap, 3.0x) far outran large caps (Nifty 100, 1.1x).
3. **AUM is concentrated.** SBI leads at Rs 12.5 lakh crore, and the top 3 AMCs (SBI, ICICI Prudential, HDFC) hold about 52% of the AUM tracked here. Mirae Asset and Nippon India grew fastest (2.8x and 2.6x since 2022).
4. **SIP inflows grew 2.7x in four years**, from Rs 11,517 Cr (Jan 2022) to an all-time high of Rs 31,002 Cr in Dec 2025, with almost no down months.
5. **Liquid funds dominate net inflows.** They took about 48% of FY25 category inflows (treasury parking), followed by Sectoral/Thematic. Large Cap and ELSS drew the least among equity categories.
6. **Folios doubled**, from 13.26 crore to 26.12 crore, driven by equity folios.
7. **Investors skew young and metro.** 26-35 year-olds are the largest group (41% of investors), and T30 cities account for about 66% of transaction value. SIP sizes barely vary with age or income: the median is about Rs 5,000-5,400 in every age group.
8. **Banking is the largest sector exposure**, at about 19% of equity top-holdings value, followed by IT, Pharma and Automobile.
9. **Direct plans cost ~0.57 pp less.** The average expense ratio is 0.78% for Direct plans vs 1.35% for Regular plans, and over 10 years that gap compounds into a material difference in returns.
10. **Data anomalies to keep in mind.** (a) Daily returns of different funds are essentially uncorrelated (average 0.00), unlike real large-cap funds (~0.9), so the NAV paths were simulated independently and beta/alpha estimates will be weak. (b) New SIP registrations spike to ~46 lakh in one month against ~9 lakh normally. (c) 880 SIPs sit below the scheme minimum, and 8% of transactions have pending KYC."""),
md("## Key numbers behind the findings"),
code("""eq_med = nav[nav.category == "Equity"].groupby("amfi_code").indexed.last().median()
debt_med = nav[nav.category == "Debt"].groupby("amfi_code").indexed.last().median()
sbi = yearly[(yearly.year == 2025) & (yearly.fund_house == "SBI Mutual Fund")].aum_lakh_crore.iloc[0]
top3 = yearly[yearly.year == 2025].nlargest(3, "aum_lakh_crore").aum_lakh_crore.sum() / yearly[yearly.year == 2025].aum_lakh_crore.sum()
fy = cat.groupby("category").net_inflow_crore.sum().sort_values(ascending=False)
t30 = tier["T30"] / tier.sum()
upi = tx.payment_mode.value_counts(normalize=True)["UPI"]
facts = dict(equity_median_growth=eq_med, debt_median_growth=debt_med, sbi_aum=sbi, top3_share=top3,
             sip_growth=sip.sip_inflow_crore.iloc[-1] / sip.sip_inflow_crore.iloc[0], top_cat=fy.index[0],
             top_cat_share=fy.iloc[0] / fy.sum(), second_cat=fy.index[1], t30=t30, upi=upi,
             avg_corr=off.mean(), folios=(fol.total_folios_crore.iloc[0], fol.total_folios_crore.iloc[-1]),
             top_sector=sec.index[0], top_sector_share=sec.iloc[0] / sec.sum(),
             kyc_pending=(tx.kyc_status == "Pending").mean(),
             sip_spike=(spike.month, spike.new_sip_accounts_lakh))
for k, v in facts.items(): print(f"{k}: {v}")"""),
]
nb = nbf.v4.new_notebook(); nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, ROOT / "notebooks" / "03_eda_analysis.ipynb")
print("written")
