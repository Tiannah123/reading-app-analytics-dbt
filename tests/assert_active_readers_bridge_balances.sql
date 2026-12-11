-- Fails if any month's bridge does not add up exactly.
select *
from {{ ref('rpt_active_readers_bridge') }}
where quick_dashboard_active_readers + less_test_accounts + less_opened_app_but_did_not_read
      + less_utc_vs_pacific_shift_out + plus_utc_vs_pacific_shift_in <> agreed_active_readers
