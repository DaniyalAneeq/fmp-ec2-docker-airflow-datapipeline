"""
Custom Airflow Operator for FMP to S3 data transfer
"""
from typing import List, Optional
import json

from airflow.models import BaseOperator
from airflow.providers.amazon.aws.hooks.s3 import S3Hook
from airflow.exceptions import AirflowException

from hooks.fmp_hook import FMPHook


class FMPToS3Operator(BaseOperator):
    """
    Operator to fetch data from FMP API and upload to S3

    Fetches company profile data for specified symbols from Financial Modeling Prep API
    and uploads the JSON data to AWS S3.

    Args:
        symbols: List of stock symbols to fetch
        s3_bucket: S3 bucket name
        s3_prefix: S3 key prefix
        aws_conn_id: Airflow connection ID for AWS
        fmp_api_key_var: Airflow Variable name for FMP API key
        rate_limit_delay: Delay between API requests in seconds
        replace: Whether to replace existing S3 objects
    """

    template_fields = ('symbols', 's3_bucket', 's3_prefix')
    ui_color = '#f4a460'

    def __init__(
        self,
        symbols: List[str],
        s3_bucket: str,
        s3_prefix: str = "raw/",
        aws_conn_id: str = "my_s3_conn",
        fmp_api_key_var: str = "FMP_API_KEY",
        rate_limit_delay: float = 0.2,
        replace: bool = True,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.symbols = symbols
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix.rstrip('/') + '/'
        self.aws_conn_id = aws_conn_id
        self.fmp_api_key_var = fmp_api_key_var
        self.rate_limit_delay = rate_limit_delay
        self.replace = replace

    def execute(self, context):
        """
        Execute the operator

        Returns:
            Dictionary with execution summary
        """
        self.log.info(f"Starting FMP to S3 transfer for {len(self.symbols)} symbols")

        # Initialize hooks
        fmp_hook = FMPHook(api_key_var=self.fmp_api_key_var)
        s3_hook = S3Hook(aws_conn_id=self.aws_conn_id)

        # Fetch data from FMP API
        self.log.info("Fetching data from FMP API")
        profiles = fmp_hook.get_multiple_profiles(
            symbols=self.symbols,
            rate_limit_delay=self.rate_limit_delay
        )

        if not profiles:
            raise AirflowException("No profiles fetched from FMP API")

        # Upload to S3
        self.log.info(f"Uploading {len(profiles)} profiles to S3")
        uploaded_keys = []
        failed_uploads = []

        for symbol, profile_data in profiles.items():
            try:
                s3_key = f"{self.s3_prefix}{symbol}.json"

                # Convert to JSON string
                json_data = json.dumps(profile_data, indent=2)

                # Upload to S3
                s3_hook.load_string(
                    string_data=json_data,
                    key=s3_key,
                    bucket_name=self.s3_bucket,
                    replace=self.replace
                )

                uploaded_keys.append(s3_key)
                self.log.info(f"Uploaded {symbol} to s3://{self.s3_bucket}/{s3_key}")

            except Exception as e:
                self.log.error(f"Failed to upload {symbol} to S3: {e}")
                failed_uploads.append(symbol)

        # Summary
        summary = {
            "symbols_requested": len(self.symbols),
            "profiles_fetched": len(profiles),
            "files_uploaded": len(uploaded_keys),
            "failed_uploads": len(failed_uploads),
            "uploaded_keys": uploaded_keys,
            "failed_symbols": failed_uploads,
            "s3_bucket": self.s3_bucket,
            "s3_prefix": self.s3_prefix
        }

        self.log.info(f"FMP to S3 transfer completed: {summary}")

        if failed_uploads:
            self.log.warning(f"Some uploads failed: {failed_uploads}")

        # Push summary to XCom
        context['task_instance'].xcom_push(key='upload_summary', value=summary)

        return summary
