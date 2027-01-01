with turnover as (
    select
        industry_code,
        period_type,
        period_start,
        value as turnover_yearly_change
    from {{ ref('stg_economic_indicators') }}
    where indicator = 'turnover_yearly_change'
        and (
            (source_table in ('85806NED', '85809NED') and period_type = 'MM')
            or (source_table = '85828NED' and period_type = 'KW')
        )
),

trade_branches as (
    select
        turnover.period_type,
        turnover.period_start,
        sum(turnover.turnover_yearly_change * counts.businesses) / sum(counts.businesses) as turnover_yearly_change
    from turnover
    inner join {{ ref('quarterly_business_counts') }} as counts
        on turnover.industry_code = counts.industry_code
        and turnover.period_start = counts.quarter_start
    where turnover.industry_code in ('354300', '356900', '371600')
    group by turnover.period_type, turnover.period_start
    having count(*) = 3
),

combined as (
    select turnover.*
    from turnover
    inner join {{ ref('dim_industries') }} as industries using (industry_code)
    where industries.industry_level = 'sector' and industry_code <> '354200'

    union all

    select
        '354200' as industry_code,
        *
    from trade_branches
)

select
    industry_code,
    period_type,
    period_start,
    cast(period_start + case period_type when 'MM' then interval 3 month else interval 5 month end as date) as usable_from,
    turnover_yearly_change
from combined
