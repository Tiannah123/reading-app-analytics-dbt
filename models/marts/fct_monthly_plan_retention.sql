-- Monthly-plan cohorts: share of families still paying N months after their first payment.
with cohorts as (
    select
        family_id,
        date_trunc('month', paid_started_at_local)::date as cohort_month,
        paid_started_at_local,
        cancelled_at_local
    from {{ ref('int_family_access') }}
    where not is_test_account and plan = 'monthly'
),
offsets as (select range as months_since_start from range(0, 11))

select
    c.cohort_month,
    o.months_since_start,
    count(*)                                                          as cohort_size,
    count(*) filter (where c.cancelled_at_local is null
                        or c.cancelled_at_local > c.paid_started_at_local + to_months(cast(o.months_since_start as integer))) as still_paying,
    round(still_paying / cohort_size, 4)                              as retention_rate
from cohorts c
cross join offsets o
-- only show a month once every family in the cohort has had the chance to reach it
where c.cohort_month + to_months(cast(o.months_since_start as integer) + 1) <= date '2026-12-01'
group by all
order by 1, 2
