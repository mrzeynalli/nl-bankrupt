select
    source_table,
    indicator,
    industry_code,
    period_code,
    substr(period_code, 5, 2) as period_type,
    case substr(period_code, 5, 2)
        when 'MM' then make_date(cast(left(period_code, 4) as int), cast(right(period_code, 2) as int), 1)
        when 'KW' then make_date(cast(left(period_code, 4) as int), cast(right(period_code, 2) as int) * 3 - 2, 1)
        when 'JJ' then make_date(cast(left(period_code, 4) as int), 1, 1)
    end as period_start,
    status,
    value
from {{ source('cbs', 'economic_indicators') }}
