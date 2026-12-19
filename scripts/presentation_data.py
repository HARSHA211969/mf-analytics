"""Collect the numbers used by build_presentation.js into reports/presentation_data.json."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P, MET, ADV = ROOT / "data/processed", ROOT / "reports/metrics", ROOT / "reports/advanced"
sip = pd.read_csv(P / "clean_sip.csv", parse_dates=["month"])
aum = pd.read_csv(P / "clean_aum.csv", parse_dates=["date"])
cat = pd.read_csv(P / "clean_category_inflows.csv")
sc = pd.read_csv(MET / "fund_scorecard.csv")
var = pd.read_csv(ADV / "var_cvar_report.csv")
short = lambda n, pl: n.split(" - ")[0].replace(" Fund", "") + f" ({pl[0]})"
latest = aum[aum.date == aum.date.max()].sort_values("aum_lakh_crore", ascending=False)
top_eq = sc[sc.category == "Equity"].head(8)
v = var[var.category == "Equity"].head(6)
fy = cat.groupby("category").net_inflow_crore.sum().sort_values(ascending=False)
d = {
    "sip": {"labels": sip.month.dt.strftime("%b %y").tolist(), "values": sip.sip_inflow_crore.round(0).tolist()},
    "aum": {"labels": [f.replace(" Mutual Fund", "").replace(" MF", "") for f in latest.fund_house],
            "values": latest.aum_lakh_crore.round(2).tolist()},
    "cat": {"labels": fy.index.tolist()[:6], "values": (fy.values[:6] / 1000).round(1).tolist(),
            "liquid_share": round(float(fy.iloc[0] / fy.sum() * 100))},
    "score": {"labels": [short(n, p) for n, p in zip(top_eq.scheme_name, top_eq.plan)],
              "values": top_eq.score.round(1).tolist(), "sharpe": top_eq.sharpe_ratio.round(2).tolist(),
              "cagr": top_eq.cagr_3yr_pct.round(1).tolist()},
    "var": {"labels": [short(n, p) for n, p in zip(v.scheme_name, v.plan)],
            "var": v.var_95_daily_pct.round(2).tolist(), "cvar": v.cvar_95_daily_pct.round(2).tolist()},
}
(ROOT / "reports/presentation_data.json").write_text(json.dumps(d, indent=1))
print(json.dumps({k: (v if k != "sip" else "...") for k, v in d.items()}, indent=0)[:1500])
