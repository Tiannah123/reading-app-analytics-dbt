select cost_item, unit, cast(usd as decimal(10, 4)) as usd
from {{ source('app', 'cost_assumptions') }}
