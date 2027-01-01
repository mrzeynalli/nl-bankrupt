select
    month,
    count(*) as row_count,
    count(distinct industry_code) as industries,
    count(bankruptcies) as known_bankruptcies
from {{ ref('monthly_model_dataset') }}
group by month
having count(*) <> 20
    or count(distinct industry_code) <> 20
    or count(bankruptcies) <> case
        when month = (select max(month) from {{ ref('monthly_model_dataset') }}) then 0
        else 20
    end
