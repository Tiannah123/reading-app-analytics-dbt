-- One row per family. Converts signup time to the reporting time zone.
select
    family_id,
    cast(signed_up_at_utc as timestamp)                                         as signed_up_at_utc,
    timezone('{{ var("reporting_timezone") }}', timezone('UTC', cast(signed_up_at_utc as timestamp))) as signed_up_at_local,
    acquisition_channel,
    cast(is_test_account as boolean)                                            as is_test_account
from {{ source('app', 'families') }}
