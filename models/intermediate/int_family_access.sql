-- One row per family: trial, paid start, plan and cancellation (local time).
with ev as (
    select * from {{ ref('stg_subscription_events') }}
)

select
    f.family_id,
    f.acquisition_channel,
    f.is_test_account,
    f.signed_up_at_local,
    f.signed_up_at_local + interval {{ var('trial_days') }} day                     as trial_ends_at_local,
    min(case when ev.event_type = 'paid_started' then ev.event_at_local end)        as paid_started_at_local,
    max(case when ev.event_type = 'paid_started' then ev.plan end)                  as plan,
    min(case when ev.event_type = 'cancelled' then ev.event_at_local end)           as cancelled_at_local
from {{ ref('stg_families') }} f
left join ev on ev.family_id = f.family_id
group by all
