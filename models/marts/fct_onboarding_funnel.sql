-- Trial funnel by signup month and channel. Only families whose 7-day trial has ended are counted,
-- so the conversion rate is never understated by trials that are still running.
select
    date_trunc('month', a.signed_up_at_local)::date                     as signup_month,
    a.acquisition_channel,
    count(*)                                                             as trials_started,
    count(*) filter (where w.first_reading_at_local < a.trial_ends_at_local) as read_during_trial,
    count(*) filter (where w.read_within_48h)                            as read_within_48h,
    count(*) filter (where w.reading_sessions_first_7d >= 3)             as three_plus_sessions_week1,
    count(*) filter (where a.paid_started_at_local is not null)          as converted_to_paid,
    round(converted_to_paid / trials_started, 4)                         as trial_to_paid_rate
from {{ ref('int_family_access') }} a
join {{ ref('int_family_first_week') }} w using (family_id)
where not a.is_test_account
  and a.trial_ends_at_local <= timestamp '2026-11-30 00:00:00'
group by all
order by 1, 2
