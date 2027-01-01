select
    month,
    industry_code,
    company_bankruptcies,
    sole_proprietor_bankruptcies,
    total_bankruptcies
from {{ ref('dashboard_monthly_bankruptcies') }}
where company_bankruptcies + sole_proprietor_bankruptcies <> total_bankruptcies
