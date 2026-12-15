"""Ten-year view: five holdings against the market, from our adjusted PSX prices plus one Meezan fund.

    python insights/ten_year_chart.py --data data/psx_daily_adj.csv  ->  docs/ten_year_view.png

Stock lines are price only (split and bonus adjusted, no dividends). The Meezan Islamic Fund number is a
published 10-year NAV return, not computed here, so the two are not like for like. Not advice.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

import insight_chart as ic

INK, MUTED, GRID = ic.INK, ic.MUTED, ic.GRID
NAMES = {"PSX": "PSX (exchange)", "POL": "POL", "ENGROH": "ENGROH", "FCEPL": "FCEPL"}
COLORS = {"PSX": "#257de0", "POL": "#f47230", "ENGROH": "#00b894", "FCEPL": "#f2a600", "Market": "#666666"}
FUND = ("Meezan Islamic Fund (NAV)", 9.94)  # 10-year CAGR published by finhisaab.com from MUFAP NAV history, as of 11 Dec 2026


def cagr(s: pd.Series) -> float:
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    return ((s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1) * 100


def draw(path: Path, out: Path):
    df = pd.read_csv(path, parse_dates=["date"])
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    series = {k: px[k].dropna() for k in NAMES}
    series["Market"] = ic.series(path).market
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 5.8), gridspec_kw={"width_ratios": [1.9, 1]})
    rows = []
    for k, s in series.items():
        s = s.loc["2016-11-15":]
        reb = s / s.iloc[0] * 100
        a.plot(reb.index, reb, color=COLORS[k], lw=1.6 if k != "Market" else 2.2, ls="-" if k != "Market" else (0, (5, 3)))
        rows.append((k, reb.iloc[-1], cagr(s), (s.iloc[-1] / s.max() - 1) * 100, (s / s.cummax() - 1).min() * 100))
    rows.sort(key=lambda r: -r[1])
    # direct labels at line ends, nudged apart
    ys = []
    for k, end, *_ in rows:
        y = end
        while any(abs(y / yy - 1) < 0.16 for yy in ys):
            y *= 1.17
        ys.append(y)
        a.annotate(f"{NAMES.get(k, 'Market (liquid index)')}  {end:.0f}", (series[k].index[-1], end), xytext=(a.get_xlim()[1], y),
                   textcoords="data", color=INK, fontsize=9, va="center",
                   arrowprops=dict(arrowstyle="-", color=GRID, lw=0.8))
    a.set_yscale("log")
    a.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    a.set_yticks([50, 100, 200, 400, 800]); a.set_yticklabels(["50", "100", "200", "400", "800"])
    a.set_xlim(pd.Timestamp("2016-11-01"), pd.Timestamp("2029-01-01"))
    a.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(2017, 2027, 1)])
    a.set_xticklabels([str(y) for y in range(2017, 2027)])
    a.set_title("Price since Nov 2016, each rebased to 100 at its start (log scale)", loc="left", fontsize=10.5, color=INK)
    bars = [(NAMES.get(k, "Market (liquid index)"), c, k) for k, _, c, _, _ in rows] + [(FUND[0], FUND[1], "Fund")]
    bars.sort(key=lambda r: r[1])
    for i, (n, c, k) in enumerate(bars):
        b.barh(i, c, color=COLORS.get(k, "#8a8a8a"), height=0.55)
        b.text(c + 0.4, i, f"{c:.1f}%", va="center", fontsize=9, color=INK)
    b.set_yticks(range(len(bars))); b.set_yticklabels([n for n, _, _ in bars], fontsize=9, color=INK)
    b.set_xlim(0, max(c for _, c, _ in bars) * 1.18)
    b.set_title("Average yearly gain over ~10 years", loc="left", fontsize=10.5, color=INK)
    for ax in (a, b):
        ax.grid(axis="y" if ax is a else "x", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=MUTED, length=0)
    fig.suptitle("Ten-year view: PSX, POL, ENGROH, FCEPL, the market and Meezan Islamic Fund", x=0.01, ha="left", fontsize=13, color=INK)
    fig.text(0.01, 0.01, "Stocks: price only, split and bonus adjusted, no dividends (PSX from Jun 2017). Fund: NAV return, source finhisaab.com "
             "from MUFAP, to 11 Dec 2026; no daily history was available. Not like for like. Past record, not advice.", color=MUTED, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(out, dpi=130)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ic.ROOT / "data" / "psx_daily_adj.csv"))
    a = ap.parse_args()
    for k, end, c, dd, mdd in draw(Path(a.data), ic.ROOT / "docs" / "ten_year_view.png"):
        print(f"{k:7s} rebased {end:6.0f}  CAGR {c:5.1f}%  now {dd:5.0f}% from 10y high  worst drop {mdd:5.0f}%")
