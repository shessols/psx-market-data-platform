"""Which price signals pick PSX stocks that grow faster than the market, and do they hold up?

Signals tested (monthly, equal-weight top 10, liquid stocks only):
  mom_12_1   12-month return skipping the last month (classic momentum)
  mom_6_1    6-month return skipping the last month
  near_high  close as a share of its 52-week high (breakout proximity)
  vol_surge  20-day average volume over 120-day average, among stocks that rose in the month
  low_vol    lowest 6-month daily volatility (the opposite bet: steady growth)

Each is checked with brokerage fees, extra slippage, a strict liquidity floor and a
split-half test, because the earlier pattern hunt showed gains vanishing under those.

    python backtest/growth_signals.py --data data/psx_daily_adj.csv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
S, FEES = CFG["strategy"], CFG["fees"]
FEE = (FEES["commission_pct"] + FEES["other_charges_pct"]) / 100
OUT = ROOT / "data" / "backtest"
N = 10


def build(path: Path, min_value: float):
    df = pd.read_csv(path, parse_dates=["date"])
    df = df[df["close"] >= S["min_price"]]
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    vol = df.pivot(index="date", columns="symbol", values="volume").sort_index()
    val = (px * vol).rolling(60, min_periods=20).median()
    dr = px.pct_change(fill_method=None).where(lambda x: x.abs() < 0.11)
    m = px.resample("ME").last()
    liquid = (vol.rolling(60, min_periods=20).median().resample("ME").last() >= S["min_volume"]) & (
        val.resample("ME").last() >= min_value)
    sig = {
        "mom_12_1": m.shift(1) / m.shift(12) - 1,
        "mom_6_1": m.shift(1) / m.shift(6) - 1,
        "near_high": m / px.rolling(252, min_periods=150).max().resample("ME").last(),
        "vol_surge": (vol.rolling(20).mean() / vol.rolling(120, min_periods=60).mean()).resample("ME").last()
                     .where(m / m.shift(1) - 1 > 0),
        "low_vol": -dr.rolling(126, min_periods=80).std().resample("ME").last(),
    }
    return m, liquid, sig


def run(m, liquid, score, extra=0.0):
    rets, mk, prev = {}, {}, set()
    for i in range(13, len(m) - 1):
        s = score.iloc[i]
        nxt = m.iloc[i + 1] / m.iloc[i] - 1
        ok = liquid.iloc[i].reindex(s.index).fillna(False) & s.notna() & nxt.notna()
        if ok.sum() < 30:
            continue
        sel = list(s[ok].nlargest(N).index)
        turn = len(set(sel) - prev) / N
        rets[m.index[i + 1]] = nxt[sel].mean() - 2 * (FEE + extra) * turn
        mk[m.index[i + 1]] = nxt[ok].mean()
        prev = set(sel)
    return pd.Series(rets), pd.Series(mk)


def cagr(r):
    yrs = max((r.index[-1] - r.index[0]).days / 365.25, 0.1)
    return round(100 * ((1 + r).prod() ** (1 / yrs) - 1), 1)


def dd(r):
    eq = (1 + r).cumprod()
    return round(100 * (eq / eq.cummax() - 1).min(), 1)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data/psx_daily_adj.csv")
    a = p.parse_args()
    half = pd.Timestamp("2023-01-01")
    res: dict = {}
    for floor in (0.0, 5e6):
        m, liq, sig = build(ROOT / a.data, floor)
        block = {}
        for name, sc in sig.items():
            r, mk = run(m, liq, sc)
            r1, _ = run(m, liq, sc, extra=0.01)
            block[name] = {
                "per_year_%": cagr(r), "market_%": cagr(mk), "worst_drop_%": dd(r),
                "beats_market_months_%": round(100 * (r > mk).mean()),
                "with_1pct_slippage_%": cagr(r1),
                "2018-22_%": cagr(r[r.index < half]), "2018-22_market_%": cagr(mk[mk.index < half]),
                "2023-26_%": cagr(r[r.index >= half]), "2023-26_market_%": cagr(mk[mk.index >= half]),
            }
        res[f"liquidity_floor_Rs{int(floor / 1e6)}m_daily"] = block
        if floor == 5e6:
            i = len(m) - 1
            now = {}
            for name in ("mom_12_1", "near_high"):
                s = sig[name].iloc[i]
                ok = liq.iloc[i].reindex(s.index).fillna(False) & s.notna()
                now[name] = [str(x) for x in s[ok].nlargest(N).index]
            res["current_top10_lists_as_of"] = {"date": str(m.index[-1].date()), **now}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "growth_signals.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
