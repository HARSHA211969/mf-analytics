"""
Day 1 - Fetch live NAV history from the mfapi.in REST API.

Tasks covered
  4. GET https://api.mfapi.in/mf/125497 (HDFC Top 100 Direct), parse the JSON
     and save it as a raw CSV
  5. Fetch NAV for 5 more schemes: SBI Bluechip (119551), ICICI Bluechip (120503),
     Nippon Large Cap (118632), Axis Bluechip (119092), Kotak Bluechip (120841)

Important: scheme codes in the brief vs mfapi.in
  The brief's codes match the provided 01_fund_master.csv, so those are fetched
  first and saved to data/raw/live_nav/. But on the live API most of them belong
  to different schemes (e.g. 125497 is SBI Small Cap, not HDFC Top 100). The
  "Bluechip"/"Top 100" funds have since been renamed "Large Cap" under SEBI's
  naming rules. This script checks every response's scheme name against the
  fund we expected, also fetches the correct current code for each fund into
  data/raw/live_nav/corrected/, and writes reports/live_nav_code_check.md.

Run:  python scripts/live_nav_fetch.py
"""

from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "live_nav"
CORRECTED_DIR = OUT_DIR / "corrected"
REPORT_PATH = ROOT / "reports" / "live_nav_code_check.md"
API = "https://api.mfapi.in/mf/{code}"

# fund name in the brief, code in the brief, correct live Direct-Growth code, words
# the live scheme name must contain for the brief code to count as a match
SCHEMES = [
    ("HDFC Top 100 (Direct)", 125497, 119018, ["hdfc", "large cap|top 100"]),
    ("SBI Bluechip", 119551, 119598, ["sbi", "large cap|bluechip"]),
    ("ICICI Bluechip", 120503, 120586, ["icici", "large cap|bluechip"]),
    ("Nippon Large Cap", 118632, 118632, ["nippon", "large cap"]),
    ("Axis Bluechip", 119092, 120465, ["axis", "large cap|bluechip"]),
    ("Kotak Bluechip", 120841, 120152, ["kotak", "large cap|bluechip"]),
]

session = requests.Session()
session.headers["User-Agent"] = "bluestock-mf-capstone/1.0"


def fetch_scheme(code: int, retries: int = 3) -> dict:
    """GET one scheme from mfapi.in and return the parsed JSON."""
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(API.format(code=code), timeout=30)
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("status") != "SUCCESS" or not payload.get("data"):
                raise ValueError(f"empty or failed response for {code}: {payload.get('status')}")
            return payload
        except (requests.RequestException, ValueError) as exc:
            if attempt == retries:
                raise
            print(f"  attempt {attempt} failed for {code} ({exc}); retrying")
            time.sleep(2 * attempt)
    raise RuntimeError("unreachable")


def to_frame(payload: dict) -> pd.DataFrame:
    """Turn the mfapi JSON into a tidy NAV table, oldest date first."""
    meta = payload["meta"]
    df = pd.DataFrame(payload["data"])
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df.insert(0, "amfi_code", int(meta["scheme_code"]))
    df["scheme_name"] = meta.get("scheme_name")
    df["fund_house"] = meta.get("fund_house")
    df["scheme_category"] = meta.get("scheme_category")
    df["isin_growth"] = meta.get("isin_growth")
    return df.sort_values("date").reset_index(drop=True)


def name_matches(scheme_name: str, must_contain: list[str]) -> bool:
    name = scheme_name.lower()
    return all(re.search(pattern, name) for pattern in must_contain)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def save(df: pd.DataFrame, folder: Path, label: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"nav_{df['amfi_code'].iloc[0]}_{slug(label)}.csv"
    df.to_csv(path, index=False)
    return path


def main() -> None:
    rows = []
    for label, brief_code, correct_code, must_contain in SCHEMES:
        print(f"\n{label}: GET {API.format(code=brief_code)}")
        df = to_frame(fetch_scheme(brief_code))
        live_name = df["scheme_name"].iloc[0]
        ok = name_matches(live_name, must_contain)
        path = save(df, OUT_DIR, label)
        print(f"  live scheme: {live_name}")
        print(f"  {len(df):,} rows, {df['date'].min():%Y-%m-%d} to {df['date'].max():%Y-%m-%d}, "
              f"latest NAV {df['nav'].iloc[-1]:,.4f} -> {path.relative_to(ROOT)}")
        if not ok:
            print(f"  WARNING: code {brief_code} is not '{label}' on mfapi.in")

        corrected = None
        if not ok:
            cdf = to_frame(fetch_scheme(correct_code))
            cpath = save(cdf, CORRECTED_DIR, label)
            corrected = cdf
            print(f"  correct code {correct_code}: {cdf['scheme_name'].iloc[0]} "
                  f"({len(cdf):,} rows) -> {cpath.relative_to(ROOT)}")

        rows.append({
            "fund_in_brief": label,
            "brief_code": brief_code,
            "live_name_for_brief_code": live_name,
            "matches": "yes" if ok else "no",
            "correct_code": correct_code if not ok else brief_code,
            "correct_live_name": corrected["scheme_name"].iloc[0] if corrected is not None else live_name,
            "latest_nav_date": df["date"].max().date() if ok else corrected["date"].max().date(),
            "latest_nav": df["nav"].iloc[-1] if ok else corrected["nav"].iloc[-1],
        })
        time.sleep(0.5)  # be polite to a free API

    summary = pd.DataFrame(rows)
    write_report(summary)
    print("\n" + summary[["fund_in_brief", "brief_code", "matches", "correct_code"]].to_string(index=False))
    print(f"\nCode check written to {REPORT_PATH.relative_to(ROOT)}")


def write_report(summary: pd.DataFrame) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    n_bad = int((summary["matches"] == "no").sum())
    lines = [
        "# Live NAV fetch - scheme code check",
        "",
        f"_Generated by `live_nav_fetch.py` on {datetime.now():%Y-%m-%d %H:%M}_",
        "",
        f"{n_bad} of the {len(summary)} scheme codes in the Day 1 brief point to a different fund on mfapi.in. "
        "The brief's codes are kept in `data/raw/live_nav/` because they match the provided "
        "`01_fund_master.csv`; the correct live NAV for each fund is in `data/raw/live_nav/corrected/`. "
        "The \"Bluechip\" and \"Top 100\" funds are now named \"Large Cap\" after SEBI's scheme-naming rules.",
        "",
        "| Fund in brief | Brief code | Live scheme for that code | Match | Correct code | Correct live scheme | Latest NAV |",
        "|---|---:|---|:---:|---:|---|---:|",
    ]
    for r in summary.itertuples():
        lines.append(
            f"| {r.fund_in_brief} | {r.brief_code} | {r.live_name_for_brief_code} | {r.matches} | "
            f"{r.correct_code} | {r.correct_live_name} | {r.latest_nav:,.4f} ({r.latest_nav_date}) |"
        )
    lines += [
        "",
        "Note: the provided datasets are a teaching dataset; their NAV values for these codes are "
        "simulated and will not match the live NAVs fetched here.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
