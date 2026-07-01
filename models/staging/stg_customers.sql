select *
from {{ source('snowflake_sources', 'customers') }}
