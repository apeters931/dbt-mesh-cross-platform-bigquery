select *
from {{ source('snowflake_sources', 'order_items') }}
