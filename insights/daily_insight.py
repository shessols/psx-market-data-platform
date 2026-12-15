"""One concrete, data-backed insight per update.

Picks one of four facts from the latest adjusted prices, rotating by date so the page
does not repeat itself, and writes it to:
  docs/latest_insight.md      the current insight
  docs/insights_log.md        one line per day, newest first
  README.md                   the block between the INSIGHT markers

Facts only, with the date and the numbers. Never a buy or sell call.

    python insights/daily_insight.py --data data/psx_daily_adj.csv
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
S = yaml.safe_load((ROOT / "config.yaml").read_text())["strategy"]
MIN_VALUE = 5e6  # median daily traded value, Rs
START, END = "<!-- INSIGHT:START -->", "<!-- INSIGHT:END -->"


def load(path: Path):
    df = pd.read_csv(path, parse_dates=["date"])
    df = df[df["close"] >= S["min_price"]]
    px = df.pivot(index="date", columns="symbol", values="close").sort_index()
    vol = df.pivot(index="date", columns="symbol", values="volume").sort_index()
    med_vol = vol.rolling(60, min_periods=20).median()
    liquid = (med_vol >= S["min_volume"]) & ((px * vol).rolling(60, min_periods=20).median() >= MIN_VALUE)
    return px, vol, med_vol, liquid


def at(px, vol, med_vol, liquid, day, window=320):
    """Everything the generators need as it stood on `day`, so history can be replayed."""
    px, vol, med_vol, liq = (f.loc[:day].tail(window) for f in (px, vol, med_vol, liquid))
    return px, vol, med_vol, liq.iloc[-1][lambda x: x].index


def breadth(px, vol, med_vol, syms):
    ma = px[syms].rolling(200, min_periods=150).mean()
    ok = ma.iloc[-1].notna()
    share = (px[syms].iloc[-1][ok] > ma.iloc[-1][ok]).mean() * 100
    return (f"{share:.0f}% of the {int(ok.sum())} most liquid PSX stocks are above their 200-day average.",
            "Breadth, not the index level, is what separated strong from weak years in our 2016-2026 data: "
            "months above 60% averaged a 31.8% next-year return, months below 40% averaged 6.5% "
            "(see docs/market_breadth.md).")


def new_highs(px, vol, med_vol, syms):
    p = px[syms]
    hi = p.iloc[-1] >= p.rolling(252, min_periods=150).max().iloc[-1] * 0.999
    names = list(hi[hi].index)
    if not names:
        return None
    return (f"{len(names)} liquid stocks closed at a 52-week high: {', '.join(names[:8])}"
            f"{' and more' if len(names) > 8 else ''}.",
            f"That is {len(names) / len(syms) * 100:.1f}% of the {len(syms)} liquid stocks tracked.")


def volume_spike(px, vol, med_vol, syms):
    ratio = (vol[syms].iloc[-1] / med_vol[syms].iloc[-1]).dropna().sort_values(ascending=False)
    if ratio.empty or ratio.iloc[0] < 2:
        return None
    s = ratio.index[0]
    chg = px[s].iloc[-1] / px[s].iloc[-2] - 1
    return (f"{s} traded {ratio.iloc[0]:.1f}x its usual daily volume and moved {chg * 100:+.1f}%.",
            "Usual volume is the 60-day median. A volume spike shows interest, not direction.")


def weekly_mover(px, vol, med_vol, syms):
    r = (px[syms].iloc[-1] / px[syms].iloc[-6] - 1).dropna().sort_values()
    if r.empty:
        return None
    return (f"Over the last 5 trading days {r.index[-1]} rose {r.iloc[-1] * 100:.1f}% and "
            f"{r.index[0]} fell {abs(r.iloc[0]) * 100:.1f}%, the extremes among liquid stocks.",
            f"The median liquid stock moved {r.median() * 100:+.1f}%.")


GENERATORS = [breadth, new_highs, volume_spike, weekly_mover]


def pick(px, vol, med_vol, syms, day):
    start = day.toordinal() % len(GENERATORS)
    for k in range(len(GENERATORS)):
        res = GENERATORS[(start + k) % len(GENERATORS)](px, vol, med_vol, syms)
        if res:
            return res
    raise SystemExit("no insight available")


def backfill(px, vol, med_vol, liquid, since="2018-01-01"):
    """Replay the insight for every month end since `since`, using only data up to that day."""
    days = px.loc[since:].groupby(px.loc[since:].index.to_period("M")).tail(1).index
    out = []
    for day in days:
        args = at(px, vol, med_vol, liquid, day)
        try:
            out.append((day, *pick(*args, day)))
        except SystemExit:
            continue
    return out


def write_history(rows):
    log = ROOT / "docs" / "insights_log.md"
    lines = [f"- **{d.date().isoformat()}** {h}" for d, h, _ in sorted(rows, key=lambda r: r[0], reverse=True)]
    log.write_text("# Insight log\n\nNewest first. Month-end entries before the daily series began were "
                   "replayed from the data as it stood on each date.\n\n" + "\n".join(lines) + "\n")


def write(day, headline, note):
    d = day.strftime("%d %b %Y")
    block = f"**Insight, {d}:** {headline}\n\n{note}"
    (ROOT / "docs" / "latest_insight.md").write_text(
        f"# Latest insight\n\n{block}\n\n_Facts from adjusted PSX prices, not advice. Updated with each data run._\n")
    log = ROOT / "docs" / "insights_log.md"
    line = f"- **{day.date().isoformat()}** {headline}\n"
    if log.exists():
        head, _, body = log.read_text().partition("\n\n- ")
        body = "- " + body
        if not body.startswith(f"- **{day.date().isoformat()}**"):
            log.write_text(head + "\n\n" + line + body)
    else:
        log.write_text("# Insight log\n\nNewest first.\n\n" + line)
    readme = ROOT / "README.md"
    txt = readme.read_text()
    new = (f"{START}\n> 💡 {block.replace(chr(10) + chr(10), ' ')}\n>\n"
           f"> [Every insight since 2018](docs/insights_log.md) · [One-year view from ten years of history](docs/projections.md)\n\n"
           f"![Market, breadth and new highs since 2018](docs/insights_overview.png)\n{END}")
    if START in txt:
        txt = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: new, txt, flags=re.S)
    else:
        txt = txt.replace("\n```mermaid", f"\n{new}\n\n```mermaid", 1)
    readme.write_text(txt)
    return block


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "psx_daily_adj.csv"))
    ap.add_argument("--backfill", action="store_true", help="replay month-end insights since 2018")
    a = ap.parse_args()
    px, vol, med_vol, liquid = load(Path(a.data))
    if a.backfill:
        write_history(backfill(px, vol, med_vol, liquid))
    day = px.index[-1]
    args = at(px, vol, med_vol, liquid, day)
    print(write(day, *pick(*args, day)))
