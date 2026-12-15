"""Five stocks, each against its own history: what happened in the 12 months after any past day.

    python insights/watchlist_chart.py --data data/psx_daily_adj.csv  ->  docs/watchlist_ranges.png

Facts about the past, not predictions or advice. Each stock's range comes from its own price history
(about 8 to 10 years), so the 12-month numbers rest on very few independent periods.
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
WATCH = [("PSX", "Pakistan Stock Exchange"), ("POL", "Pakistan Oilfields"),
         ("ENGROH", "Engro Holdings"), ("FCEPL", "Frieslandcampina Engro")]


def stats(px: pd.Series) -> dict:
    f = (px.shift(-252) / px - 1).dropna() * 100
    q = f.quantile([.1, .25, .5, .75, .9])
    return {"p10": q[.1], "p25": q[.25], "p50": q[.5], "p75": q[.75], "p90": q[.9],
            "up": (f > 0).mean() * 100, "price": px.iloc[-1],
            "ret12": (px.iloc[-1] / px.iloc[-253] - 1) * 100,
            "dd": (px.iloc[-1] / px.max() - 1) * 100, "years": len(px) / 252}


def draw(path: Path, out: Path):
    df = pd.read_csv(path, parse_dates=["date"])
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    mkt = ic.series(path).market
    rows = [(s, n, stats(px[s].dropna())) for s, n in WATCH]
    rows.append(("Market", "Liquid-stock index", stats(mkt)))
    fig, ax = plt.subplots(figsize=(11, 5.4))
    for i, (s, n, r) in enumerate(rows[::-1]):
        col = MUTED if s == "Market" else BLUE
        ax.plot([r["p10"], r["p90"]], [i, i], color=col, lw=2.2, alpha=0.35, solid_capstyle="round")
        ax.plot([r["p25"], r["p75"]], [i, i], color=col, lw=7, alpha=0.55, solid_capstyle="round")
        ax.plot([r["p50"]], [i], "o", color=ORANGE if s != "Market" else INK, ms=8, mec="white", mew=2, zorder=5)
        ax.text(r["p90"] + 4, i, f"+{r['p90']:.0f}%" if r["p90"] > 0 else f"{r['p90']:.0f}%", va="center", fontsize=9, color=INK)
        ax.text(r["p10"] - 4, i, f"{r['p10']:.0f}%", va="center", ha="right", fontsize=9, color=INK)
        ax.text(1.0, i, f"last 12m {r['ret12']:+.0f}%  |  {r['dd']:.0f}% below 10y high  |  higher 12m later in {r['up']:.0f}% of cases",
                transform=ax.get_yaxis_transform(), va="center", ha="right", fontsize=8.5, color=MUTED)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{s}\n{n}" if s != "Market" else "Market\nliquid index" for s, n, _ in rows[::-1]], color=INK, fontsize=9)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlim(-70, 270)
    ax.set_xlabel("Return over the next 12 months, from any past day (%)", color=MUTED)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)
    fig.suptitle("Four stocks to watch: what 12 months looked like after any past day", x=0.01, ha="left", fontsize=13, color=INK)
    fig.text(0.01, 0.01, "Orange dot = median. Thick bar = middle half of outcomes, thin = 80% (p10 to p90). Each stock uses only its own "
             "history (8 to 10 years). A record of the past, not a forecast or advice.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(out, dpi=130)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ic.ROOT / "data" / "psx_daily_adj.csv"))
    a = ap.parse_args()
    for s, n, r in draw(Path(a.data), ic.ROOT / "docs" / "watchlist_ranges.png"):
        print(f"{s:7s} price {r['price']:8.2f} p10 {r['p10']:6.0f} p25 {r['p25']:6.0f} med {r['p50']:6.0f} p75 {r['p75']:6.0f} p90 {r['p90']:6.0f}  up {r['up']:.0f}%  12m {r['ret12']:+.0f}  dd {r['dd']:.0f}  yrs {r['years']:.1f}")
