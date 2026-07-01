select *
from {{ source('snowflake_sources', 'supplies') }}
