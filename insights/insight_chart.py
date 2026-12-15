"""One picture of the whole insight history: market, breadth and new highs on a shared time axis.

    python insights/insight_chart.py --data data/psx_daily_adj.csv   ->  docs/insights_overview.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import daily_insight as di

ROOT = di.ROOT
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def series(path: Path):
    px, vol, med_vol, liquid = di.load(path)
    ma200 = px.rolling(200, min_periods=150).mean()
    ok = liquid & ma200.notna()
    breadth = ((px > ma200) & ok).sum(axis=1) / ok.sum(axis=1).where(lambda n: n >= 30) * 100
    hi = px >= px.rolling(252, min_periods=150).max() * 0.999
    highs = (hi & liquid).sum(axis=1) / liquid.sum(axis=1).where(lambda n: n >= 30) * 100
    ret = px.pct_change(fill_method=None).where(lambda r: r.abs() < 0.11)
    mkt = (1 + ret.where(liquid.shift(1, fill_value=False)).mean(axis=1).fillna(0)).cumprod() * 100
    return pd.DataFrame({"market": mkt, "breadth": breadth, "highs": highs}).loc["2018-01-01":].dropna()


def draw(d: pd.DataFrame, out: Path):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True, gridspec_kw={"height_ratios": [1.1, 1.3, 0.8]})
    fig.patch.set_facecolor("white")
    last = d.index[-1]

    ax[0].plot(d.index, d.market, color=BLUE, lw=1.6)
    ax[0].set_title("Equal-weight liquid PSX stocks (rebased to 100)", loc="left", color=INK, fontsize=11)

    ax[1].plot(d.index, d.breadth, color=BLUE, lw=1.6)
    for y, lab in ((60, "Above 60%:\nnext year +31.8%"), (40, "Below 40%:\nnext year +6.5%")):
        ax[1].axhline(y, color=MUTED, lw=0.8, ls=(0, (4, 3)))
        ax[1].text(last + pd.Timedelta(days=200), y + (3 if y == 60 else -3), lab, color=MUTED, fontsize=8.5,
                   va="bottom" if y == 60 else "top")
    ax[1].set_ylim(0, 100)
    ax[1].set_title("Breadth: % of liquid stocks above their 200-day average", loc="left", color=INK, fontsize=11)

    ax[2].plot(d.index, d.highs, color=BLUE, lw=1.6)
    ax[2].set_ylim(bottom=0)
    ax[2].set_title("% of liquid stocks closing at a 52-week high", loc="left", color=INK, fontsize=11)

    for a, col in zip(ax, ("market", "breadth", "highs")):
        v = d[col].iloc[-1]
        a.plot([last], [v], "o", color=ORANGE, ms=8, mec="white", mew=2, clip_on=False, zorder=5)
        a.annotate(f"{v:.0f}" if col != "highs" else f"{v:.1f}%", (last, v), xytext=(10, 0 if col != "breadth" else 0),
                   textcoords="offset points", color=INK, fontsize=10, va="center", fontweight="bold")
        a.grid(axis="y", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            a.spines[sp].set_visible(False)
        a.spines["bottom"].set_color(GRID)
        a.tick_params(colors=MUTED, length=0)
    ax[2].set_xlim(d.index[0], last + pd.Timedelta(days=520))
    ax[2].set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(d.index[0].year, last.year + 1)])
    ax[2].set_xticklabels([str(y) for y in range(d.index[0].year, last.year + 1)])
    fig.suptitle(f"PSX insight overview, 2018 to {last:%d %b %Y}", x=0.01, ha="left", fontsize=14, color=INK)
    fig.text(0.01, 0.005, "Orange dot = latest reading. Liquid = at least 100k shares and Rs 5m traded per day (60-day median). "
             "Facts from adjusted prices, not advice.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(out, dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "psx_daily_adj.csv"))
    a = ap.parse_args()
    draw(series(Path(a.data)), ROOT / "docs" / "insights_overview.png")
    print("ok")
