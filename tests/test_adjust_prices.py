"""Unit tests for split/bonus back-adjustment (ingest/adjust_prices.py).

The adjusted prices feed the daily insight, the charts and the backtests, so a
wrong factor here would quietly skew every result downstream.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
import adjust_prices as ap  # noqa: E402


def prices(symbol: str, closes: list[float], volume: int = 1_000) -> pd.DataFrame:
    days = pd.bdate_range("2026-01-05", periods=len(closes))
    return pd.DataFrame({
        "symbol": symbol, "date": days, "open": closes, "high": closes,
        "low": closes, "close": closes, "volume": volume,
    })


def test_moves_inside_the_daily_limit_are_left_alone():
    df = prices("AAA", [100, 110, 99.5, 109])  # +10%, -9.5%, +9.5%
    adj, events = ap.adjust(df)
    assert events.empty
    assert adj["close"].tolist() == [100, 110, 99.5, 109]


def test_five_for_one_split_scales_earlier_prices_and_volume():
    df = prices("AAA", [100, 102, 20.4, 21], volume=1_000)
    adj, events = ap.adjust(df)
    assert events["ratio"].tolist() == [pytest.approx(0.2)]
    # before the split: prices x0.2, volume /0.2 ; from the split day on: unchanged
    assert adj["close"].tolist() == pytest.approx([20, 20.4, 20.4, 21])
    assert adj["volume"].tolist() == [5_000, 5_000, 1_000, 1_000]
    # after adjustment the split day is a flat day, not an 80% crash
    assert adj["close"].pct_change().iloc[2] == pytest.approx(0)


def test_rs_1_limit_applies_to_cheap_stocks():
    # Rs 4 -> Rs 4.9 is +22% but within the Rs 1 cap, so it is real trading
    adj, events = ap.adjust(prices("PENNY", [4.0, 4.9]))
    assert events.empty
    # Rs 4 -> Rs 2 is beyond the Rs 1 cap: a corporate action
    _, events = ap.adjust(prices("PENNY", [4.0, 2.0]))
    assert len(events) == 1


def test_two_actions_compound_for_the_oldest_rows():
    df = prices("AAA", [100, 50, 25])  # two 2-for-1 splits
    adj, events = ap.adjust(df)
    assert len(events) == 2
    assert adj["close"].tolist() == pytest.approx([25, 25, 25])


def test_one_stock_split_does_not_touch_another():
    df = pd.concat([prices("AAA", [100, 20]), prices("BBB", [50, 52])])
    adj, events = ap.adjust(df)
    assert events["symbol"].tolist() == ["AAA"]
    assert adj.loc[adj["symbol"] == "BBB", "close"].tolist() == [50, 52]


def test_input_order_does_not_matter():
    df = prices("AAA", [100, 102, 20.4, 21])
    shuffled = df.sample(frac=1, random_state=1)
    pd.testing.assert_frame_equal(ap.adjust(shuffled)[0], ap.adjust(df)[0])
