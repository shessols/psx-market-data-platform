# Market breadth and forward returns on the PSX

**Question:** when most liquid stocks are above their own 200-day average, were the following 12 months better?

**Method** (`backtest/breadth.py`): at each month end, breadth is the share of liquid stocks (volume of at least 100k and median daily value of at least Rs 5m) trading above their 200-day average. Each month is then matched with the equal-weight average 12-month return of those same stocks (single-stock returns capped at +500%).

| Breadth at month end | Months | Average next-12-month return |
|---|---|---|
| Below 40% | 47 | 6.5% |
| 40% to 60% | 15 | 10.0% |
| 60% and above | 41 | 31.8% |
| All months | 103 | 17.1% |

**Latest reading (11 Dec 2026):** 42.7%, the middle bucket.

## How far to trust it
- About ten years of data and only 103 monthly points. The 12-month windows overlap, so the months are not independent.
- Possible survivorship bias: stocks that were delisted may be missing from the data.
- No fees, tax or slippage are applied here. This measures the market's average, not a tradeable rule.
- A different liquidity definition used in an earlier pass gave smaller gaps (breadth of 60% and above: about +23% to +25% against +10.7% overall). The direction held, the size did not. Treat the size as unsettled.

## Reading
Breadth above 60% was followed by clearly better years than breadth below 40%. That is a lead to forward-test, not a rule to trade on.
