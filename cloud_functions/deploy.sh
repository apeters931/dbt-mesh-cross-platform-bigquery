#!/usr/bin/env bash

# Manual deploy command for the sync-iceberg-bigquery-tables Cloud Function.
# Run this from the repository root:
#   bash cloud_functions/deploy.sh
#
# Before running, create the Secret Manager secret used below:
#   gcloud secrets create snowflake-password --data-file=-
#
# The deployed function reads Snowflake settings from environment variables and
# the Snowflake password from Secret Manager.

gcloud functions deploy sync-iceberg-bigquery-tables \
  --gen2 \
  --runtime=python312 \
  --region=us-central1 \
  --source=cloud_functions \
  --entry-point=sync_iceberg_tables \
  --trigger-http \
  --allow-unauthenticated \
  --set-env-vars=SNOWFLAKE_USER=apeters,SNOWFLAKE_ACCOUNT=SPVRMGS-ANALYTICS8_AWS_US_EAST_1,SNOWFLAKE_WAREHOUSE=analytics_wh,SNOWFLAKE_DATABASE=cbh_poc_snowflake,SNOWFLAKE_SCHEMA=production,BIGQUERY_PROJECT=analytics8-341017,BIGQUERY_DATASET=snowflake_sources,BIGQUERY_CONNECTION=projects/analytics8-341017/locations/us/connections/snowflake_gcs_conn \
  --set-secrets=SNOWFLAKE_PASSWORD=snowflake-password:latest
