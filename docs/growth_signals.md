# Growth signals: what picked PSX stocks that beat the market?

Data: split/bonus adjusted daily prices, Nov 2016 to 30 Nov 2026. Monthly equal-weight top 10,
liquid stocks only, brokerage fees included. Reproduce with `python backtest/growth_signals.py`.
Strict column = daily traded value of at least Rs 5m, so the picks are actually buyable.

| Signal | Per year (strict) | Market | 2018-22 vs market | 2023-26 vs market | With +1% slippage | Worst drop |
|---|---|---|---|---|---|---|
| Near 52-week high | 20.5% | 10.7% | 9.8% vs -4.8% | 36.4% vs 34.7% | 5.1% | -46.6% |
| Low volatility | 13.2% | 11.9% | -3.9% vs -4.5% | 40.2% vs 37.5% | 8.3% | -33.0% |
| Volume surge | 14.3% | 13.6% | 1.7% vs 1.6% | 35.5% vs 33.6% | -1.1% | -47.4% |
| 12-1 month momentum | 10.1% | 10.4% | 1.1% vs -4.8% | 23.0% vs 33.9% | 1.8% | -48.5% |
| 6-1 month momentum | 8.7% | 11.5% | -2.6% vs -4.8% | 25.4% vs 37.0% | -1.7% | -54.1% |

## Result

- Classic momentum (buy last year's winners) does not work in PSX. It lags the market in the recent half.
- Only "near 52-week high" beat the market in both halves and at both liquidity levels. The
  early-half gap is large, the recent-half gap is small.
- That edge does not survive realistic trading friction: with 1% extra slippage per side it falls
  to about 5%/yr, below the market's 10.7%. Drawdowns of about -47% make it hard to hold.
- Low volatility roughly matches the market with a shallower drop (-33%) and holds up best when
  costs rise.

Treat near-52-week-high as a research lead to paper trade, not a trading rule. Research, not investment advice.
