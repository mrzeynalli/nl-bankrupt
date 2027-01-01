with industries as (
    select
        *,
        last_value(case when industry_level = 'sector' then industry_code end ignore nulls) over (
            order by sort_order
            rows between unbounded preceding and current row
        ) as current_sector_code
    from {{ ref('stg_industries') }}
)

select
    industries.industry_code,
    industries.industry_name,
    coalesce(names.industry_name_en, industries.industry_name) as industry_name_en,
    industries.industry_level,
    case
        when industries.industry_level in ('sector', 'branch', 'sub_branch')
            then industries.current_sector_code
    end as sector_code,
    industries.sort_order
from industries
left join {{ ref('industry_names_en') }} as names using (industry_code)
