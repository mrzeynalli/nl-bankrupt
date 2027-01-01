select
    month,
    industry_code,
    count(*) as row_count
from {{ ref('monthly_bankruptcy_rates') }}
group by all
having count(*) > 1