-- Does reading in the first 48 hours go with converting to paid? Split by channel.
select
    a.acquisition_channel,
    w.read_within_48h,
    count(*)                                                    as trials,
    count(*) filter (where a.paid_started_at_local is not null) as converted,
    round(converted / trials, 4)                                as trial_to_paid_rate
from {{ ref('int_family_access') }} a
join {{ ref('int_family_first_week') }} w using (family_id)
where not a.is_test_account
  and a.trial_ends_at_local <= timestamp '2026-11-30 00:00:00'
group by all
order by 1, 2
