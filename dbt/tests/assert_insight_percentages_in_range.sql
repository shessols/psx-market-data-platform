-- Fails (returns rows) if a share is outside 0-100 or highs exceed the liquid universe.
select trade_date
from {{ ref('mart_daily_insight') }}
where pct_above_200d not between 0 and 100
   or pct_new_highs not between 0 and 100
   or new_52w_highs > liquid_stocks
