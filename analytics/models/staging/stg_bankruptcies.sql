select
    period_code,
    cast(left(period_code, 4) as int) as year,
    substr(period_code, 5, 2) as period_type,
    cast(right(period_code, 2) as int) as period_number,
    status,
    industry_code,
    industry_name,
    sort_order,
    entity_type_code,
    entity_type_name,
    bankruptcies
from {{ source('cbs', 'observations') }}
left join {{ source('cbs', 'entity_types') }} using (entity_type_code)
left join {{ source('cbs', 'industries') }} using (industry_code)
left join {{ source('cbs', 'periods') }} using (period_code)