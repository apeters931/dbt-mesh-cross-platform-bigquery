select *
from {{ source('snowflake_sources', 'metricflow_time_spine') }}
