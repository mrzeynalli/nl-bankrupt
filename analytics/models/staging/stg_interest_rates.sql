select
    month,
    rate_name,
    rate
from {{ source('ecb', 'interest_rates') }}
