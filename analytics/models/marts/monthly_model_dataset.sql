with actuals as (
    select
        month,
        industry_code,
        bankruptcies,
        status <> 'Definitief' as is_provisional
    from {{ ref('monthly_bankruptcies') }}
    where entity_type_code = 'A047596'
),

months as (
    select cast(unnest(generate_series(min(month), max(month) + interval 1 month, interval 1 month)) as date) as month
    from actuals
),

history as (
    select
        months.month,
        industries.industry_code,
        industries.industry_name_en as industry_name,
        industries.sort_order,
        actuals.bankruptcies,
        actuals.is_provisional,
        lag(actuals.bankruptcies, 1) over by_month as bankruptcies_lag_1,
        lag(actuals.bankruptcies, 2) over by_month as bankruptcies_lag_2,
        lag(actuals.bankruptcies, 3) over by_month as bankruptcies_lag_3,
        lag(actuals.bankruptcies, 12) over by_month as bankruptcies_lag_12,
        avg(actuals.bankruptcies) over (by_month rows between 3 preceding and 1 preceding) as bankruptcies_avg_3,
        avg(actuals.bankruptcies) over (by_month rows between 12 preceding and 1 preceding) as bankruptcies_avg_12
    from months
    cross join {{ ref('dim_industries') }} as industries
    left join actuals
        on months.month = actuals.month
        and industries.industry_code = actuals.industry_code
    where industries.industry_level = 'sector'
    window by_month as (partition by industries.industry_code order by months.month)
),

totals as (
    select
        month,
        sum(bankruptcies_avg_3) as all_industries_avg_3,
        sum(bankruptcies_avg_12) as all_industries_avg_12
    from history
    group by month
),

covid as (
    select
        months.month,
        cast(coalesce(bool_or(phases.phase = 'support'), false) as int) as covid_support,
        cast(coalesce(bool_or(phases.phase = 'tax_repayment'), false) as int) as covid_tax_repayment
    from months
    left join {{ ref('covid_phases') }} as phases
        on months.month between phases.start_month and phases.end_month
    group by months.month
)

select
    history.month,
    history.industry_code,
    history.industry_name,
    history.bankruptcies,
    history.is_provisional,
    history.bankruptcies_lag_1,
    history.bankruptcies_lag_2,
    history.bankruptcies_lag_3,
    history.bankruptcies_lag_12,
    round(history.bankruptcies_avg_3, 2) as bankruptcies_avg_3,
    round(history.bankruptcies_avg_12, 2) as bankruptcies_avg_12,
    round(totals.all_industries_avg_3, 2) as all_industries_avg_3,
    round(totals.all_industries_avg_12, 2) as all_industries_avg_12,
    counts.businesses,
    month(history.month) as month_number,
    (day(last_day(history.month)) - 1 - (9 - dayofweek(history.month)) % 7) // 7 + 1 as tuesdays,
    covid.covid_support,
    covid.covid_tax_repayment,
    round(turnover.turnover_yearly_change, 2) as turnover_yearly_change,
    two_months_ago.unemployment_rate,
    round(two_months_ago.unemployment_rate_change, 2) as unemployment_rate_change,
    last_month.consumer_confidence,
    last_month.consumer_confidence_change,
    last_month.inflation,
    round(last_month.euribor_3_months, 2) as euribor_3_months,
    round(last_month.euribor_3_months_change, 2) as euribor_3_months_change,
    two_months_ago.business_loan_rate,
    round(two_months_ago.business_loan_rate_change, 2) as business_loan_rate_change
from history
inner join totals using (month)
inner join covid using (month)
left join {{ ref('quarterly_business_counts') }} as counts
    on history.industry_code = counts.industry_code
    and date_trunc('quarter', history.month - interval 1 month) = counts.quarter_start
left join {{ ref('int_monthly_economy') }} as last_month
    on last_month.month = history.month - interval 1 month
left join {{ ref('int_monthly_economy') }} as two_months_ago
    on two_months_ago.month = history.month - interval 2 month
asof left join {{ ref('int_industry_turnover') }} as turnover
    on history.industry_code = turnover.industry_code
    and history.month >= turnover.usable_from
where history.month >= (select min(month) + interval 12 month from actuals)
order by history.month, history.sort_order
