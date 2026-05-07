"""
FMP Stock Data Pipeline - Production Grade

This DAG fetches stock profile data from Financial Modeling Prep API,
stores it in AWS S3, loads it into Snowflake, and sends notifications via SNS.

Features:
- Idempotent operations (MERGE instead of INSERT)
- Data validation
- Comprehensive error handling
- Custom hooks and operators
- Configuration externalization
- Proper logging and monitoring
"""
from datetime import datetime, timedelta
import json

from airflow import DAG
from airflow.decorators import task
from airflow.providers.amazon.aws.hooks.s3 import S3Hook
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
from airflow.providers.amazon.aws.hooks.base_aws import AwsBaseHook
from airflow.models import Variable
from airflow.exceptions import AirflowException
from airflow.operators.python import get_current_context

import sys
sys.path.insert(0, '/opt/airflow')

from plugins.operators.fmp_operator import FMPToS3Operator
from dags.config.dag_config import PipelineConfig


# Validate configuration on DAG load
PipelineConfig.validate_config()

# Default arguments
default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': PipelineConfig.TASK_RETRIES,
    'retry_delay': timedelta(minutes=PipelineConfig.TASK_RETRY_DELAY_MINUTES),
    'execution_timeout': timedelta(minutes=PipelineConfig.TASK_EXECUTION_TIMEOUT_MINUTES),
}

# DAG definition
with DAG(
    dag_id=PipelineConfig.DAG_ID,
    default_args=default_args,
    description='Fetch FMP stock data, store in S3, load to Snowflake, and notify via SNS',
    schedule=PipelineConfig.SCHEDULE,
    start_date=datetime(2026, 4, 5),
    catchup=PipelineConfig.CATCHUP,
    max_active_runs=PipelineConfig.MAX_ACTIVE_RUNS,
    tags=['fmp', 'stocks', 'etl', 'production'],
    doc_md=__doc__
) as dag:

    # Task 1: Fetch data from FMP API and upload to S3
    fetch_and_upload = FMPToS3Operator(
        task_id='fetch_and_upload_to_s3',
        symbols=PipelineConfig.FMP_SYMBOLS,
        s3_bucket=PipelineConfig.S3_BUCKET,
        s3_prefix=PipelineConfig.S3_PREFIX,
        aws_conn_id=PipelineConfig.AWS_CONN_ID,
        fmp_api_key_var='FMP_API_KEY',
        rate_limit_delay=0.2,
        replace=True,
        doc_md="""
        ### Fetch and Upload to S3

        Fetches company profile data from FMP API for configured symbols
        and uploads JSON files to S3.

        **Symbols**: {symbols}
        **S3 Bucket**: {bucket}
        **S3 Prefix**: {prefix}
        """.format(
            symbols=', '.join(PipelineConfig.FMP_SYMBOLS),
            bucket=PipelineConfig.S3_BUCKET,
            prefix=PipelineConfig.S3_PREFIX
        )
    )

    # Task 2: Load data from S3 to Snowflake (with MERGE for idempotency)
    @task(task_id='load_s3_to_snowflake')
    def load_s3_to_snowflake(**context):
        """
        Load data from S3 to Snowflake using MERGE for idempotency

        This task:
        1. Reads JSON files from S3
        2. Validates data structure
        3. Uses MERGE statement to avoid duplicates
        4. Returns summary for downstream tasks
        """
        log = context['task_instance'].log
        log.info("Starting S3 to Snowflake load process")

        # Get upload summary from previous task
        ti = context['task_instance']
        upload_summary = ti.xcom_pull(task_ids='fetch_and_upload_to_s3', key='upload_summary')

        if not upload_summary:
            log.warning("No upload summary found, fetching all files from S3")
            uploaded_keys = None
        else:
            uploaded_keys = upload_summary.get('uploaded_keys', [])
            log.info(f"Processing {len(uploaded_keys)} files from upload summary")

        # Initialize hooks
        s3_hook = S3Hook(aws_conn_id=PipelineConfig.AWS_CONN_ID)
        sf_hook = SnowflakeHook(snowflake_conn_id=PipelineConfig.SNOWFLAKE_CONN_ID)

        conn = sf_hook.get_conn()
        cursor = conn.cursor()

        try:
            # Set Snowflake context
            log.info(f"Setting Snowflake context: {PipelineConfig.SNOWFLAKE_WAREHOUSE}")
            cursor.execute(f"USE WAREHOUSE {PipelineConfig.SNOWFLAKE_WAREHOUSE}")
            cursor.execute(f"USE DATABASE {PipelineConfig.SNOWFLAKE_DATABASE}")
            cursor.execute(f"USE SCHEMA {PipelineConfig.SNOWFLAKE_SCHEMA}")

            # Get list of files to process
            if uploaded_keys:
                keys = uploaded_keys
            else:
                keys = s3_hook.list_keys(
                    bucket_name=PipelineConfig.S3_BUCKET,
                    prefix=PipelineConfig.S3_PREFIX
                )
                if not keys:
                    log.warning("No files found in S3")
                    return {
                        "files_processed": 0,
                        "records_merged": 0,
                        "records_inserted": 0,
                        "records_updated": 0,
                        "symbols": []
                    }

            # Filter JSON files
            json_keys = [k for k in keys if k.endswith('.json')]
            log.info(f"Found {len(json_keys)} JSON files to process")

            if not json_keys:
                log.warning("No JSON files found")
                return {
                    "files_processed": 0,
                    "records_merged": 0,
                    "records_inserted": 0,
                    "records_updated": 0,
                    "symbols": []
                }

            # Process each file
            total_merged = 0
            total_inserted = 0
            total_updated = 0
            processed_symbols = []

            for key in json_keys:
                log.info(f"Processing file: {key}")

                try:
                    # Read data from S3
                    data_str = s3_hook.read_key(key=key, bucket_name=PipelineConfig.S3_BUCKET)
                    data_json = json.loads(data_str)

                    # Extract symbol from filename
                    symbol = key.replace(PipelineConfig.S3_PREFIX, "").replace(".json", "")

                    # Handle both single object and list responses
                    records = data_json if isinstance(data_json, list) else [data_json]

                    for item in records:
                        # Validate data
                        if not isinstance(item, dict):
                            log.warning(f"Invalid data format for {symbol}, skipping")
                            continue

                        symbol_val = item.get("symbol", symbol)

                        # Validate required fields
                        if not symbol_val:
                            log.warning(f"Missing symbol in data, skipping record")
                            continue

                        json_str = json.dumps(item)

                        # Use MERGE for idempotency (upsert operation)
                        merge_sql = f"""
                            MERGE INTO {PipelineConfig.SNOWFLAKE_TABLE} AS target
                            USING (
                                SELECT %s AS symbol, PARSE_JSON(%s) AS profile
                            ) AS source
                            ON target.SYMBOL = source.symbol
                            WHEN MATCHED THEN
                                UPDATE SET target.PROFILE = source.profile
                            WHEN NOT MATCHED THEN
                                INSERT (SYMBOL, PROFILE) VALUES (source.symbol, source.profile)
                        """

                        cursor.execute(merge_sql, (symbol_val, json_str))

                        # Get merge statistics
                        rows_inserted = cursor.rowcount if cursor.rowcount > 0 else 0
                        total_merged += 1

                        # Note: Snowflake doesn't provide separate insert/update counts easily
                        # We'll count all as merged

                        processed_symbols.append(symbol_val)
                        log.info(f"Merged record for symbol: {symbol_val}")

                except json.JSONDecodeError as e:
                    log.error(f"Failed to parse JSON from {key}: {e}")
                    continue
                except Exception as e:
                    log.error(f"Error processing file {key}: {e}")
                    continue

            # Commit transaction
            conn.commit()
            log.info("All records committed successfully")

            # Prepare summary
            summary = {
                "files_processed": len(json_keys),
                "records_merged": total_merged,
                "records_inserted": total_inserted,  # Not tracked separately in MERGE
                "records_updated": total_updated,    # Not tracked separately in MERGE
                "symbols": list(set(processed_symbols)),
                "table": PipelineConfig.get_snowflake_table_fqn()
            }

            log.info(f"Load summary: {summary}")
            return summary

        except Exception as e:
            conn.rollback()
            log.error(f"Error during Snowflake load: {e}")
            raise AirflowException(f"Failed to load data to Snowflake: {e}")

        finally:
            cursor.close()
            conn.close()

    # Task 3: Send SNS notification
    @task(task_id='send_sns_notification')
    def send_sns_notification(snowflake_result: dict, **context):
        """
        Send success notification via AWS SNS

        Args:
            snowflake_result: Summary from Snowflake load task
        """
        log = context['task_instance'].log
        log.info("Sending SNS notification")

        # Get SNS topic ARN
        try:
            sns_topic_arn = Variable.get("SNS_TOPIC_ARN").strip()
        except KeyError:
            log.error("SNS_TOPIC_ARN variable not found")
            raise AirflowException("SNS_TOPIC_ARN not configured in Airflow Variables")

        if not sns_topic_arn:
            raise AirflowException("SNS_TOPIC_ARN is empty")

        log.info(f"SNS Topic ARN: {sns_topic_arn}")

        # Initialize AWS hook
        aws_hook = AwsBaseHook(aws_conn_id=PipelineConfig.AWS_CONN_ID, client_type="sns")
        sns_client = aws_hook.get_client_type(region_name=PipelineConfig.SNS_REGION)

        # Extract summary data
        files_processed = snowflake_result.get("files_processed", 0)
        records_merged = snowflake_result.get("records_merged", 0)
        symbols = snowflake_result.get("symbols", [])
        table = snowflake_result.get("table", PipelineConfig.get_snowflake_table_fqn())

        execution_date = context['execution_date'].strftime("%Y-%m-%d %H:%M:%S")
        dag_run_id = context['dag_run'].run_id

        # Prepare notification message
        subject = f"✅ Airflow DAG Success: {PipelineConfig.DAG_ID}"
        message = f"""
DAG Run Summary
===============================
DAG Name      : {PipelineConfig.DAG_ID}
Status        : SUCCESS
Execution Date: {execution_date}
Run ID        : {dag_run_id}
===============================
Task 1 - fetch_and_upload_to_s3  : SUCCESS
Task 2 - load_s3_to_snowflake    : SUCCESS
Task 3 - send_sns_notification   : IN PROGRESS
===============================
Summary:
- Symbols Processed : {', '.join(symbols)}
- Files Processed   : {files_processed}
- Records Merged    : {records_merged}
- Snowflake Table   : {table}
- S3 Bucket         : {PipelineConfig.S3_BUCKET}
- S3 Prefix         : {PipelineConfig.S3_PREFIX}
===============================
Pipeline completed successfully!
"""

        try:
            # Send notification
            response = sns_client.publish(
                TopicArn=sns_topic_arn,
                Subject=subject,
                Message=message
            )

            message_id = response.get('MessageId')
            log.info(f"SNS notification sent successfully. MessageId: {message_id}")

            return {
                "status": "success",
                "message_id": message_id,
                "topic_arn": sns_topic_arn
            }

        except Exception as e:
            log.error(f"Failed to send SNS notification: {e}")
            raise AirflowException(f"SNS notification failed: {e}")

    # Define task dependencies
    snowflake_task = load_s3_to_snowflake()
    sns_task = send_sns_notification(snowflake_task)

    fetch_and_upload >> snowflake_task >> sns_task
