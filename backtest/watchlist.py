"""Forward test of the near-52-week-high signal: log picks today, grade them later.

The backtest (docs/growth_signals.md) is history. This script records the signal's live
top 10 with the price you could have bought at, then grades earlier picks against the
equal-weight market of liquid stocks. No hindsight: a pick is only graded on prices after it was logged.

    python backtest/watchlist.py --data data/psx_daily_adj.csv           # log today's picks, grade old ones
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
S = yaml.safe_load((ROOT / "config.yaml").read_text())["strategy"]
LOG = ROOT / "docs" / "paper_trade_log.csv"
MIN_VALUE, N = 5e6, 10


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data/psx_daily_adj.csv")
    a = p.parse_args()
    df = pd.read_csv(ROOT / a.data, parse_dates=["date"])
    df = df[df["close"] >= S["min_price"]]
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    vol = df.pivot(index="date", columns="symbol", values="volume").sort_index()
    liquid = (vol.rolling(60, min_periods=20).median() >= S["min_volume"]) & \
             ((px * vol).rolling(60, min_periods=20).median() >= MIN_VALUE)
    today = px.index[-1]
    score = px.iloc[-1] / px.rolling(252, min_periods=150).max().iloc[-1]
    ok = liquid.iloc[-1] & score.notna() & px.iloc[-1].notna()
    picks = score[ok].nlargest(N)
    new = pd.DataFrame({"pick_date": today.date(), "symbol": picks.index,
                        "entry_close": px.iloc[-1][picks.index].values,
                        "pct_of_52w_high": (100 * picks.values).round(1)})
    old = pd.read_csv(LOG) if LOG.exists() else pd.DataFrame(columns=new.columns)
    if str(today.date()) not in set(old["pick_date"].astype(str)):
        old = pd.concat([old, new], ignore_index=True)
        old.to_csv(LOG, index=False)
    print(f"Picks as of {today.date()}:")
    print(new.to_string(index=False))
    old["pick_date"] = pd.to_datetime(old["pick_date"])
    for d, g in old.groupby("pick_date"):
        if d >= today:
            continue
        r = (px.iloc[-1][g["symbol"]].values / g["entry_close"].values - 1).mean()
        mk = (px.iloc[-1] / px.loc[d])[liquid.loc[d] & px.loc[d].notna()].dropna().sub(1).mean()
        print(f"{d.date()} picks: {100 * r:+.1f}% vs liquid market {100 * mk:+.1f}% (to {today.date()})")


if __name__ == "__main__":
    main()
