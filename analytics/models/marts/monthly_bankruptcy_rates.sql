select
    b.month,
    b.industry_code,
    b.industry_name,
    b.status as bankruptcy_status,
    c.status as business_status,
    b.bankruptcies,
    c.businesses,
    round(10000.0 * b.bankruptcies / nullif(c.businesses, 0), 2) as bankruptcies_per_10000
from {{ ref('monthly_bankruptcies') }} as b
inner join {{ ref('quarterly_business_counts') }} as c
    on b.industry_code = c.industry_code
    and date_trunc('quarter', b.month) = c.quarter_start
where b.entity_type_code = 'A047596'