select *
from {{ source('snowflake_sources', 'locations') }}
