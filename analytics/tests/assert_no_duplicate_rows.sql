select
    period_code,
    industry_code,
    entity_type_code,
    count(*) as row_count
from {{ ref('stg_bankruptcies') }}
group by all
having count(*) > 1