select *
from {{ source('snowflake_sources', 'products') }}
