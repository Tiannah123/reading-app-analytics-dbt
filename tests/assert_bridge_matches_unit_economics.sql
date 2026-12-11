-- The reconciled number must be the same one finance sees in the unit-economics table.
select b.month_start
from {{ ref('rpt_active_readers_bridge') }} b
join {{ ref('fct_monthly_unit_economics') }} u using (month_start)
where b.agreed_active_readers <> u.active_readers
