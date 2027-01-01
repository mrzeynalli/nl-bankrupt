with bankruptcies as (
    select
        month,
        industry_code,
        max(status) as bankruptcy_status,
        max(bankruptcies) filter (where entity_type_code = 'A047597') as company_bankruptcies,
        max(bankruptcies) filter (where entity_type_code = 'A028820') as sole_proprietor_bankruptcies,
        max(bankruptcies) filter (where entity_type_code = 'A047596') as total_bankruptcies
    from {{ ref('monthly_bankruptcies') }}
    group by month, industry_code
)

select
    bankruptcies.month,
    industries.industry_code,
    industries.industry_name_en as industry_name,
    industries.industry_level,
    industries.sector_code,
    industries.sort_order,
    bankruptcies.company_bankruptcies,
    bankruptcies.sole_proprietor_bankruptcies,
    bankruptcies.total_bankruptcies,
    counts.businesses,
    counts.size_1,
    counts.size_2_to_9,
    counts.size_10_to_49,
    counts.size_50_or_more,
    round(120000.0 * bankruptcies.total_bankruptcies / nullif(counts.businesses, 0), 2) as yearly_rate_per_10000,
    bankruptcies.bankruptcy_status <> 'Definitief' as is_provisional,
    (day(last_day(bankruptcies.month)) - 1 - (9 - dayofweek(bankruptcies.month)) % 7) // 7 + 1 as tuesdays
from bankruptcies
inner join {{ ref('dim_industries') }} as industries using (industry_code)
left join {{ ref('quarterly_business_counts') }} as counts
    on bankruptcies.industry_code = counts.industry_code
    and date_trunc('quarter', bankruptcies.month) = counts.quarter_start
where industries.industry_level in ('total', 'sector', 'branch')
