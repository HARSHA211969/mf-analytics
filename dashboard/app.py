"""
Bluestock MF Analytics - interactive 4-page dashboard (Streamlit).

Pages: Industry Overview, Fund Performance, Investor Analytics, SIP & Market Trends.
Reads db/bluestock_mf.db (built by scripts/etl_pipeline.py) and reports/metrics/.

Run:  streamlit run dashboard/app.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "bluestock_mf.db"
METRICS = ROOT / "reports" / "metrics" / "all_metrics.csv"

NAVY, ORANGE = "#0b2545", "#f5a623"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
PAGES = ["Industry Overview", "Fund Performance", "Investor Analytics", "SIP & Market Trends"]

# Industry-wide figures from AMFI (Dec 2025), quoted in the project brief; the datasets cover
# the top 10 AMCs only, so these headline numbers are not derivable from the tables.
AMFI_INDUSTRY_AUM_LAKH_CR = 81.0
AMFI_TOTAL_SCHEMES = 1908

st.set_page_config(page_title="Bluestock MF Analytics", page_icon="📈", layout="wide")
st.markdown(f"""
<style>
  .block-container {{padding-top: 1.2rem; padding-bottom: 1rem;}}
  [data-testid="stSidebar"] {{background: {NAVY};}}
  [data-testid="stSidebar"] * {{color: #f3f6fb !important;}}
  [data-testid="stSidebar"] [data-baseweb="select"] *, [data-testid="stSidebar"] input {{color: #191919 !important;}}
  [data-testid="stSidebar"] [data-baseweb="tag"] * {{color: #ffffff !important;}}
  .kpi {{background:#ffffff; border:1px solid #e6e9ef; border-left:4px solid {ORANGE}; border-radius:8px;
         padding:12px 16px;}}
  .kpi .label {{font-size:0.78rem; color:#666; text-transform:uppercase; letter-spacing:.04em;}}
  .kpi .value {{font-size:1.7rem; font-weight:700; color:{NAVY}; line-height:1.2;}}
  .kpi .sub {{font-size:0.75rem; color:#666;}}
  h1, h2, h3 {{color:{NAVY};}}
  .brand {{font-weight:800; font-size:1.35rem; letter-spacing:.02em;}}
  .brand span {{color:{ORANGE} !important;}}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load() -> dict[str, pd.DataFrame]:
    with sqlite3.connect(DB) as c:
        q = lambda s: pd.read_sql_query(s, c)
        d = {
            "fund": q("SELECT * FROM dim_fund"),
            "nav": q("SELECT amfi_code, nav_date, nav FROM fact_nav"),
            "tx": q("SELECT * FROM fact_transactions"),
            "perf": q("SELECT * FROM fact_performance"),
            "aum": q("SELECT * FROM fact_aum"),
            "sip": q("SELECT * FROM fact_sip_industry"),
            "cat": q("SELECT * FROM fact_category_inflows"),
            "fol": q("SELECT * FROM fact_folio_count"),
            "bench": q("SELECT date, index_name, close_value FROM fact_benchmark"),
        }
    for k, col in [("nav", "nav_date"), ("tx", "transaction_date"), ("aum", "date"), ("sip", "month"),
                   ("cat", "month"), ("fol", "month"), ("bench", "date")]:
        d[k][col] = pd.to_datetime(d[k][col])
    d["metrics"] = pd.read_csv(METRICS) if METRICS.exists() else pd.DataFrame()
    return d


def kpi(col, label: str, value: str, sub: str = "") -> None:
    col.markdown(f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def style(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white",
                      paper_bgcolor="white", font=dict(family="Inter, Arial", size=12, color="#191919"),
                      title_font=dict(size=14, color=NAVY), showlegend=legend,
                      legend=dict(orientation="h", y=-0.15), hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(showgrid=False, linecolor="#c4c4c4")
    fig.update_yaxes(gridcolor="#eeeeee", zeroline=False)
    return fig


def hbar_room(fig: go.Figure, max_value: float) -> go.Figure:
    """Leave space to the right of horizontal bars so outside labels are not clipped."""
    fig.update_xaxes(range=[0, max_value * 1.2])
    fig.update_traces(cliponaxis=False)
    return fig


def short(name: str) -> str:
    return name.split(" - ")[0].replace(" Fund", "")


D = load()
fund = D["fund"]

# ---------------- sidebar ----------------
with st.sidebar:
    st.markdown('<div class="brand">BLUESTOCK <span>FINTECH</span></div>', unsafe_allow_html=True)
    st.caption("Mutual Fund Analytics Platform")
    qp = st.query_params.get("page")
    default = PAGES.index(qp) if qp in PAGES else 0
    page = st.radio("Page", PAGES, index=default, label_visibility="collapsed")
    st.divider()
    st.caption("Filters")

# =========================================================
if page == "Industry Overview":
    with st.sidebar:
        houses = st.multiselect("Fund house", sorted(D["aum"].fund_house.unique()), placeholder="All fund houses")
        yrs = st.slider("Year range", 2022, 2025, (2022, 2025))
    aum = D["aum"][(D["aum"].date.dt.year >= yrs[0]) & (D["aum"].date.dt.year <= yrs[1])]
    if houses:
        aum = aum[aum.fund_house.isin(houses)]

    st.title("Industry Overview")
    c = st.columns(4)
    sip_last, fol_last = D["sip"].iloc[-1], D["fol"].iloc[-1]
    kpi(c[0], "Industry AUM", f"Rs {AMFI_INDUSTRY_AUM_LAKH_CR:.0f}L Cr", "AMFI, Dec 2025")
    kpi(c[1], "Monthly SIP inflow", f"Rs {sip_last.sip_inflow_crore:,.0f} Cr", f"{sip_last.month:%b %Y}, all-time high")
    kpi(c[2], "Investor folios", f"{fol_last.total_folios_crore:.2f} Cr", f"{fol_last.month:%b %Y}")
    kpi(c[3], "Schemes", f"{AMFI_TOTAL_SCHEMES:,}", "AMFI, Dec 2025")
    st.write("")

    l, r = st.columns([1.25, 1])
    tot = aum.groupby("date", as_index=False).aum_lakh_crore.sum()
    fig = px.line(tot, x="date", y="aum_lakh_crore", markers=True,
                  title="AUM of the top-10 fund houses (Rs lakh crore)",
                  labels={"date": "", "aum_lakh_crore": "AUM (Rs lakh crore)"})
    fig.update_traces(line_color=SERIES[0], line_width=2.5, marker=dict(size=8, line=dict(color="white", width=2)),
                      hovertemplate="%{x|%b %Y}<br>Rs %{y:.1f} lakh crore<extra></extra>")
    l.plotly_chart(style(fig, legend=False), use_container_width=True)

    latest = aum[aum.date == aum.date.max()].sort_values("aum_lakh_crore")
    fig = px.bar(latest, x="aum_lakh_crore", y="fund_house", orientation="h",
                 title=f"AUM by fund house, {aum.date.max():%b %Y}", text="aum_lakh_crore",
                 labels={"aum_lakh_crore": "Rs lakh crore", "fund_house": ""})
    fig.update_traces(marker_color=SERIES[0], texttemplate="%{text:.2f}", textposition="outside",
                      hovertemplate="%{y}<br>Rs %{x:.2f} lakh crore<extra></extra>")
    r.plotly_chart(hbar_room(style(fig, legend=False), latest.aum_lakh_crore.max()), use_container_width=True)

    l, r = st.columns([1.25, 1])
    fol = D["fol"].melt("month", ["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"],
                        var_name="type", value_name="folios")
    fol["type"] = fol["type"].str.replace("_folios_crore", "").str.title()
    fig = px.area(fol, x="month", y="folios", color="type", color_discrete_sequence=SERIES,
                  title="Investor folios by asset class (crore)", labels={"month": "", "folios": "Folios (crore)", "type": ""})
    l.plotly_chart(style(fig), use_container_width=True)
    growth = aum.sort_values("date").groupby("fund_house").aum_crore.agg(["first", "last"])
    growth["growth_pct"] = (growth["last"] / growth["first"] - 1) * 100
    growth = growth.sort_values("growth_pct").reset_index()
    fig = px.bar(growth, x="growth_pct", y="fund_house", orientation="h", text="growth_pct",
                 title=f"AUM growth {yrs[0]}-{yrs[1]} (%)", labels={"growth_pct": "%", "fund_house": ""})
    fig.update_traces(marker_color=SERIES[2], texttemplate="%{text:.0f}%", textposition="outside")
    r.plotly_chart(hbar_room(style(fig, legend=False), growth.growth_pct.max()), use_container_width=True)

# =========================================================
elif page == "Fund Performance":
    m = D["metrics"]
    perf = D["perf"].drop(columns=["expense_ratio_pct"]).merge(fund, on="amfi_code")
    with st.sidebar:
        fh = st.multiselect("Fund house", sorted(fund.fund_house.unique()), placeholder="All fund houses")
        cat = st.multiselect("Category", sorted(fund.sub_category.unique()), placeholder="All categories")
        plan = st.multiselect("Plan", ["Regular", "Direct"], placeholder="Both plans")
        source = st.radio("Metric source", ["Provided (07_scheme_performance)", "Computed from NAV (Day 4)"])
    sel = fund.copy()
    if fh: sel = sel[sel.fund_house.isin(fh)]
    if cat: sel = sel[sel.sub_category.isin(cat)]
    if plan: sel = sel[sel.plan.isin(plan)]
    codes = set(sel.amfi_code)

    st.title("Fund Performance")
    if source.startswith("Provided"):
        t = perf[perf.amfi_code.isin(codes)].rename(columns={"return_3yr_pct": "ret3", "std_dev_ann_pct": "vol",
                                                             "sharpe_ratio": "sharpe", "max_drawdown_pct": "mdd"})
        t = t.merge(m[["amfi_code", "score_provided_metrics"]].rename(columns={"score_provided_metrics": "score"}), on="amfi_code")
    else:
        t = m[m.amfi_code.isin(codes)].rename(columns={"cagr_3yr_pct": "ret3", "volatility_ann_pct": "vol",
                                                       "sharpe_ratio": "sharpe", "max_drawdown_pct": "mdd"})
        t = t.merge(D["perf"][["amfi_code", "aum_crore"]], on="amfi_code")
        st.info("NAV-computed metrics: in this dataset NAVs were simulated independently of the indices, "
                "so beta/alpha are not meaningful. See reports/metrics/metric_validation.md.", icon="ℹ️")

    c = st.columns(4)
    if len(t):
        best = t.sort_values("score", ascending=False).iloc[0]
        kpi(c[0], "Schemes shown", f"{len(t)}", f"of {len(fund)}")
        kpi(c[1], "Top score", short(best.scheme_name), f"{best.score:.0f} / 100 within {best.category.lower()}")
        kpi(c[2], "Median 3y return", f"{t.ret3.median():.1f}%", "CAGR")
        kpi(c[3], "Median Sharpe", f"{t.sharpe.median():.2f}", "Rf 6.5%")
    st.write("")

    l, r = st.columns([1, 1.15])
    fig = px.scatter(t, x="vol", y="ret3", size="aum_crore", color="category", size_max=22, opacity=0.75,
                     color_discrete_sequence=SERIES, hover_name="scheme_name",
                     hover_data={"vol": ":.1f", "ret3": ":.1f", "aum_crore": ":,.0f", "sharpe": ":.2f", "category": False},
                     title="Risk vs return (bubble = AUM)",
                     labels={"vol": "Volatility, annualised std dev (%)", "ret3": "3-year return (%)", "category": ""})
    fig.update_traces(marker=dict(line=dict(color="white", width=2)))
    l.plotly_chart(style(fig, 400), use_container_width=True)

    tbl = t.assign(scheme=t.scheme_name.map(short) + " (" + t.plan.str[0] + ")")[
        ["amfi_code", "scheme", "ret3", "sharpe", "mdd", "expense_ratio_pct", "score"]] \
        .sort_values("score", ascending=False).rename(columns={
            "scheme": "Scheme", "sub_category": "Category", "ret3": "3y %", "sharpe": "Sharpe",
            "mdd": "Max DD %", "expense_ratio_pct": "TER %", "score": "Score"}).round(2)
    r.markdown(f"<h3 style='font-size:14px;margin:6px 0'>Fund scorecard - click a row to drill through</h3>", unsafe_allow_html=True)
    ev = r.dataframe(tbl.drop(columns="amfi_code"), hide_index=True, height=360, use_container_width=True,
                     on_select="rerun", selection_mode="single-row",
                     column_config={
                         "Scheme": st.column_config.TextColumn(width="medium"),
                         "3y %": st.column_config.NumberColumn(width="small", format="%.1f"),
                         "Sharpe": st.column_config.NumberColumn(width="small", format="%.2f"),
                         "Max DD %": st.column_config.NumberColumn(width="small", format="%.1f"),
                         "TER %": st.column_config.NumberColumn(width="small", format="%.2f"),
                         "Score": st.column_config.NumberColumn("Score", format="%.0f", width="small")})
    rows = ev.selection.rows if ev and ev.selection else []
    pick = tbl.iloc[rows[0]].amfi_code if rows else tbl.iloc[0].amfi_code if len(tbl) else None

    if pick is not None:
        f = fund.set_index("amfi_code").loc[pick]
        nav = D["nav"][D["nav"].amfi_code == pick].set_index("nav_date").nav
        bidx = m.set_index("amfi_code").loc[pick, "own_benchmark_index"] if len(m) else "NIFTY100"
        b = D["bench"][D["bench"].index_name == bidx].set_index("date").close_value
        b = b[b.index >= nav.index.min()]
        df = pd.DataFrame({short(f.scheme_name) + f" ({f.plan})": nav / nav.iloc[0] * 100, bidx: b / b.iloc[0] * 100})
        fig = px.line(df, title=f"NAV vs benchmark ({bidx}), indexed to 100",
                      color_discrete_sequence=[SERIES[0], "#888888"], labels={"value": "Indexed", "index": "", "variable": ""})
        fig.update_traces(hovertemplate="%{x|%d %b %Y}<br>%{y:.1f}<extra>%{fullData.name}</extra>")
        st.plotly_chart(style(fig, 320), use_container_width=True)

# =========================================================
elif page == "Investor Analytics":
    tx = D["tx"]
    with st.sidebar:
        states = st.multiselect("State", sorted(tx.state.unique()), placeholder="All states")
        ages = st.multiselect("Age group", sorted(tx.age_group.unique()), placeholder="All ages")
        tiers = st.multiselect("City tier", ["T30", "B30"], placeholder="T30 and B30")
    if states: tx = tx[tx.state.isin(states)]
    if ages: tx = tx[tx.age_group.isin(ages)]
    if tiers: tx = tx[tx.city_tier.isin(tiers)]

    st.title("Investor Analytics")
    sip = tx[tx.transaction_type == "SIP"]
    c = st.columns(4)
    kpi(c[0], "Investors", f"{tx.investor_id.nunique():,}", "unique")
    kpi(c[1], "Transactions", f"{len(tx):,}", f"Rs {tx.amount_inr.sum() / 1e7:,.1f} Cr")
    kpi(c[2], "Average SIP", f"Rs {sip.amount_inr.mean():,.0f}", f"median Rs {sip.amount_inr.median():,.0f}")
    kpi(c[3], "KYC pending", f"{(tx.kyc_status == 'Pending').mean():.1%}", "of transactions")
    st.write("")

    l, r = st.columns([1.3, 1])
    st_amt = tx.groupby("state", as_index=False).amount_inr.sum().sort_values("amount_inr")
    st_amt["crore"] = st_amt.amount_inr / 1e7
    fig = px.bar(st_amt, x="crore", y="state", orientation="h", text="crore", title="Transaction value by state (Rs crore)",
                 labels={"crore": "Rs crore", "state": ""})
    fig.update_traces(marker_color=SERIES[0], texttemplate="%{text:.1f}", textposition="outside")
    l.plotly_chart(hbar_room(style(fig, 380, False), st_amt.crore.max()), use_container_width=True)
    mix = tx.groupby("transaction_type", as_index=False).amount_inr.sum()
    fig = px.pie(mix, names="transaction_type", values="amount_inr", hole=0.55, title="SIP vs Lumpsum vs Redemption (value)",
                 color="transaction_type", color_discrete_map={"SIP": SERIES[0], "Lumpsum": SERIES[1], "Redemption": SERIES[2]})
    fig.update_traces(textinfo="label+percent", marker=dict(line=dict(color="white", width=2)))
    r.plotly_chart(style(fig, 380, False), use_container_width=True)

    l, r = st.columns([1, 1.3])
    age = sip.groupby("age_group", as_index=False).amount_inr.mean()
    fig = px.bar(age, x="age_group", y="amount_inr", text="amount_inr", title="Average SIP by age group (Rs)",
                 labels={"age_group": "", "amount_inr": "Rs"})
    fig.update_traces(marker_color=SERIES[0], texttemplate="%{text:,.0f}", textposition="outside")
    l.plotly_chart(style(fig, 340, False), use_container_width=True)
    mon = tx.groupby([pd.Grouper(key="transaction_date", freq="MS"), "transaction_type"]).size().reset_index(name="n")
    fig = px.line(mon, x="transaction_date", y="n", color="transaction_type", markers=True,
                  color_discrete_map={"SIP": SERIES[0], "Lumpsum": SERIES[1], "Redemption": SERIES[2]},
                  title="Monthly transaction count", labels={"transaction_date": "", "n": "Transactions", "transaction_type": ""})
    r.plotly_chart(style(fig, 340), use_container_width=True)

# =========================================================
else:
    sipd, cat, bench = D["sip"], D["cat"], D["bench"]
    with st.sidebar:
        yrs = st.slider("Year range", 2022, 2025, (2022, 2025))
        cats = st.multiselect("Fund category (heat map)", sorted(cat.category.unique()), placeholder="All categories")
    sipd = sipd[(sipd.month.dt.year >= yrs[0]) & (sipd.month.dt.year <= yrs[1])]
    if cats: cat = cat[cat.category.isin(cats)]

    st.title("SIP & Market Trends")
    last = D["sip"].iloc[-1]; prev = D["sip"].iloc[-13]
    c = st.columns(4)
    kpi(c[0], "SIP inflow", f"Rs {last.sip_inflow_crore:,.0f} Cr", f"{last.month:%b %Y}")
    kpi(c[1], "SIP inflow YoY", f"{last.yoy_growth_pct:+.1f}%", f"vs {prev.month:%b %Y}")
    kpi(c[2], "Active SIP accounts", f"{last.active_sip_accounts_crore:.2f} Cr",
        f"{(last.active_sip_accounts_crore / prev.active_sip_accounts_crore - 1) * 100:+.1f}% YoY")
    kpi(c[3], "SIP AUM", f"Rs {last.sip_aum_lakh_crore:.1f}L Cr", f"{last.month:%b %Y}")
    st.write("")

    # Two aligned charts instead of one dual-axis chart: each measure keeps its own honest scale.
    n50 = bench[(bench.index_name == "NIFTY50")].set_index("date").close_value.resample("MS").last()
    n50 = n50[(n50.index >= sipd.month.min()) & (n50.index <= sipd.month.max())]
    l, r = st.columns(2)
    fig = px.bar(sipd, x="month", y="sip_inflow_crore", title="Monthly SIP inflow (Rs crore)",
                 labels={"month": "", "sip_inflow_crore": "Rs crore"})
    fig.update_traces(marker_color=SERIES[0], hovertemplate="%{x|%b %Y}<br>Rs %{y:,.0f} Cr<extra></extra>")
    l.plotly_chart(style(fig, 300, False), use_container_width=True)
    fig = px.line(n50.reset_index(), x="date", y="close_value", title="NIFTY 50, month-end close",
                  labels={"date": "", "close_value": "Index level"})
    fig.update_traces(line_color=SERIES[1], hovertemplate="%{x|%b %Y}<br>%{y:,.0f}<extra></extra>")
    r.plotly_chart(style(fig, 300, False), use_container_width=True)

    l, r = st.columns([1.6, 1])
    h = cat.pivot(index="category", columns="month", values="net_inflow_crore")
    h = h.loc[h.sum(axis=1).sort_values().index]
    fig = go.Figure(go.Heatmap(z=h.values, x=[d.strftime("%b %y") for d in h.columns], y=h.index,
                               colorscale=[[i / 6, c_] for i, c_ in enumerate(BLUES)], xgap=2, ygap=2,
                               hovertemplate="%{y}<br>%{x}: Rs %{z:,.0f} Cr<extra></extra>",
                               colorbar=dict(title="Rs Cr")))
    fig.update_layout(title="Net inflows by category, FY25")
    l.plotly_chart(style(fig, 400, False), use_container_width=True)
    top5 = cat.groupby("category", as_index=False).net_inflow_crore.sum().nlargest(5, "net_inflow_crore").sort_values("net_inflow_crore")
    fig = px.bar(top5, x="net_inflow_crore", y="category", orientation="h", text="net_inflow_crore",
                 title="Top 5 categories by net inflow, FY25", labels={"net_inflow_crore": "Rs crore", "category": ""})
    fig.update_traces(marker_color=SERIES[0], texttemplate="%{text:,.0f}", textposition="outside")
    r.plotly_chart(hbar_room(style(fig, 400, False), top5.net_inflow_crore.max()), use_container_width=True)

st.caption("Data: AMFI India, mfapi.in, NSE/BSE (educational dataset; NAV and investor data partly simulated). "
           "Not investment advice.")
