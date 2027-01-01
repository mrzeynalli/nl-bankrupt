select
    year,
    status,
    industry_code,
    industry_name,
    entity_type_code,
    entity_type_name,
    bankruptcies
from {{ ref('stg_bankruptcies') }}
where period_type = 'JJ'