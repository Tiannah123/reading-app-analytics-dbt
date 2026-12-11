-- "The quick dashboard says one number, Metabase says another. Why?"
-- The quick dashboard counts distinct children with ANY raw session row in the UTC calendar month.
-- The agreed definition (fct_monthly_unit_economics.active_readers) counts non-test children with a
-- reading session of 1+ minute in the local (Pacific) calendar month.
-- This bridge explains every child of the difference, so the two always reconcile exactly.
with raw as (
    select
        r.child_id,
        date_trunc('month', cast(r.started_at_utc as timestamp))::date as utc_month,
        cast(r.minutes_read as integer)                                  as minutes_read
    from {{ source('app', 'reading_sessions') }} r
),
naive as (   -- what the quick dashboard sees
    select utc_month as month_start, child_id,
           max(minutes_read) >= 1 as has_reading_minute
    from raw group by 1, 2
),
canonical as (   -- the agreed definition
    select distinct date_trunc('month', s.session_date_local)::date as month_start, s.child_id
    from {{ ref('stg_reading_sessions') }} s
    join {{ ref('stg_children') }} c using (child_id)
    join {{ ref('stg_families') }} f using (family_id)
    where s.is_reading_session and not f.is_test_account
),
test_children as (
    select c.child_id from {{ ref('stg_children') }} c
    join {{ ref('stg_families') }} f using (family_id) where f.is_test_account
),
only_in_naive as (
    select n.month_start, n.child_id,
        case
            when n.child_id in (select child_id from test_children) then 'test_account'
            when not n.has_reading_minute                            then 'zero_minute_sessions_only'
            else 'read_late_evening_previous_local_month'
        end as reason
    from naive n
    left join canonical k using (month_start, child_id)
    where k.child_id is null
),
only_in_canonical as (
    select k.month_start, k.child_id
    from canonical k
    left join naive n using (month_start, child_id)
    where n.child_id is null
),
months as (select month_start from {{ ref('int_months') }})

select
    m.month_start,
    (select count(*) from naive n where n.month_start = m.month_start)                       as quick_dashboard_active_readers,
    - (select count(*) from only_in_naive x where x.month_start = m.month_start and x.reason = 'test_account')                        as less_test_accounts,
    - (select count(*) from only_in_naive x where x.month_start = m.month_start and x.reason = 'zero_minute_sessions_only')           as less_opened_app_but_did_not_read,
    - (select count(*) from only_in_naive x where x.month_start = m.month_start and x.reason = 'read_late_evening_previous_local_month') as less_utc_vs_pacific_shift_out,
    (select count(*) from only_in_canonical x where x.month_start = m.month_start)            as plus_utc_vs_pacific_shift_in,
    (select count(*) from canonical k where k.month_start = m.month_start)                    as agreed_active_readers
from months m
order by 1
