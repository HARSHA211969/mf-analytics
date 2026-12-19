"""
Day 6 - Advanced analytics and risk metrics.

Outputs (reports/advanced/ and reports/charts/):
  var_cvar_report.csv       historical 95% VaR and CVaR per fund
  rolling_sharpe_chart.png  rolling 90-day Sharpe for 5 large-cap funds
  cohort_analysis.csv       investors grouped by first-transaction year (and quarter)
  sip_continuity.csv        investors with 6+ SIPs, average gap, at-risk flag
  sector_hhi.csv            sector concentration (Herfindahl-Hirschman Index) per equity fund
  sector_hhi_chart.png

Run:  python scripts/advanced_analytics.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import viz_style as vs

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "advanced"
TRADING_DAYS = 252
RF_DAILY = 1.065 ** (1 / TRADING_DAYS) - 1
ROLLING_FUNDS = [125497, 119551, 120503, 118632, 119092]  # the brief's large-cap schemes
AT_RISK_GAP_DAYS = 35


def load():
    fm = pd.read_csv(PROCESSED / "clean_fund_master.csv")
    nav = pd.read_csv(PROCESSED / "clean_nav.csv", parse_dates=["date"])
    tx = pd.read_csv(PROCESSED / "clean_transactions.csv", parse_dates=["transaction_date"])
    port = pd.read_csv(PROCESSED / "clean_portfolio.csv")
    rets = nav.pivot(index="date", columns="amfi_code", values="nav").pct_change().iloc[1:]
    return fm, rets, tx, port


def var_cvar(rets: pd.DataFrame, fm: pd.DataFrame, level: float = 0.95) -> pd.DataFrame:
    """VaR = 5th percentile of daily returns; CVaR = mean of returns at or below VaR."""
    rows = []
    for code in rets.columns:
        r = rets[code].dropna()
        var = np.percentile(r, (1 - level) * 100)
        cvar = r[r <= var].mean()
        rows.append({"amfi_code": code, "var_95_daily_pct": var * 100, "cvar_95_daily_pct": cvar * 100,
                     "worst_day_pct": r.min() * 100, "days": len(r),
                     # loss on a Rs 1 lakh holding on a bad (1-in-20) day
                     "var_95_on_1_lakh_inr": -var * 100_000})
    out = fm[["amfi_code", "scheme_name", "category", "sub_category", "plan"]].merge(pd.DataFrame(rows))
    return out.sort_values("var_95_daily_pct")


def rolling_sharpe(rets: pd.DataFrame, fm: pd.DataFrame, window: int = 90) -> pd.DataFrame:
    """rolling mean / rolling std of excess daily returns x sqrt(252)."""
    ex = rets[ROLLING_FUNDS] - RF_DAILY
    rs = ex.rolling(window).mean() / rets[ROLLING_FUNDS].rolling(window).std() * np.sqrt(TRADING_DAYS)
    names = fm.set_index("amfi_code").scheme_name
    vs.apply()
    fig, axes = plt.subplots(len(ROLLING_FUNDS), 1, figsize=(11, 9), sharex=True, sharey=True)
    for i, (ax, code) in enumerate(zip(axes, ROLLING_FUNDS)):
        s = rs[code].dropna()
        ax.fill_between(s.index, 0, s, where=s >= 0, color=vs.SERIES[0], alpha=0.25, lw=0)
        ax.fill_between(s.index, 0, s, where=s < 0, color=vs.SERIES[7], alpha=0.25, lw=0)
        ax.plot(s.index, s, color=vs.SERIES[0], lw=1.2)
        ax.axhline(0, color=vs.TEXT_2, lw=0.8)
        ax.text(0.005, 0.92, f"{names[code]}  (latest {s.iloc[-1]:.2f}, median {s.median():.2f})",
                transform=ax.transAxes, fontsize=9, va="top", color=vs.TEXT)
        ax.grid(axis="x", visible=False)
    axes[0].set_title("Rolling 90-day Sharpe ratio, 5 large-cap funds")
    vs.subtitle(axes[0], "Excess return over 6.5% risk-free, annualised. Shaded red = negative risk-adjusted return.")
    fig.tight_layout()
    vs.save(fig, "rolling_sharpe_chart")
    plt.close(fig)
    out = rs.dropna(how="all").round(4)
    out.columns = [f"{c}_{names[c].split(' - ')[0].replace(' ', '_')}" for c in out.columns]
    return out


def cohorts(tx: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    """Group investors by year (and quarter) of their first transaction."""
    t = tx.merge(fm[["amfi_code", "scheme_name", "sub_category"]], on="amfi_code")
    first = t.groupby("investor_id").transaction_date.min()
    t["cohort_year"] = t.investor_id.map(first.dt.year)
    t["cohort_quarter"] = t.investor_id.map(first.dt.to_period("Q").astype(str))
    inflow = t[t.transaction_type != "Redemption"]

    def summarise(key: str) -> pd.DataFrame:
        g = t.groupby(key)
        sip = t[t.transaction_type == "SIP"].groupby(key).amount_inr
        res = pd.DataFrame({
            "investors": g.investor_id.nunique(),
            "transactions": g.size(),
            "avg_sip_amount_inr": sip.mean().round(0),
            "total_invested_inr": inflow.groupby(key).amount_inr.sum(),
            "total_redeemed_inr": t[t.transaction_type == "Redemption"].groupby(key).amount_inr.sum(),
            "sip_share_of_tx_pct": (t.transaction_type.eq("SIP").groupby(t[key]).mean() * 100).round(1),
        })
        res["invested_per_investor_inr"] = (res.total_invested_inr / res.investors).round(0)
        res["net_flow_inr"] = res.total_invested_inr - res.total_redeemed_inr
        res["top_fund_by_amount"] = inflow.groupby([key, "scheme_name"]).amount_inr.sum().groupby(level=0).idxmax().str[1]
        res["top_category_by_amount"] = inflow.groupby([key, "sub_category"]).amount_inr.sum().groupby(level=0).idxmax().str[1]
        res.index = res.index.astype(str)
        return res

    y = summarise("cohort_year").assign(level="year")
    q = summarise("cohort_quarter").assign(level="quarter")
    return pd.concat([y, q]).rename_axis("cohort").reset_index()


def sip_continuity(tx: pd.DataFrame) -> pd.DataFrame:
    """For investors with 6+ SIPs: average gap between consecutive SIP dates; flag > 35 days as at-risk."""
    s = tx[tx.transaction_type == "SIP"].sort_values(["investor_id", "transaction_date"])
    counts = s.groupby("investor_id").size()
    s = s[s.investor_id.isin(counts[counts >= 6].index)].copy()
    s["gap_days"] = s.groupby("investor_id").transaction_date.diff().dt.days
    out = s.groupby("investor_id").agg(
        sip_count=("transaction_date", "size"), first_sip=("transaction_date", "min"),
        last_sip=("transaction_date", "max"), avg_gap_days=("gap_days", "mean"),
        max_gap_days=("gap_days", "max"), avg_sip_inr=("amount_inr", "mean"),
        state=("state", "first"), age_group=("age_group", "first"), city_tier=("city_tier", "first"))
    out["avg_gap_days"] = out.avg_gap_days.round(1)
    out["avg_sip_inr"] = out.avg_sip_inr.round(0)
    out["at_risk"] = out.avg_gap_days > AT_RISK_GAP_DAYS
    out["first_sip"] = out.first_sip.dt.date
    out["last_sip"] = out.last_sip.dt.date
    return out.reset_index().sort_values("avg_gap_days", ascending=False)


def sector_hhi(port: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    """HHI = sum(sector_weight^2) with weights as fractions (0-1). >0.25 = highly concentrated."""
    w = port.groupby(["amfi_code", "sector"]).weight_pct.sum().reset_index()
    w["w"] = w.weight_pct / w.groupby("amfi_code").weight_pct.transform("sum")
    hhi = w.groupby("amfi_code").agg(hhi=("w", lambda x: (x ** 2).sum()), sectors=("sector", "nunique"),
                                     top_sector_weight_pct=("weight_pct", "max"))
    top = w.loc[w.groupby("amfi_code").weight_pct.idxmax()].set_index("amfi_code").sector
    hhi["top_sector"] = top
    hhi["effective_sectors"] = (1 / hhi.hhi).round(1)
    hhi["concentration"] = pd.cut(hhi.hhi, [0, 0.15, 0.25, 1], labels=["Diversified", "Moderate", "High"])
    out = fm[["amfi_code", "scheme_name", "sub_category", "plan"]].merge(hhi.reset_index(), on="amfi_code")
    out = out.sort_values("hhi", ascending=False)

    vs.apply()
    d = out.sort_values("hhi")
    fig, ax = plt.subplots(figsize=(10, 9))
    colors = [vs.SERIES[7] if c == "High" else vs.SERIES[3] if c == "Moderate" else vs.SERIES[0] for c in d.concentration]
    labels = d.scheme_name.str.replace(r" - .*", "", regex=True) + " (" + d.plan.str[0] + ")"
    ax.barh(labels, d.hhi, color=colors, height=0.7)
    for x_, lab in [(0.15, "0.15"), (0.25, "0.25 high")]:
        ax.axvline(x_, color=vs.TEXT_2, lw=0.8, ls="--")
        ax.text(x_, len(d) - 0.2, f" {lab}", fontsize=8, color=vs.TEXT_2, va="bottom")
    for i, (h, sct) in enumerate(zip(d.hhi, d.top_sector)):
        ax.text(h, i, f" {h:.2f}  top: {sct}", va="center", fontsize=7.5, color=vs.TEXT_2)
    ax.set_xlim(0, d.hhi.max() * 1.45)
    ax.grid(axis="y", visible=False); ax.set_xlabel("Sector HHI (0-1, higher = more concentrated)")
    ax.set_title("Sector concentration of equity fund portfolios")
    vs.subtitle(ax, "Blue < 0.15 diversified, yellow 0.15-0.25 moderate, red > 0.25 high")
    vs.save(fig, "sector_hhi_chart")
    plt.close(fig)
    return out


def main() -> dict[str, pd.DataFrame]:
    OUT.mkdir(parents=True, exist_ok=True)
    fm, rets, tx, port = load()
    res = {
        "var_cvar_report": var_cvar(rets, fm),
        "rolling_sharpe": rolling_sharpe(rets, fm),
        "cohort_analysis": cohorts(tx, fm),
        "sip_continuity": sip_continuity(tx),
        "sector_hhi": sector_hhi(port, fm),
    }
    for name, df in res.items():
        df.round(4).to_csv(OUT / f"{name}.csv", index=(name == "rolling_sharpe"))
    return res


if __name__ == "__main__":
    r = main()
    print(r["var_cvar_report"].head(5)[["scheme_name", "var_95_daily_pct", "cvar_95_daily_pct"]].to_string(index=False))
    print(r["cohort_analysis"].to_string(index=False))
    sc = r["sip_continuity"]
    print(f"\nSIP continuity: {len(sc)} investors with 6+ SIPs, {sc.at_risk.mean():.0%} at risk, median gap {sc.avg_gap_days.median():.0f} days")
    print(r["sector_hhi"].head(5).to_string(index=False))
