select
    quarter_start,
    year,
    quarter,
    status,
    industry_code,
    industry_name,
    max(businesses) filter (where measure_code = 'M000201') as businesses,
    max(businesses) filter (where measure_code = 'WP19079') as one_person_businesses,
    max(businesses) filter (where measure_code = 'A041716') as natural_persons,
    max(businesses) filter (where measure_code = 'A041719') as legal_entities,
    sum(businesses) filter (where measure_code in ('WP19079'))::int as size_1,
    sum(businesses) filter (where measure_code in ('WP19082', 'WP19083', 'WP19085'))::int as size_2_to_9,
    sum(businesses) filter (where measure_code in ('WP19089', 'WP19092'))::int as size_10_to_49,
    sum(businesses) filter (where measure_code in ('WP19096', 'WP19098'))::int as size_50_or_more
from {{ ref('stg_business_counts') }}
group by all