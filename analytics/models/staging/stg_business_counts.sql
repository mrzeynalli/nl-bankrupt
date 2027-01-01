select
    period_code,
    cast(left(period_code, 4) as int) as year,
    cast(right(period_code, 2) as int) as quarter,
    make_date(year, quarter * 3 - 2, 1) as quarter_start,
    status,
    industry_code,
    industry_name,
    measure_code,
    measure_name,
    businesses
from {{ source('cbs', 'business_counts') }}
left join {{ source('cbs', 'business_industries') }} using (industry_code)
left join {{ source('cbs', 'business_measures') }} using (measure_code)
left join {{ source('cbs', 'business_periods') }} using (period_code)