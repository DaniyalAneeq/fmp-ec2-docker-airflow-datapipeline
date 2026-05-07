"""
Configuration for FMP Stock Pipeline DAG
"""
import os


class PipelineConfig:
    """Central configuration for the FMP stock data pipeline"""

    # FMP API Configuration
    FMP_API_BASE_URL = "https://financialmodelingprep.com/stable"
    FMP_SYMBOLS = os.getenv("FMP_SYMBOLS", "AAPL,MSFT,GOOGL,AMZN,TSLA").split(",")

    # S3 Configuration
    S3_BUCKET = os.getenv("S3_BUCKET_NAME")
    S3_PREFIX = os.getenv("S3_PREFIX", "raw/")

    # Snowflake Configuration
    SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE", "FMP_DB")
    SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "FMP_schema")
    SNOWFLAKE_TABLE = os.getenv("SNOWFLAKE_TABLE", "STOCK_PROFILES")
    SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH")

    # SNS Configuration
    SNS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-west-2")

    # Airflow Connection IDs
    AWS_CONN_ID = "my_s3_conn"
    SNOWFLAKE_CONN_ID = "my_snowflake_conn"

    # DAG Configuration
    DAG_ID = "fmp_stock_pipeline"
    SCHEDULE = "@daily"
    MAX_ACTIVE_RUNS = 1
    CATCHUP = False

    # Task Configuration
    TASK_RETRIES = 2
    TASK_RETRY_DELAY_MINUTES = 5
    TASK_EXECUTION_TIMEOUT_MINUTES = 30

    @classmethod
    def get_s3_key(cls, symbol: str) -> str:
        """Generate S3 key for a given symbol"""
        return f"{cls.S3_PREFIX}{symbol}.json"

    @classmethod
    def get_snowflake_table_fqn(cls) -> str:
        """Get fully qualified Snowflake table name"""
        return f"{cls.SNOWFLAKE_DATABASE}.{cls.SNOWFLAKE_SCHEMA}.{cls.SNOWFLAKE_TABLE}"

    @classmethod
    def validate_config(cls) -> None:
        """Validate that required configuration is present"""
        required_vars = {
            "S3_BUCKET_NAME": cls.S3_BUCKET,
        }

        missing = [key for key, value in required_vars.items() if not value]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
