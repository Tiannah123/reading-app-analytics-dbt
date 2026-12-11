-- One row per month: who paid, who read, what it cost to serve them, and cost per active reader.
-- Test accounts are excluded everywhere. All definitions are in marts/schema.yml.
with months as (select * from {{ ref('int_months') }}),
access as (select * from {{ ref('int_family_access') }} where not is_test_account),
rates as (
    select
        max(usd) filter (where cost_item = 'ai_tutor_inference')       as ai_per_minute,
        max(usd) filter (where cost_item = 'payment_processing_pct')   as pay_pct,
        max(usd) filter (where cost_item = 'payment_processing_fixed') as pay_fixed,
        max(usd) filter (where cost_item = 'customer_support')         as support_per_family,
        max(usd) filter (where cost_item = 'hosting_and_storage')      as hosting_per_child
    from {{ ref('stg_cost_assumptions') }}
),

paying_at_month_end as (
    select
        m.month_start,
        count(*)                                                                as paying_families,
        sum(case when a.plan = 'annual' then 119.99 / 12 else 14.99 end)        as mrr_usd
    from months m
    join access a
      on a.paid_started_at_local <  m.next_month_start
     and (a.cancelled_at_local is null or a.cancelled_at_local >= m.next_month_start)
    group by m.month_start
),

charges as (
    select
        date_trunc('month', e.event_at_local)::date as month_start,
        count(*)                                    as charges,
        sum(e.amount_usd)                           as cash_collected_usd
    from {{ ref('stg_subscription_events') }} e
    join access a using (family_id)
    where e.event_type in ('paid_started', 'renewed')
    group by 1
),

reading as (
    select
        date_trunc('month', s.session_date_local)::date as month_start,
        count(distinct s.child_id)                       as active_readers,
        count(*)                                         as reading_sessions,
        sum(s.minutes_read)                              as minutes_read
    from {{ ref('stg_reading_sessions') }} s
    join {{ ref('stg_children') }} c using (child_id)
    join access a on a.family_id = c.family_id
    where s.is_reading_session
    group by 1
)

select
    m.month_start,
    coalesce(p.paying_families, 0)                                  as paying_families,
    round(coalesce(p.mrr_usd, 0), 2)                                as mrr_usd,
    coalesce(ch.charges, 0)                                         as charges,
    coalesce(ch.cash_collected_usd, 0)                              as cash_collected_usd,
    coalesce(r.active_readers, 0)                                   as active_readers,
    coalesce(r.reading_sessions, 0)                                 as reading_sessions,
    coalesce(r.minutes_read, 0)                                     as minutes_read,
    round(coalesce(r.minutes_read, 0) * rates.ai_per_minute, 2)     as ai_tutor_cost_usd,
    round(coalesce(ch.cash_collected_usd, 0) * rates.pay_pct
          + coalesce(ch.charges, 0) * rates.pay_fixed, 2)           as payment_cost_usd,
    round(coalesce(p.paying_families, 0) * rates.support_per_family, 2) as support_cost_usd,
    round(coalesce(r.active_readers, 0) * rates.hosting_per_child, 2)   as hosting_cost_usd,
    round(ai_tutor_cost_usd + payment_cost_usd + support_cost_usd + hosting_cost_usd, 2) as cost_to_serve_usd,
    round(cost_to_serve_usd / nullif(active_readers, 0), 2)        as cost_per_active_reader_usd,
    round(1 - cost_to_serve_usd / nullif(mrr_usd, 0), 4)           as gross_margin_pct
from months m
cross join rates
left join paying_at_month_end p on p.month_start = m.month_start
left join charges ch           on ch.month_start = m.month_start
left join reading r            on r.month_start = m.month_start
order by m.month_start
