select
    industry_code,
    industry_name,
    sort_order,
    case
        when industry_code = 'T001081' then 'total'
        when regexp_matches(industry_name, '^[A-Z] ') then 'sector'
        when regexp_matches(industry_name, '^[0-9]{2} ') then 'branch'
        when regexp_matches(industry_name, '^[0-9]{3,} ') then 'sub_branch'
        else 'unknown'
    end as industry_level
from {{ source('cbs', 'industries') }}
