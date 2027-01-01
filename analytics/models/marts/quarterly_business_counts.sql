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
    max(businesses) filter (where measure_code = 'A041719') as legal_entities
from {{ ref('stg_business_counts') }}
group by all