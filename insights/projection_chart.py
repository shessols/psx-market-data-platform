"""Range of outcomes from history, not a forecast.

Takes every past day, looks at what the equal-weight liquid PSX index did over the next 1 to 12
months, and applies those percentiles to today's level. History here is about 8 independent
12-month periods, so the range is wide and the signal is weak.

    python insights/projection_chart.py --data data/psx_daily_adj.csv  ->  docs/projection_scenarios.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import insight_chart as ic

BLUE, ORANGE, INK, MUTED, GRID = ic.BLUE, ic.ORANGE, ic.INK, ic.MUTED, ic.GRID


def cone(m: pd.Series, horizons=range(21, 253, 21)):
    rows = []
    for h in horizons:
        f = (m.shift(-h) / m - 1).dropna()
        q = f.quantile([.1, .25, .5, .75, .9])
        rows.append((h, *(m.iloc[-1] * (1 + q.values))))
    return pd.DataFrame(rows, columns=["h", "p10", "p25", "p50", "p75", "p90"]).set_index("h")


def draw(m: pd.Series, out: Path):
    c = cone(m)
    last = m.index[-1]
    fut = [last + pd.offsets.BDay(int(h)) for h in c.index]
    now = pd.DataFrame({"x": [last] + fut, **{k: [m.iloc[-1]] + list(c[k]) for k in c.columns}}).set_index("x")
    fig, ax = plt.subplots(figsize=(11, 5.6))
    h = m.loc[last - pd.Timedelta(days=3 * 365):]
    ax.plot(h.index, h, color=BLUE, lw=1.8)
    ax.fill_between(now.index, now.p10, now.p90, color=BLUE, alpha=0.12, lw=0)
    ax.fill_between(now.index, now.p25, now.p75, color=BLUE, alpha=0.25, lw=0)
    ax.plot(now.index, now.p50, color=BLUE, lw=1.4, ls=(0, (4, 3)))
    ax.plot([last], [m.iloc[-1]], "o", color=ORANGE, ms=8, mec="white", mew=2, zorder=5)
    end = now.index[-1]
    for k, lab in (("p90", "Strong year (1 in 10)"), ("p50", "Typical"), ("p10", "Weak year (1 in 10)")):
        ax.annotate(f"{lab}: {now[k].iloc[-1]:.0f} ({now[k].iloc[-1] / m.iloc[-1] * 100 - 100:+.0f}%)",
                    (end, now[k].iloc[-1]), xytext=(8, 0), textcoords="offset points", color=INK, fontsize=9, va="center")
    ax.annotate(f"Now: {m.iloc[-1]:.0f}", (last, m.iloc[-1]), xytext=(-8, 14), textcoords="offset points",
                color=INK, fontsize=10, fontweight="bold", ha="right")
    ax.set_xlim(h.index[0], end + pd.Timedelta(days=330))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)
    fig.suptitle("Where the PSX liquid-stock index has gone in the 12 months after any past day, applied to today",
                 x=0.01, ha="left", fontsize=12.5, color=INK)
    fig.text(0.01, 0.01, "Darker band = middle half of outcomes, lighter = 80%. Built from about 8 independent 12-month "
             "periods since 2018 (2 full bear cycles). A range of what has happened, not a forecast or advice.",
             color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(out, dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ic.ROOT / "data" / "psx_daily_adj.csv"))
    a = ap.parse_args()
    draw(ic.series(Path(a.data)).market, ic.ROOT / "docs" / "projection_scenarios.png")
    print("ok")
