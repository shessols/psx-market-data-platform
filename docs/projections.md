# One-year view from ten years of PSX history

**This is a range of what has happened, not a forecast and not advice.** It takes every past day since 2016-2018, looks at what the next 12 months did, and applies that to today's level. The data holds only about 8 independent 12-month periods and two full bear cycles, so the ranges are wide and the signal is weak.

Data: split and bonus adjusted daily PSX prices, 679 symbols. Market = equal-weight index of liquid stocks (at least 100k shares and Rs 5m traded per day). Updated 15 Dec 2026, prices to 11 Dec 2026.

## The projections to the end of 2027

![12-month ranges for the market, PSX, POL, ENGROH, FCEPL and Meezan Islamic Fund](projections_all.png)

Level 12 months from 11 Dec 2026, based on what the 12 months after any past day looked like:

| | Today | Weak year (1 in 10) | Typical | Strong year (1 in 10) |
|---|---|---|---|---|
| Market (liquid-stock index) | 137 | 93 (-32%) | 149 (+9%) | 227 (+66%) |
| PSX (exchange) | 42 | 24 (-43%) | 44 (+4%) | 92 (+119%) |
| POL | 667 | 557 (-17%) | 755 (+13%) | 971 (+46%) |
| ENGROH | 303 | 244 (-19%) | 326 (+8%) | 488 (+61%) |
| FCEPL | 157 | 97 (-39%) | 161 (+2%) | 226 (+44%) |
| Meezan Islamic Fund (NAV) | 160 | 109 (-32%) | 175 (+9%) | 266 (+66%) |

**Meezan Islamic Fund:** only its published NAV (160.16 on 11 Dec 2026) and returns are available (-2.7% over 1 year, +119.7% over 3 years, +158.0% over 10 years, about 9.9% a year; source finhisaab.com, from MUFAP). With no daily history, its range borrows the market's, so read it as the market's range applied to the fund, not the fund's own record.

## 1. The market, next 12 months

![Range of outcomes for the liquid-stock index](projection_scenarios.png)

| Over the next | Weak year (1 in 10) | Typical | Strong year (1 in 10) |
|---|---|---|---|
| 3 months | -17% | +1% | +26% |
| 6 months | -21% | +4% | +37% |
| 12 months | -32% | +9% | +66% |

The index is about 21% below its January 2026 peak. The two big bear cycles since 2018 (-59% and -49%) each took 38 to 39 months from peak to full recovery.

**Why no sharper call:** matching today's conditions to similar past days gave contradictory answers (breadth like today's: median -22% next year; a 15-30% drop from peak: median -2%; both together: +60% but only one episode). None of these is a signal. History does not say whether 2027 is a strong or weak year. In calendar terms, the four years that ended down (2018, 2019, 2021, 2022) were followed by a strong year twice and a weak year twice. See [market breadth](market_breadth.md) for the one lead that held up in direction.

## 2. Four stocks against their own history (bar view)

![12-month ranges for PSX, POL, ENGROH and FCEPL](watchlist_ranges.png)

Each stock uses only its own 8 to 10 years. Bars show the weak, typical and strong 12-month outcomes after any past day.

## 3. Ten years side by side

![Ten-year price and yearly gain, with Meezan Islamic Fund](ten_year_view.png)

| | Average yearly gain | Now vs 10-year high | Worst fall |
|---|---|---|---|
| POL | 12.8% | -2% | -57% |
| ENGROH | 11.5% | -2% | -50% |
| Meezan Islamic Fund (NAV) | 9.9% | n/a | n/a |
| Market (liquid stocks) | 6.9% | -21% | -59% |
| PSX (exchange) | 5.0% | -26% | -75% |
| FCEPL | 0.7% | -24% | -79% |

Stock figures are price only, with no dividends. The Meezan Islamic Fund figure is a published 10-year NAV return (finhisaab.com, from MUFAP data, to 11 Dec 2026), not computed here, so the two are not like for like.

## How this is built
`insights/projection_chart.py`, `insights/watchlist_chart.py` and `insights/ten_year_chart.py`, from `data/psx_daily_adj.csv`. Overlapping 12-month windows, no fees or tax, and possible survivorship bias all apply.
