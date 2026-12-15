"""Twelve-month range of outcomes for the market and five holdings, drawn forward to the end of 2027.

For each stock: take every past day in its own history, see what the next 1 to 12 months did, and apply the
10th, 25th, 50th, 75th and 90th percentiles to today's price. Meezan Islamic Fund has no daily history here, so
its range borrows the market's, anchored on its published NAV (160.16 on 11 Dec 2026) and published returns.

    python insights/projection_all.py --data data/psx_daily_adj.csv  ->  docs/projections_all.png
A record of past ranges, not a forecast or advice.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import insight_chart as ic
from projection_chart import cone

BLUE, ORANGE, INK, MUTED, GRID = ic.BLUE, ic.ORANGE, ic.INK, ic.MUTED, ic.GRID
FUND_NAV, FUND_1Y, FUND_3Y = 160.16, -2.70, 119.66   # finhisaab.com (MUFAP NAV), 11 Dec 2026
PANELS = [("Market", "Liquid-stock index"), ("PSX", "Pakistan Stock Exchange"), ("POL", "Pakistan Oilfields"),
          ("ENGROH", "Engro Holdings"), ("FCEPL", "Frieslandcampina Engro"), ("MIF", "Meezan Islamic Fund (NAV)")]


def panel(ax, hist, c, last, title, fund_points=None):
    fut = [last + pd.offsets.BDay(int(h)) for h in c.index]
    now = pd.DataFrame({"x": [last] + fut, **{k: [c.attrs["now"]] + list(c[k]) for k in c.columns}}).set_index("x")
    if hist is not None:
        h = hist.loc[last - pd.Timedelta(days=3 * 365):]
        ax.plot(h.index, h, color=BLUE, lw=1.5)
    if fund_points is not None:
        for (x, y), lab in zip(fund_points, ("3 years ago", "1 year ago", "")):
            ax.plot([x], [y], "o", color=BLUE, ms=6, mec="white")
            if lab:
                ax.annotate(f"{lab}: {y:.0f}", (x, y), xytext=(6, 8), textcoords="offset points", fontsize=8, color=INK)
    ax.fill_between(now.index, now.p10, now.p90, color=BLUE, alpha=0.12, lw=0)
    ax.fill_between(now.index, now.p25, now.p75, color=BLUE, alpha=0.25, lw=0)
    ax.plot(now.index, now.p50, color=BLUE, lw=1.3, ls=(0, (4, 3)))
    ax.plot([last], [c.attrs["now"]], "o", color=ORANGE, ms=7, mec="white", mew=1.8, zorder=5)
    end, base = now.index[-1], c.attrs["now"]
    for k, lab in (("p90", "strong"), ("p50", "typical"), ("p10", "weak")):
        v = now[k].iloc[-1]
        ax.annotate(f"{lab} {v:,.0f} ({v / base * 100 - 100:+.0f}%)", (end, v), xytext=(5, 0), textcoords="offset points",
                    fontsize=8, color=INK, va="center")
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    ax.set_xlim(last - pd.Timedelta(days=3 * 365), end + pd.Timedelta(days=300))
    ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in (2024, 2025, 2026, 2027, 2028)])
    ax.set_xticklabels(["2024", "2025", "2026", "2027", "2028"])
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=MUTED, length=0, labelsize=8)


def draw(path: Path, out: Path):
    df = pd.read_csv(path, parse_dates=["date"])
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    mkt = ic.series(path).market
    last = mkt.index[-1]
    mcone = cone(mkt)
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.2))
    summary = []
    for ax, (k, name) in zip(axs.flat, PANELS):
        if k == "MIF":
            c = (mcone / mkt.iloc[-1] * FUND_NAV); c.attrs["now"] = FUND_NAV
            pts = [(last - pd.Timedelta(days=3 * 365), FUND_NAV / (1 + FUND_3Y / 100)),
                   (last - pd.Timedelta(days=365), FUND_NAV / (1 + FUND_1Y / 100)), (last, FUND_NAV)]
            panel(ax, None, c, last, name + ": range borrowed from the market", fund_points=pts)
        else:
            s = mkt if k == "Market" else px[k].dropna()
            c = cone(s); c.attrs["now"] = s.iloc[-1]
            panel(ax, s, c, last, f"{k}  {name}")
        summary.append((k, c.attrs["now"], c.p10.iloc[-1], c.p50.iloc[-1], c.p90.iloc[-1]))
    fig.suptitle("12-month ranges from past history, drawn to the end of 2027", x=0.01, ha="left", fontsize=14, color=INK)
    fig.text(0.01, 0.005, "Dashed = typical (median) outcome; darker band = middle half; lighter = 80%. Each stock uses only its own 8-10 years "
             "of price history (no dividends). Meezan Islamic Fund: published NAV and returns (finhisaab.com, from MUFAP, 11 Dec 2026), "
             "dots derived from its published 1-year and 3-year returns (no daily history), range borrowed from the market. A record of past ranges, not a forecast or advice.",
             color=MUTED, fontsize=7.6, wrap=True)
    fig.tight_layout(rect=(0, 0.035, 1, 0.95))
    fig.savefig(out, dpi=120)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ic.ROOT / "data" / "psx_daily_adj.csv"))
    a = ap.parse_args()
    for k, now, p10, p50, p90 in draw(Path(a.data), ic.ROOT / "docs" / "projections_all.png"):
        print(f"{k:7s} now {now:8.2f}  weak {p10:8.2f} ({p10/now*100-100:+.0f}%)  typical {p50:8.2f} ({p50/now*100-100:+.0f}%)  strong {p90:8.2f} ({p90/now*100-100:+.0f}%)")
