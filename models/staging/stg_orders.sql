select *
from {{ source('snowflake_sources', 'orders') }}
