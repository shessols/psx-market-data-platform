-- One row per trading day: the numbers behind the daily insight on the README.
-- Liquid = average volume of at least min_volume and average daily value of at least Rs 5m
-- over the previous 60 days (an average here, a median in the Python version, so small differences are expected).
with w as (
    select
        symbol, trade_date, close_price, volume,
        avg(close_price)  over (partition by symbol order by trade_date rows between 199 preceding and current row) as sma_200,
        count(close_price) over (partition by symbol order by trade_date rows between 199 preceding and current row) as n_200,
        max(close_price)  over (partition by symbol order by trade_date rows between 251 preceding and current row) as high_252,
        count(close_price) over (partition by symbol order by trade_date rows between 251 preceding and current row) as n_252,
        avg(volume)       over (partition by symbol order by trade_date rows between 60 preceding and 1 preceding)   as avg_vol_60,
        avg(close_price * volume) over (partition by symbol order by trade_date rows between 60 preceding and 1 preceding) as avg_value_60
    from {{ ref('stg_prices') }}
    where close_price >= {{ var('min_price') }}
),
liquid as (
    select *,
        volume / nullif(avg_vol_60, 0)                  as volume_ratio,
        close_price > sma_200                           as above_200d,
        close_price >= high_252 * 0.999                 as at_52w_high
    from w
    where n_200 >= 150 and n_252 >= 150
      and avg_vol_60 >= {{ var('min_volume') }}
      and avg_value_60 >= 5000000
),
daily as (
    select
        trade_date,
        count(*)                                                as liquid_stocks,
        round(100.0 * avg(case when above_200d then 1.0 else 0.0 end), 1)  as pct_above_200d,
        sum(case when at_52w_high then 1 else 0 end)            as new_52w_highs,
        round(100.0 * avg(case when at_52w_high then 1.0 else 0.0 end), 1) as pct_new_highs
    from liquid
    group by 1
),
spike as (
    select trade_date, symbol as top_volume_symbol, round(volume_ratio, 1) as top_volume_ratio
    from liquid
    qualify row_number() over (partition by trade_date order by volume_ratio desc nulls last) = 1
)
select d.*, s.top_volume_symbol, s.top_volume_ratio
from daily d
left join spike s using (trade_date)
where d.liquid_stocks >= 30
