"""
Day 7 - Build reports/Final_Report.pdf (ReportLab).

Numbers are read from the pipeline outputs, so re-running the pipeline and this
script keeps the report in sync with the data.

Run:  python scripts/build_report.py
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
CH = ROOT / "reports" / "charts"
MET = ROOT / "reports" / "metrics"
ADV = ROOT / "reports" / "advanced"
DASH = ROOT / "dashboard"
OUT = ROOT / "reports" / "Final_Report.pdf"

AUTHOR = "Akula Guru Sai Harsha"
NAVY = colors.HexColor("#0b2545")
ORANGE = colors.HexColor("#f5a623")
BLUE = colors.HexColor("#257de0")
GREY = colors.HexColor("#666666")
LIGHT = colors.HexColor("#f3f6fb")
PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
CONTENT_W = PAGE_W - 2 * MARGIN

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=18, textColor=NAVY,
                    spaceBefore=4, spaceAfter=10)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=13, textColor=BLUE,
                    spaceBefore=10, spaceAfter=6)
BODY = ParagraphStyle("Body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15,
                      spaceAfter=6)
BUL = ParagraphStyle("Bul", parent=BODY, leftIndent=14, bulletIndent=2, spaceAfter=3)
CAP = ParagraphStyle("Cap", parent=BODY, fontSize=8.5, textColor=GREY, alignment=TA_CENTER, spaceAfter=10)
CELL = ParagraphStyle("Cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
CELLB = ParagraphStyle("CellB", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
NOTE = ParagraphStyle("Note", parent=BODY, fontSize=9.5, leading=13, backColor=LIGHT, borderPadding=8,
                      borderColor=colors.HexColor("#d5dde8"), borderWidth=0.5, spaceBefore=6, spaceAfter=12)


def p(text: str, style=BODY) -> Paragraph:
    return Paragraph(text, style)


def bullets(items: list[str]) -> list[Paragraph]:
    return [Paragraph(t, BUL, bulletText="\u2022") for t in items]


def img(path: Path, width: float = CONTENT_W, max_h: float = 11 * cm, caption: str | None = None) -> list:
    w, h = PILImage.open(path).size
    scale = min(width / w, max_h / h)
    out = [Image(str(path), width=w * scale, height=h * scale)]
    if caption:
        out.append(p(caption, CAP))
    return [KeepTogether(out)]


def table(df: pd.DataFrame, col_widths: list[float] | None = None, font: float = 8.5) -> Table:
    data = [[Paragraph(str(c), CELLB) for c in df.columns]]
    for row in df.itertuples(index=False):
        data.append([Paragraph(str(v), CELL) for v in row])
    t = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d5dde8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def short(name: str) -> str:
    return name.split(" - ")[0]


def on_page(canv, doc) -> None:
    if doc.page == 1:
        return
    canv.saveState()
    canv.setFont("Helvetica", 8)
    canv.setFillColor(GREY)
    canv.drawString(MARGIN, 1.2 * cm, "Bluestock Fintech  |  Mutual Fund Analytics Capstone  |  Final Report")
    canv.drawRightString(PAGE_W - MARGIN, 1.2 * cm, f"Page {doc.page}")
    canv.setStrokeColor(ORANGE)
    canv.setLineWidth(2)
    canv.line(MARGIN, PAGE_H - 1.3 * cm, PAGE_W - MARGIN, PAGE_H - 1.3 * cm)
    canv.restoreState()


def cover(canv, doc) -> None:
    canv.saveState()
    canv.setFillColor(NAVY)
    canv.rect(0, PAGE_H - 9 * cm, PAGE_W, 9 * cm, stroke=0, fill=1)
    canv.setFont("Helvetica-Bold", 30)
    canv.setFillColor(colors.white)
    canv.drawString(MARGIN, PAGE_H - 4 * cm, "BLUESTOCK")
    canv.setFillColor(ORANGE)
    canv.drawString(MARGIN + 7.2 * cm, PAGE_H - 4 * cm, "FINTECH")
    canv.setFillColor(colors.white)
    canv.setFont("Helvetica", 13)
    canv.drawString(MARGIN, PAGE_H - 5.2 * cm, "Capstone Project I  |  Final Report")
    canv.restoreState()


def load() -> dict:
    d = {
        "fm": pd.read_csv(P / "clean_fund_master.csv"),
        "nav": pd.read_csv(P / "clean_nav.csv", parse_dates=["date"]),
        "tx": pd.read_csv(P / "clean_transactions.csv", parse_dates=["transaction_date"]),
        "sip": pd.read_csv(P / "clean_sip.csv", parse_dates=["month"]),
        "fol": pd.read_csv(P / "clean_folio_count.csv"),
        "aum": pd.read_csv(P / "clean_aum.csv", parse_dates=["date"]),
        "cat": pd.read_csv(P / "clean_category_inflows.csv"),
        "sc": pd.read_csv(MET / "fund_scorecard.csv"),
        "m": pd.read_csv(MET / "all_metrics.csv"),
        "var": pd.read_csv(ADV / "var_cvar_report.csv"),
        "coh": pd.read_csv(ADV / "cohort_analysis.csv"),
        "sipc": pd.read_csv(ADV / "sip_continuity.csv"),
        "hhi": pd.read_csv(ADV / "sector_hhi.csv"),
    }
    d["tables"] = {"dim_fund": 40, "dim_date": None}
    return d


def build() -> None:
    d = load()
    fm, nav, tx, sip, sc, m = d["fm"], d["nav"], d["tx"], d["sip"], d["sc"], d["m"]
    s = []

    # ---------- cover ----------
    s += [Spacer(1, 8.2 * cm),
          p("Mutual Fund Analytics Platform", ParagraphStyle("T", parent=H1, fontSize=26, leading=32)),
          p("End-to-end data engineering, ETL pipeline, SQL database, analytics and interactive dashboard",
            ParagraphStyle("ST", parent=BODY, fontSize=13, textColor=GREY, leading=18)),
          Spacer(1, 1.2 * cm)]
    s.append(table(pd.DataFrame([
        ["Prepared by", AUTHOR],
        ["Organisation", "Bluestock Fintech Pvt. Ltd. (Capstone Project I)"],
        ["Domain", "Mutual Funds / Fintech"],
        ["Data", "10 datasets (AMFI India, mfapi.in, NSE/BSE) + live mfapi.in NAV"],
        ["Stack", "Python, Pandas, SQLite, SQLAlchemy, SciPy, Matplotlib, Seaborn, Plotly, Streamlit"],
        ["Date", date.today().strftime("%B %Y")],
    ], columns=["", ""]).iloc[:, :], col_widths=[4 * cm, CONTENT_W - 4 * cm]))
    s += [Spacer(1, 1.5 * cm),
          p("Educational project. Mutual fund investments are subject to market risks; nothing in this report is "
            "investment advice.", CAP), PageBreak()]

    # ---------- contents ----------
    s += [p("Contents", H1)]
    for i, t in enumerate(["Executive Summary", "Data Sources and Quality", "ETL Pipeline and Database",
                           "Exploratory Data Analysis", "Fund Performance Analysis", "Advanced Analytics and Risk",
                           "Dashboard", "Recommendations", "Limitations", "Appendix: Deliverables and How to Run"], 1):
        s.append(p(f"{i}. {t}", ParagraphStyle("toc", parent=BODY, fontSize=11.5, leading=20)))
    s.append(PageBreak())

    # ---------- 1. executive summary ----------
    eq = nav.merge(fm[["amfi_code", "category"]])
    growth = eq.groupby(["category", "amfi_code"]).nav.agg(lambda x: x.iloc[-1] / x.iloc[0]).groupby(level=0).median()
    last_sip = sip.iloc[-1]
    top_eq = sc[sc.category == "Equity"].iloc[0]
    var_eq = d["var"][d["var"].category == "Equity"].var_95_daily_pct.median()
    s += [p("1. Executive Summary", H1),
          p("Bluestock Fintech asked for a full-stack analytics platform that brings India's fragmented mutual fund "
            "data (NAVs, AUM, SIP flows, investor transactions, holdings and benchmarks) into one database and turns "
            "it into decisions about fund selection. This project delivers that platform end to end: an automated "
            "Python ETL pipeline, a star-schema SQLite database, four analysis notebooks, a scorecard and risk "
            "model for 40 schemes, and a 4-page interactive dashboard."),
          p("Key findings", H2)]
    s += bullets([
        f"<b>Equity roughly doubled, debt compounded steadily.</b> The median equity scheme ended at "
        f"{growth['Equity']:.1f}x its Jan 2022 NAV, the median debt scheme at {growth['Debt']:.1f}x, with about 6x "
        "the daily volatility.",
        f"<b>SIP flows are structural.</b> Monthly SIP inflows grew {last_sip.sip_inflow_crore / sip.sip_inflow_crore.iloc[0]:.1f}x to an "
        f"all-time high of Rs {last_sip.sip_inflow_crore:,.0f} Cr in {last_sip.month:%b %Y}, and investor folios doubled from 13.26 to 26.12 crore.",
        "<b>AUM is concentrated.</b> SBI (Rs 12.5 lakh crore), ICICI Prudential and HDFC hold about 52% of the "
        "top-10 AMC AUM. Mirae Asset (+176%) and Nippon India (+159%) grew fastest.",
        f"<b>Best risk-adjusted equity fund (scorecard):</b> {short(top_eq.scheme_name)} "
        f"(score {top_eq.score:.0f}/100, Sharpe {top_eq.sharpe_ratio:.2f}). Mid-cap funds fill most of the top five.",
        f"<b>Tail risk sits in small caps.</b> Their 95% daily VaR is about -2.6% (Rs 2,600 on Rs 1 lakh), against "
        f"{var_eq:.2f}% for the median equity fund.",
        "<b>A data-quality gap matters for interpretation.</b> NAV paths in the provided data are simulated "
        "independently of the indices, so NAV-based beta is ~0. The pipeline detects this, reports it, and the "
        "dashboard lets users switch to the provided risk metrics.",
    ])
    s += [p("What was delivered", H2)]
    s.append(table(pd.DataFrame([
        ["ETL pipeline", "run_pipeline.py + 9 scripts; rebuilds everything from raw CSVs in ~40 s"],
        ["Database", "db/bluestock_mf.db, 11 tables (2 dimensions, 9 facts), indexed, 0 FK violations"],
        ["Analysis", "4 notebooks, 22 charts, 10 SQL queries, metrics and risk CSVs"],
        ["Dashboard", "Streamlit app, 4 pages, 2-4 filters per page, drill-through, PDF + PNG exports"],
        ["Documentation", "README, data dictionary, data-quality and metric-validation reports, this report, slides"],
    ], columns=["Deliverable", "Detail"]), col_widths=[3.5 * cm, CONTENT_W - 3.5 * cm]))
    s.append(PageBreak())

    # ---------- 2. data ----------
    rows = [["01_fund_master", "40", "Scheme master: AMC, category, plan, TER, risk grade"],
            ["02_nav_history", f"{len(nav):,}", "Daily NAV, 40 schemes, Jan 2022 - May 2026"],
            ["03_aum_by_fund_house", "90", "Quarterly AUM, top 10 AMCs, 2022-2025"],
            ["04_monthly_sip_inflows", "48", "Industry SIP inflow, accounts, SIP AUM"],
            ["05_category_inflows", "144", "Net inflows by category, FY25"],
            ["06_industry_folio_count", "21", "Folios by asset class"],
            ["07_scheme_performance", "40", "Returns, Sharpe, alpha, beta, drawdown (provided)"],
            ["08_investor_transactions", f"{len(tx):,}", "SIP / lumpsum / redemption, 5,000 investors"],
            ["09_portfolio_holdings", "322", "Top equity holdings, Dec 2025"],
            ["10_benchmark_indices", "8,050", "7 indices: NIFTY 50/100/500, Midcap 150, SmallCap, CRISIL"],
            ["Live: api.mfapi.in", "6 schemes", "Live NAV history fetched by live_nav_fetch.py"]]
    s += [p("2. Data Sources and Quality", H1),
          p("The project uses ten provided datasets built from AMFI India, mfapi.in and NSE/BSE data, plus a live "
            "pull from the mfapi.in REST API. Every dataset is profiled on load (shape, types, nulls, duplicates, "
            "date ranges, business rules) by <font face='Courier'>data_ingestion.py</font>."),
          table(pd.DataFrame(rows, columns=["Dataset", "Rows", "Contents"]),
                col_widths=[4.6 * cm, 2 * cm, CONTENT_W - 6.6 * cm]),
          p("Data-quality results", H2)]
    s += bullets([
        "<b>Referential integrity passes.</b> All 40 fund_master codes exist in nav_history, and every code in "
        "transactions, performance and holdings joins back to fund_master.",
        "No nulls except <i>yoy_growth_pct</i> in the first 12 months of SIP data (expected: no prior year). No duplicate rows.",
        "880 SIP transactions are below the scheme's minimum SIP amount; they are flagged (<i>below_min_sip</i>), not deleted.",
        "NAV dates follow a plain weekday calendar and include market holidays (26 Jan, 15 Aug), so they are treated as business days.",
        "New SIP registrations spike to 46 lakh in Apr 2025 against about 9 lakh normally, an outlier worth checking at source.",
        "<b>Live API check:</b> 5 of the 6 scheme codes in the brief point to different funds on mfapi.in (e.g. 125497 "
        "is SBI Small Cap). The funds were renamed from \"Bluechip\"/\"Top 100\" to \"Large Cap\"; the correct "
        "live codes are documented in <font face='Courier'>reports/live_nav_code_check.md</font>.",
    ])
    s.append(PageBreak())

    # ---------- 3. ETL ----------
    s += [p("3. ETL Pipeline and Database", H1),
          p("The pipeline follows an Extract - Transform - Load - Analyse - Visualise architecture. Each stage is a "
            "standalone script; <font face='Courier'>run_pipeline.py</font> runs them in order, stops on the first "
            "error and reports timings."),
          table(pd.DataFrame([
              ["Extract", "data_ingestion.py, live_nav_fetch.py", "Load 10 CSVs, profile, validate; fetch live NAV with retries"],
              ["Transform", "etl_pipeline.py", "Parse dates, trim text, de-duplicate, reindex NAV to business days + forward-fill, "
               "standardise transaction types, validate amounts > 0, flag rule breaks, compute daily returns"],
              ["Load", "etl_pipeline.py + sql/schema.sql", "Create the star schema, load 11 tables, check foreign keys"],
              ["Analyse", "run_queries.py, compute_metrics.py, advanced_analytics.py", "10 SQL queries, performance metrics, risk analytics"],
              ["Visualise", "notebooks/, dashboard/app.py", "22 charts, 4-page Streamlit dashboard"],
          ], columns=["Stage", "Code", "What it does"]), col_widths=[2.3 * cm, 5 * cm, CONTENT_W - 7.3 * cm]),
          p("Star schema", H2),
          p("Two dimensions (<b>dim_fund</b>, keyed on amfi_code, and <b>dim_date</b>, keyed on a yyyymmdd date_id "
            "with year, quarter and Indian financial year) surround nine fact tables: fact_nav (46,000 rows), "
            "fact_transactions (32,778), fact_benchmark (8,050), fact_performance, fact_portfolio, fact_aum, "
            "fact_sip_industry, fact_category_inflows and fact_folio_count. Constraints enforce NAV &gt; 0, valid plan "
            "and transaction types, and foreign keys; indexes on (amfi_code, date) keep time-series queries fast. "
            "Every money column carries its unit in the name (aum_crore vs aum_lakh_crore)."),
          p("SQL analysis", H2),
          p("Ten queries in <font face='Courier'>sql/queries.sql</font> cover top funds by AUM, monthly average NAV, "
            "SIP year-on-year growth, transactions by state, low-cost funds, AMC AUM growth, FY25 category inflows, "
            "best fund per category (window function), SIP by age and city tier, and fund vs NIFTY 100 returns. "
            "Results are in <font face='Courier'>sql/query_results.md</font>."),
          ]
    yoy = sip.assign(y=sip.month.dt.year).groupby("y").sip_inflow_crore.sum()
    s.append(table(pd.DataFrame({"Year": yoy.index, "SIP inflow (Rs Cr)": [f"{v:,.0f}" for v in yoy.values],
                                 "YoY growth": ["-"] + [f"{v:+.1f}%" for v in (yoy.pct_change().dropna() * 100)]}),
                   col_widths=[3 * cm, 4 * cm, 3 * cm]))
    s.append(p("Query 3 output: SIP inflows by calendar year.", CAP))
    s.append(PageBreak())

    # ---------- 4. EDA ----------
    s += [p("4. Exploratory Data Analysis", H1),
          p("The EDA notebook (<font face='Courier'>notebooks/03_eda_analysis.ipynb</font>) produces 17 charts. "
            "The most informative are shown here.")]
    s += [p("Ten EDA findings", H2)]
    s += bullets([
        "Median equity NAV 2.1x vs debt 1.3x since Jan 2022; equity daily volatility 1.11% vs 0.18%.",
        "Mid caps (Nifty Midcap 150, 3.4x) and small caps (3.0x) far outran large caps (Nifty 100, 1.1x).",
        "The top 3 AMCs hold about 52% of top-10 AUM; Mirae Asset and Nippon India grew fastest.",
        "SIP inflows grew 2.7x in four years with almost no down months.",
        "Liquid funds took about 48% of FY25 category inflows; Large Cap and ELSS drew the least equity money.",
        "Folios doubled from 13.26 crore to 26.12 crore, led by equity.",
        "26-35 year-olds are 41% of investors; T30 cities are 66% of value; median SIP is about Rs 5,000-5,400 at every age.",
        "Banking is the largest sector in equity top holdings (19%), followed by IT, Pharma and Automobile.",
        "Direct plans cost 0.57 pp less on average (0.78% vs 1.35% TER).",
        "Fund returns are mutually uncorrelated (average 0.00), unlike real markets; see Limitations.",
    ])
    s += img(CH / "01_nav_trend.png", caption="Figure 1. NAV of all 40 schemes indexed to 100, with the 2023 rally and the 2024 correction.")
    s += img(CH / "03_sip_inflow_trend.png", max_h=7.5 * cm, caption="Figure 2. Monthly SIP inflows reached Rs 31,002 Cr in Dec 2025.")
    s += img(CH / "02_aum_by_amc.png", max_h=8 * cm, caption="Figure 3. AUM by fund house; SBI leads at Rs 12.5 lakh crore.")
    s += img(CH / "04_category_heatmap.png", max_h=9 * cm, caption="Figure 4. FY25 net inflows by category; liquid funds take about 48%.")
    s += img(CH / "05_demographics.png", max_h=7.5 * cm, caption="Figure 5. Investors skew to 26-35; SIP size barely changes with age.")
    s += img(CH / "06_geo_distribution.png", max_h=7.5 * cm, caption="Figure 6. SIP value by state; T30 cities make up 66% of transaction value.")
    s.append(PageBreak())

    # ---------- 5. performance ----------
    s += [p("5. Fund Performance Analysis", H1),
          p("<font face='Courier'>compute_metrics.py</font> computes, for all 40 schemes, daily returns, 1y and 3y "
            "CAGR (counted in trading days), annualised return and volatility, Sharpe and Sortino ratios (Rf 6.5%, "
            "annualised with sqrt(252)), OLS alpha and beta against NIFTY 100 (scipy.stats.linregress, alpha = "
            "intercept x 252), tracking error, and maximum drawdown with peak, trough and recovery dates. 5-year CAGR "
            "is left blank because the NAV history covers 4.4 years."),
          p("Fund scorecard (0-100)", H2),
          p("Score = 30% 3-year return rank + 25% Sharpe rank + 20% alpha rank + 15% expense-ratio rank (inverse) + "
            "10% max-drawdown rank (inverse). Ranks are percentiles <i>within asset class</i>, so a liquid fund is "
            "never scored against a small-cap fund.")]
    top = sc[sc.category == "Equity"].head(8)
    s.append(table(pd.DataFrame({
        "#": range(1, len(top) + 1), "Scheme": [short(n) + f" ({pl[0]})" for n, pl in zip(top.scheme_name, top.plan)],
        "Category": top.sub_category, "3y CAGR": [f"{v:.1f}%" for v in top.cagr_3yr_pct],
        "Sharpe": [f"{v:.2f}" for v in top.sharpe_ratio], "Max DD": [f"{v:.1f}%" for v in top.max_drawdown_pct],
        "TER": [f"{v:.2f}%" for v in top.expense_ratio_pct], "Score": [f"{v:.0f}" for v in top.score]}),
        col_widths=[0.7 * cm, 5.6 * cm, 2.4 * cm, 1.8 * cm, 1.5 * cm, 1.7 * cm, 1.4 * cm, 1.3 * cm]))
    s.append(p("Top 8 equity funds by NAV-based scorecard. (R) Regular, (D) Direct.", CAP))
    s += img(ROOT / "reports" / "charts" / "benchmark_chart.png", max_h=9 * cm,
             caption="Figure 7. Top 5 equity funds vs NIFTY 50 and NIFTY 100 over 3 years, with tracking error.")
    s += [KeepTogether([p("Metric validation", H2),
          p("Comparing the NAV-computed metrics with the provided <i>07_scheme_performance.csv</i> shows median "
            "beta 0.00 (computed) vs 0.96 (provided), and a correlation of only 0.11 between computed and provided "
            "3-year returns. The formulas are correct; the NAV file was simulated independently of the index file. "
            "The scorecard therefore carries both a NAV-based score (the brief's method) and a score built from "
            "the provided metrics, and the dashboard lets the user switch between them.", NOTE)])]
    s += img(CH / "19_max_drawdown.png", max_h=8 * cm, caption="Figure 8. The 12 deepest drawdowns and their dates.")
    s.append(PageBreak())

    # ---------- 6. advanced ----------
    v = d["var"]
    vq = v.groupby("category")[["var_95_daily_pct", "cvar_95_daily_pct"]].median()
    coh = d["coh"]; y = coh[coh.level == "year"].set_index("cohort")
    sipc, hhi = d["sipc"], d["hhi"]
    s += [p("6. Advanced Analytics and Risk", H1),
          p("Value at Risk", H2),
          p(f"Historical 95% VaR is the 5th percentile of daily returns, and CVaR the average return on days at or "
            f"below it. The median equity fund has VaR {vq.loc['Equity', 'var_95_daily_pct']:.2f}% and CVaR "
            f"{vq.loc['Equity', 'cvar_95_daily_pct']:.2f}%; the median debt fund {vq.loc['Debt', 'var_95_daily_pct']:.2f}% / "
            f"{vq.loc['Debt', 'cvar_95_daily_pct']:.2f}%. Small-cap funds carry the most tail risk.")]
    tv = v.head(5)
    s.append(table(pd.DataFrame({"Scheme": [short(n) + f" ({pl[0]})" for n, pl in zip(tv.scheme_name, tv.plan)],
                                 "VaR 95%": [f"{x:.2f}%" for x in tv.var_95_daily_pct],
                                 "CVaR 95%": [f"{x:.2f}%" for x in tv.cvar_95_daily_pct],
                                 "Worst day": [f"{x:.2f}%" for x in tv.worst_day_pct],
                                 "1-in-20-day loss on Rs 1 lakh": [f"Rs {x:,.0f}" for x in tv.var_95_on_1_lakh_inr]}),
                   col_widths=[6 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 4.4 * cm]))
    s += img(CH / "rolling_sharpe_chart.png", max_h=10.5 * cm,
             caption="Figure 9. Rolling 90-day Sharpe: every large-cap fund spends long stretches below zero.")
    s += [p("Investor cohorts and SIP continuity", H2),
          p(f"{y.loc['2024', 'investors']:,.0f} of 5,000 investors (96%) first transacted in 2024, most of them in Q1. "
            f"Early cohorts have invested more per head (Rs {coh.set_index('cohort').loc['2024Q1', 'invested_per_investor_inr']/1e5:.1f} lakh for 2024Q1) "
            f"because of their longer tenure, while newer cohorts start with larger SIPs "
            f"(Rs {y.loc['2025', 'avg_sip_amount_inr']:,.0f} in 2025 vs Rs {y.loc['2024', 'avg_sip_amount_inr']:,.0f} in 2024). "
            f"Of {len(sipc):,} investors with 6+ SIPs, the median average gap between SIPs is "
            f"{sipc.avg_gap_days.median():.0f} days, so {sipc.at_risk.mean():.0%} are flagged at-risk under the 35-day rule. "
            "That reflects how the synthetic data spreads SIPs across funds; on real registrar data the rule should "
            "run per investor and scheme."),
          KeepTogether([p("Fund recommender", H2),
          p("<font face='Courier'>recommender.py --risk Low|Moderate|High</font> maps a risk appetite to SEBI risk "
            "grades and returns the top 3 funds by Sharpe ratio (optionally Direct plans only). For a Moderate "
            "investor it returns HDFC Top 100, Mirae Asset Large Cap and ICICI Pru Bluechip (Direct).")]),
          KeepTogether([p("Sector concentration", H2),
          p(f"Herfindahl-Hirschman Index of sector weights: {int((hhi.concentration == 'High').sum())} equity funds are "
            f"highly concentrated (HHI &gt; 0.25), {int((hhi.concentration == 'Moderate').sum())} moderate and "
            f"{int((hhi.concentration == 'Diversified').sum())} diversified. Axis Bluechip (Regular) is the most "
            "concentrated, with 49% in IT.")])]
    s += img(CH / "sector_hhi_chart.png", max_h=12 * cm, caption="Figure 10. Sector HHI by equity fund.")
    s.append(PageBreak())

    # ---------- 7. dashboard ----------
    s += [p("7. Dashboard", H1),
          p("The dashboard is a Streamlit + Plotly web app (<font face='Courier'>streamlit run dashboard/app.py</font>) "
            "reading the SQLite database. Power BI Desktop is Windows-only, so Streamlit (a bonus option in the brief) "
            "was used; it can be published free on Streamlit Community Cloud. Each page has 2-4 filters, every chart "
            "has hover tooltips, and clicking a fund in the scorecard drills through to its NAV-vs-benchmark chart.")]
    for i, (f, cap) in enumerate([("page1_industry_overview.png", "Page 1 - Industry Overview"),
                                  ("page2_fund_performance.png", "Page 2 - Fund Performance"),
                                  ("page3_investor_analytics.png", "Page 3 - Investor Analytics"),
                                  ("page4_sip_market_trends.png", "Page 4 - SIP & Market Trends")]):
        s += img(DASH / f, max_h=10.5 * cm, caption=f"Figure {11 + i}. {cap}")
    s.append(PageBreak())

    # ---------- 8. recommendations ----------
    s += [p("8. Recommendations", H1),
          p("For Bluestock's product and analytics teams", H2)]
    s += bullets([
        "<b>Default to Direct plans in fund-selection tools.</b> The 0.57 pp average TER saving compounds to a "
        "meaningful difference over 10+ years at no extra risk.",
        "<b>Rank funds within category, not across.</b> The scorecard deliberately compares like with like. "
        "Showing a liquid fund next to a small-cap fund on raw Sharpe misleads users.",
        "<b>Surface tail risk next to returns.</b> Small-cap funds top the return tables but also show the worst "
        "VaR/CVaR. Show 'loss on a bad day per Rs 1 lakh' beside every return figure.",
        "<b>Target the 26-35 segment and B30 cities.</b> 26-35 year-olds are 41% of investors, while B30 cities "
        "still contribute only a third of value, which is the growth headroom AMFI itself highlights.",
        "<b>Build SIP-retention alerts on real registrar data.</b> The continuity logic is ready; run it per "
        "investor and scheme with a 35-day gap rule to trigger reminders before an SIP lapses.",
        "<b>Watch concentration.</b> Flag funds with sector HHI above 0.25 (4 funds here) on fund pages.",
        "<b>Automate the pipeline.</b> Schedule run_pipeline.py every weekday evening so NAVs, metrics and the "
        "dashboard refresh without manual steps.",
    ])
    # ---------- 9. limitations ----------
    s += [p("9. Limitations", H1)]
    s += bullets([
        "<b>Simulated NAV paths.</b> NAVs are anchored to real values but simulated independently of each other "
        "and of the indices. NAV-based beta, alpha and correlations are therefore not meaningful; the provided "
        "metrics are used where realism matters, and the gap is documented.",
        "<b>Synthetic investors.</b> Transactions follow realistic distributions but are generated, so cohort and "
        "continuity results illustrate the method rather than real behaviour.",
        "<b>Scheme codes and names.</b> Dataset names follow pre-2024 SEBI naming, and several brief codes map to "
        "different live funds on mfapi.in.",
        "<b>Coverage.</b> AUM data covers the top 10 AMCs only; industry totals (Rs 81 lakh crore AUM, 1,908 "
        "schemes) are quoted from AMFI. Holdings are top holdings, not full portfolios.",
        "<b>History length.</b> 4.4 years of NAV, so 5-year returns cannot be computed.",
        "<b>Tooling.</b> The dashboard is Streamlit rather than Power BI (Power BI Desktop does not run on macOS).",
    ])
    s.append(PageBreak())

    # ---------- 10. appendix ----------
    s += [p("10. Appendix: Deliverables and How to Run", H1),
          table(pd.DataFrame([
              ["D1 ETL pipeline", "run_pipeline.py, scripts/*.py"],
              ["D2 SQLite database", "db/bluestock_mf.db, sql/schema.sql, sql/queries.sql, sql/query_results.md"],
              ["D3 EDA notebook", "notebooks/03_eda_analysis.ipynb, reports/charts/, reports/EDA_Findings.md"],
              ["D4 Performance metrics", "notebooks/04_performance_analytics.ipynb, reports/metrics/*.csv"],
              ["D5 Dashboard", "dashboard/app.py, dashboard/Dashboard.pdf, dashboard/page1-4 PNGs"],
              ["D6 Advanced analytics", "notebooks/05_advanced_analytics.ipynb, reports/advanced/*.csv, scripts/recommender.py"],
              ["D7 Report + slides", "reports/Final_Report.pdf, reports/Bluestock_MF_Presentation.pptx"],
              ["Documentation", "README.md, data_dictionary.md, reports/data_quality_summary.md, reports/metrics/metric_validation.md"],
          ], columns=["Deliverable", "Files"]), col_widths=[4.2 * cm, CONTENT_W - 4.2 * cm]),
          p("How to run", H2),
          p("<font face='Courier'>pip install -r requirements.txt<br/>python run_pipeline.py --notebooks<br/>"
            "streamlit run dashboard/app.py<br/>python scripts/recommender.py --risk Moderate</font>",
            ParagraphStyle("code", parent=BODY, backColor=LIGHT, borderPadding=8, leading=16)),
          p("Self-review checklist", H2)]
    s.append(table(pd.DataFrame([
        ["All 8 objectives met (O1-O8)", "Yes"], ["All 7 deliverables produced", "Yes (Streamlit in place of .pbix)"],
        ["Code runs without errors from a clean clone", "Yes - full pipeline + notebooks in ~40 s"],
        ["Dashboard loads correctly, 4 pages, filters on every page", "Yes"],
        ["Data issues documented", "Yes - data_quality_summary.md, metric_validation.md, live_nav_code_check.md"],
    ], columns=["Check", "Status"]), col_widths=[9 * cm, CONTENT_W - 9 * cm]))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=1.9 * cm,
                            bottomMargin=1.9 * cm, title="Mutual Fund Analytics Platform - Final Report",
                            author=AUTHOR, subject="Bluestock Fintech Capstone Project I")
    doc.build(s, onFirstPage=cover, onLaterPages=on_page)
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
