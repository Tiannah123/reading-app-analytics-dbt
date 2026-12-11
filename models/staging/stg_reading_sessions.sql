-- The app sometimes writes the same session twice on a retry: keep one row per session_id.
-- A "reading session" is one where the child read for at least 1 minute.
with deduped as (
    select *
    from {{ source('app', 'reading_sessions') }}
    qualify row_number() over (partition by session_id order by started_at_utc) = 1
)

select
    session_id,
    child_id,
    cast(started_at_utc as timestamp)                                               as started_at_utc,
    timezone('{{ var("reporting_timezone") }}', timezone('UTC', cast(started_at_utc as timestamp))) as started_at_local,
    cast(timezone('{{ var("reporting_timezone") }}', timezone('UTC', cast(started_at_utc as timestamp))) as date) as session_date_local,
    cast(minutes_read as integer)                                                   as minutes_read,
    cast(pages_read as integer)                                                     as pages_read,
    cast(minutes_read as integer) >= 1                                              as is_reading_session
from deduped
