"""Unit tests for the daily insight generators (insights/daily_insight.py).

The insight is published on the README and the site every trading day, so its
numbers must be right and it must never stop with no insight when data exists.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "insights"))
import daily_insight as di  # noqa: E402


def frames(closes: dict, volumes: dict | None = None):
    """closes/volumes: {symbol: [values per day]} -> px, vol, med_vol, symbols."""
    days = pd.bdate_range("2026-01-01", periods=len(next(iter(closes.values()))))
    px = pd.DataFrame(closes, index=days, dtype=float)
    vol = pd.DataFrame(volumes or {s: [1_000_000] * len(days) for s in closes}, index=days, dtype=float)
    med_vol = vol.rolling(60, min_periods=1).median()
    return px, vol, med_vol, list(closes)


def test_volume_spike_names_the_biggest_spike_and_its_move():
    px, vol, med_vol, syms = frames(
        {"AAA": [10] * 9 + [11], "BBB": [20] * 10},
        {"AAA": [100] * 9 + [1_000], "BBB": [100] * 9 + [300]},
    )
    med_vol = pd.DataFrame({"AAA": [100.0] * 10, "BBB": [100.0] * 10}, index=px.index)
    headline, note = di.volume_spike(px, vol, med_vol, syms)
    assert headline == "AAA traded 10.0x its usual daily volume and moved +10.0%."
    assert "60-day median" in note


def test_volume_spike_needs_at_least_double_the_usual_volume():
    px, vol, med_vol, syms = frames({"AAA": [10] * 10}, {"AAA": [100] * 9 + [150]})
    med_vol = pd.DataFrame({"AAA": [100.0] * 10}, index=px.index)
    assert di.volume_spike(px, vol, med_vol, syms) is None


def test_weekly_mover_reports_both_extremes_over_5_days():
    px, vol, med_vol, syms = frames({
        "UP": [100, 100, 100, 100, 100, 100, 120],    # +20% vs 5 trading days earlier
        "DN": [100, 100, 100, 100, 100, 100, 90],     # -10%
        "FLAT": [100] * 7,
    })
    headline, note = di.weekly_mover(px, vol, med_vol, syms)
    assert headline == ("Over the last 5 trading days UP rose 20.0% and DN fell 10.0%, "
                        "the extremes among liquid stocks.")
    assert note == "The median liquid stock moved +0.0%."


def test_new_highs_counts_stocks_at_a_52_week_high():
    rising = list(np.linspace(10, 20, 200))
    falling = list(np.linspace(20, 10, 200))
    px, vol, med_vol, _ = frames({"HI": rising, "LO": falling})
    headline, note = di.new_highs(px, vol, med_vol, ["HI", "LO"])
    assert headline == "1 liquid stocks closed at a 52-week high: HI."
    assert note == "That is 50.0% of the 2 liquid stocks tracked."


def test_new_highs_is_skipped_when_there_are_none():
    px, vol, med_vol, syms = frames({"LO": list(np.linspace(20, 10, 200))})
    assert di.new_highs(px, vol, med_vol, syms) is None


def test_pick_falls_through_to_the_next_generator(monkeypatch):
    calls = []

    def empty(*args):
        calls.append("empty")
        return None

    def found(*args):
        calls.append("found")
        return ("headline", "note")

    monkeypatch.setattr(di, "GENERATORS", [empty, found])
    day = pd.Timestamp("2026-12-24")  # ordinal is even, so rotation starts at index 0
    assert day.toordinal() % 2 == 0
    assert di.pick(None, None, None, None, day) == ("headline", "note")
    assert calls == ["empty", "found"]


def test_pick_rotates_by_date(monkeypatch):
    monkeypatch.setattr(di, "GENERATORS", [lambda *a: ("first", ""), lambda *a: ("second", "")])
    day = pd.Timestamp("2026-12-24")
    assert di.pick(None, None, None, None, day)[0] == "first"
    assert di.pick(None, None, None, None, day + pd.Timedelta(days=1))[0] == "second"


def test_pick_stops_when_no_generator_has_a_fact(monkeypatch):
    monkeypatch.setattr(di, "GENERATORS", [lambda *a: None])
    with pytest.raises(SystemExit):
        di.pick(None, None, None, None, pd.Timestamp("2026-12-24"))
