-- Reporting months (local time). Data covers Jan to Nov 2026.
select
    cast(month_start as date)                               as month_start,
    cast(month_start + interval 1 month as date)            as next_month_start
from range(date '2026-01-01', date '2026-12-01', interval 1 month) as t(month_start)
