select *
from {{ ref('dbt_mesh_cross_platform_snowflake', 'customers') }}
