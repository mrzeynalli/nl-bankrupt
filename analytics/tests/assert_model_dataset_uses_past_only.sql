select
    dataset.month,
    dataset.industry_code
from {{ ref('monthly_model_dataset') }} as dataset
left join {{ ref('monthly_bankruptcies') }} as past
    on dataset.industry_code = past.industry_code
    and past.entity_type_code = 'A047596'
    and past.month between dataset.month - interval 12 month and dataset.month - interval 1 month
group by dataset.month, dataset.industry_code
having count(past.month) <> 12
    or abs(avg(past.bankruptcies) - max(dataset.bankruptcies_avg_12)) > 0.006
    or max(past.bankruptcies) filter (where past.month = dataset.month - interval 1 month) <> max(dataset.bankruptcies_lag_1)
