"""Does market breadth tell us when forward returns on the PSX were better or worse?

Breadth = share of liquid stocks trading above their own 200-day average at month end.
For each month we take the equal-weight average 12-month forward return of those liquid
stocks and group months by breadth. Overlapping windows and about ten years of data mean
this is a research lead, not a trading rule.

    python backtest/breadth.py --data data/psx_daily_adj.csv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
S = yaml.safe_load((ROOT / "config.yaml").read_text())["strategy"]
OUT = ROOT / "data" / "backtest"
BUCKETS = [(0, 0.4, "below 40%"), (0.4, 0.6, "40% to 60%"), (0.6, 1.01, "60% and above")]


def analyse(path: Path, min_value: float = 5e6) -> dict:
    df = pd.read_csv(path, parse_dates=["date"])
    df = df[df["close"] >= S["min_price"]]
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    vol = df.pivot(index="date", columns="symbol", values="volume").sort_index()
    liquid_d = (vol.rolling(60, min_periods=20).median() >= S["min_volume"]) & (
        (px * vol).rolling(60, min_periods=20).median() >= min_value)
    ma = px.rolling(200, min_periods=150).mean()
    above = (px > ma).astype(float).where(ma.notna() & px.notna())
    m_px = px.resample("ME").last()
    liq = liquid_d.resample("ME").last().reindex(m_px.index).fillna(False)
    ab = above.resample("ME").last().reindex(m_px.index).where(liq)
    breadth = (ab.sum(axis=1) / ab.notna().sum(axis=1).where(lambda n: n >= 30)).dropna()
    fwd = (m_px.shift(-12) / m_px - 1).where(liq).clip(upper=5)
    avg_fwd = fwd.mean(axis=1)
    d = pd.DataFrame({"breadth": breadth, "fwd12": avg_fwd}).dropna()
    rows = []
    for lo, hi, label in BUCKETS:
        g = d[(d.breadth >= lo) & (d.breadth < hi)]
        rows.append({"breadth": label, "months": int(len(g)),
                     "avg_fwd_12m_pct": round(float(g.fwd12.mean() * 100), 1) if len(g) else None})
    return {"all_months_avg_fwd_12m_pct": round(float(d.fwd12.mean() * 100), 1),
            "months_tested": int(len(d)), "buckets": rows,
            "latest_data_date": str(px.index[-1].date()),
            "latest_breadth_pct": round(float(breadth.iloc[-1] * 100), 1)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "psx_daily_adj.csv"))
    res = analyse(Path(ap.parse_args().data))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "breadth.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
