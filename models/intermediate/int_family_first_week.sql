-- Early engagement per family: did a child read within 48 hours, and how often in week 1?
with sessions as (
    select s.*, c.family_id
    from {{ ref('stg_reading_sessions') }} s
    join {{ ref('stg_children') }} c using (child_id)
    where s.is_reading_session
)

select
    a.family_id,
    min(s.started_at_local)                                                          as first_reading_at_local,
    coalesce(min(s.started_at_local) <= a.signed_up_at_local + interval 48 hour, false) as read_within_48h,
    count(s.session_id) filter (where s.started_at_local < a.signed_up_at_local + interval 7 day) as reading_sessions_first_7d
from {{ ref('int_family_access') }} a
left join sessions s on s.family_id = a.family_id
group by a.family_id, a.signed_up_at_local
