select
    child_id,
    family_id,
    cast(age_years as integer) as age_years
from {{ source('app', 'children') }}
