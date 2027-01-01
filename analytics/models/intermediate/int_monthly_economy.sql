with indicators as (
    select
        period_start as month,
        max(value) filter (where indicator = 'unemployment_rate') as unemployment_rate,
        max(value) filter (where indicator = 'consumer_confidence') as consumer_confidence,
        max(value) filter (where indicator = 'inflation') as inflation
    from {{ ref('stg_economic_indicators') }}
    where period_type = 'MM' and industry_code = 'T001081'
    group by period_start
),

rates as (
    select
        month,
        max(rate) filter (where rate_name = 'euribor_3_months') as euribor_3_months,
        max(rate) filter (where rate_name = 'business_loan_rate') as business_loan_rate
    from {{ ref('stg_interest_rates') }}
    group by month
),

combined as (
    select *
    from indicators
    full join rates using (month)
)

select
    now.month,
    now.unemployment_rate,
    now.unemployment_rate - year_ago.unemployment_rate as unemployment_rate_change,
    now.consumer_confidence,
    now.consumer_confidence - year_ago.consumer_confidence as consumer_confidence_change,
    now.inflation,
    now.euribor_3_months,
    now.euribor_3_months - year_ago.euribor_3_months as euribor_3_months_change,
    now.business_loan_rate,
    now.business_loan_rate - year_ago.business_loan_rate as business_loan_rate_change
from combined as now
left join combined as year_ago on year_ago.month = now.month - interval 12 month
