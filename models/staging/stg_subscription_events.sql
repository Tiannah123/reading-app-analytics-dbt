select
    family_id,
    event_type,
    cast(event_at_utc as timestamp)                                               as event_at_utc,
    timezone('{{ var("reporting_timezone") }}', timezone('UTC', cast(event_at_utc as timestamp))) as event_at_local,
    nullif(plan, '')                                                              as plan,
    cast(amount_usd as decimal(10, 2))                                            as amount_usd
from {{ source('app', 'subscription_events') }}
