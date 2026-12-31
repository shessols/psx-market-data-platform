"""Unit tests for the growth-signal research helpers (backtest/growth_signals.py).

These numbers go into docs/growth_signals.md, so fees, turnover and the summary
statistics must be computed the way the write-up says.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backtest"))
import growth_signals as gs  # noqa: E402


def monthly(n_stocks=40, n_months=16, growth=None):
    """Month-end closes: stock k grows by growth[k] a month (default 1% for all)."""
    idx = pd.date_range("2024-01-31", periods=n_months, freq="ME")
    growth = growth if growth is not None else [0.01] * n_stocks
    cols = [f"S{k:02d}" for k in range(n_stocks)]
    data = {c: 100 * (1 + g) ** np.arange(n_months) for c, g in zip(cols, growth, strict=True)}
    return pd.DataFrame(data, index=idx)


def test_cagr_of_10_percent_in_one_year():
    r = pd.Series([0.10], index=[pd.Timestamp("2025-01-01")])
    r = pd.concat([pd.Series([0.0], index=[pd.Timestamp("2024-01-01")]), r])
    assert gs.cagr(r) == pytest.approx(10.0, abs=0.1)


def test_drawdown_is_worst_fall_from_a_peak():
    r = pd.Series([0.10, -0.50, 0.20], index=pd.date_range("2025-01-31", periods=3, freq="ME"))
    assert gs.dd(r) == -50.0


def test_run_charges_fees_only_on_turnover():
    m = monthly()
    liquid = pd.DataFrame(True, index=m.index, columns=m.columns)
    score = pd.DataFrame(np.tile(np.arange(40.0), (len(m), 1)), index=m.index, columns=m.columns)
    rets, market = gs.run(m, liquid, score)
    # months 13..14 are traded, each scored on month i and returned over month i+1
    assert list(rets.index) == list(m.index[14:16])
    assert market.round(6).eq(0.01).all()
    # first pick: full turnover, buy + sell fees; second: same 10 stocks, no fees
    assert rets.iloc[0] == pytest.approx(0.01 - 2 * gs.FEE)
    assert rets.iloc[1] == pytest.approx(0.01)


def test_run_picks_the_top_scored_stocks():
    growth = [0.0] * 30 + [0.05] * 10  # the 10 highest-scored stocks grow 5% a month
    m = monthly(growth=growth)
    liquid = pd.DataFrame(True, index=m.index, columns=m.columns)
    score = pd.DataFrame(np.tile(np.arange(40.0), (len(m), 1)), index=m.index, columns=m.columns)
    rets, market = gs.run(m, liquid, score, extra=0.0)
    assert rets.iloc[-1] == pytest.approx(0.05)
    assert market.iloc[-1] == pytest.approx(0.05 * 10 / 40)


def test_run_skips_months_with_fewer_than_30_eligible_stocks():
    m = monthly(n_stocks=25)
    liquid = pd.DataFrame(True, index=m.index, columns=m.columns)
    score = pd.DataFrame(1.0, index=m.index, columns=m.columns)
    rets, market = gs.run(m, liquid, score)
    assert rets.empty and market.empty
