import os
import json
import traceback
from google.cloud import bigquery
import snowflake.connector

BIGQUERY_PROJECT = os.environ.get('BIGQUERY_PROJECT', 'analytics8-341017')
BIGQUERY_DATASET = os.environ.get('BIGQUERY_DATASET', 'snowflake_sources')
BIGQUERY_CONNECTION = os.environ.get(
    'BIGQUERY_CONNECTION',
    'projects/analytics8-341017/locations/us/connections/snowflake_gcs_conn'
)

def get_iceberg_metadata(request):
    print("get_iceberg_metadata started")

    # Get Snowflake connection parameters from environment variables
    user = os.environ['SNOWFLAKE_USER']
    password = os.environ['SNOWFLAKE_PASSWORD']
    account = os.environ['SNOWFLAKE_ACCOUNT']
    warehouse = os.environ['SNOWFLAKE_WAREHOUSE']
    database = os.environ['SNOWFLAKE_DATABASE']
    schema = os.environ['SNOWFLAKE_SCHEMA']

    # Connect to Snowflake
    conn = snowflake.connector.connect(
        user=user,
        password=password,
        account=account,
        warehouse=warehouse,
        database=database,
        schema=schema
    )
    print("Connected to Snowflake")

    try:
        # Create a cursor object
        cursor = conn.cursor()
        print("Created Snowflake cursor")

        # Execute a query to get Iceberg tables in this schema
        query = """
            SELECT TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE, IS_ICEBERG
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_SCHEMA = %s
              AND IS_ICEBERG = 'YES'
            ORDER BY TABLE_NAME
        """
        print(f"Executing query: {query}")
        cursor.execute(query, (schema.upper(),))
        print("Query executed")

        # Fetch all results
        results = cursor.fetchall()
        print(f"Fetched {len(results)} rows")

        # Convert results to a list of table names and fully qualified table names
        table_names = []
        fully_qualified_tables = []
        for row in results:
            table_names.append(row[2])
            fully_qualified_tables.append({
                'table_name': row[2],
                'fully_qualified_name': f"{row[0]}.{row[1]}.{row[2]}"
            })

        print("Iceberg table names found:")
        print(json.dumps(table_names, indent=2))

        table_gcs_locations = {}
        location_query = """
            SELECT REPLACE(
                PARSE_JSON(SYSTEM$GET_ICEBERG_TABLE_INFORMATION(%s)):metadataLocation::VARCHAR,
                'gcs://',
                'gs://'
            )
        """

        for table in fully_qualified_tables:
            table_name = table['table_name']
            fully_qualified_name = table['fully_qualified_name']
            print(f"Fetching GCS location for table: {fully_qualified_name}")

            cursor.execute(location_query, (fully_qualified_name,))
            location_result = cursor.fetchone()
            table_gcs_locations[table_name] = location_result[0] if location_result else None

        print("Iceberg table GCS locations:")
        print(json.dumps(table_gcs_locations, indent=2))

        print("get_iceberg_metadata completed")
        return table_gcs_locations

    finally:
        # Close the cursor and connection
        print("Closing Snowflake cursor and connection")
        cursor.close()
        conn.close()
        print("Snowflake cursor and connection closed")


def update_bigquery_tables(table_gcs_locations=None):
    print("update_bigquery_tables started")

    if table_gcs_locations is None:
        table_gcs_locations = get_iceberg_metadata(None)

    client = bigquery.Client(project=BIGQUERY_PROJECT)
    updated_tables = {}

    for table_name, gcs_location in table_gcs_locations.items():
        if not gcs_location:
            print(f"Skipping {table_name}: no GCS location found")
            continue

        bigquery_table_name = table_name.lower()
        bigquery_table_id = f"{BIGQUERY_PROJECT}.{BIGQUERY_DATASET}.{bigquery_table_name}"

        query = f"""
            CREATE OR REPLACE EXTERNAL TABLE `{bigquery_table_id}`
            WITH CONNECTION `{BIGQUERY_CONNECTION}`
            OPTIONS (
              format = 'ICEBERG',
              uris = ['{gcs_location}']
            )
        """

        print(f"Updating BigQuery external table: {bigquery_table_id}")
        print(f"Using Iceberg metadata URI: {gcs_location}")
        client.query(query).result()
        updated_tables[bigquery_table_name] = gcs_location
        print(f"Updated BigQuery external table: {bigquery_table_id}")

    print("BigQuery tables updated:")
    print(json.dumps(updated_tables, indent=2))
    print("update_bigquery_tables completed")
    return updated_tables


def sync_iceberg_tables(request):
    print("sync_iceberg_tables started")

    try:
        payload = request.get_json(silent=True)
        print(f"Request payload: {json.dumps(payload, indent=2)}")

        updated_tables = update_bigquery_tables()

        response = {
            'status': 'success',
            'updated_tables': updated_tables
        }

        print("sync_iceberg_tables completed")
        return response

    except Exception as error:
        print("sync_iceberg_tables failed")
        traceback.print_exc()
        return {
            'status': 'error',
            'message': str(error)
        }, 500


if __name__ == "__main__":
    update_bigquery_tables()
