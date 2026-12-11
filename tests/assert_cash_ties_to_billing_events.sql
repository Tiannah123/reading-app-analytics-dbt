-- Cash collected in the mart must equal the billing events for real (non-test) families, to the cent.
with mart as (select sum(cash_collected_usd) as usd from {{ ref('fct_monthly_unit_economics') }}),
billing as (
    select sum(e.amount_usd) as usd
    from {{ ref('stg_subscription_events') }} e
    join {{ ref('stg_families') }} f using (family_id)
    where not f.is_test_account and e.event_type in ('paid_started', 'renewed')
      and e.event_at_local < timestamp '2026-12-01'
)
select * from mart, billing where mart.usd <> billing.usd
