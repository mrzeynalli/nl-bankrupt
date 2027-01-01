select
    month,
    industry_code,
    count(*) as row_count
from {{ ref('dashboard_monthly_bankruptcies') }}
group by all
having count(*) > 1
