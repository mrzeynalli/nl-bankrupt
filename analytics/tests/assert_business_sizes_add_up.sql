select
    month,
    industry_code,
    businesses,
    size_1 + size_2_to_9 + size_10_to_49 + size_50_or_more as size_total
from {{ ref('dashboard_monthly_bankruptcies') }}
where businesses is not null
    and (size_total is null or abs(size_total - businesses) > 25)
