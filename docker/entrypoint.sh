#!/bin/bash
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Airflow initialization...${NC}"

# Wait for Postgres to be ready
if [ -n "$AIRFLOW__DATABASE__SQL_ALCHEMY_CONN" ]; then
    echo -e "${YELLOW}Waiting for PostgreSQL...${NC}"
    while ! nc -z postgres 5432; do
        sleep 1
    done
    echo -e "${GREEN}PostgreSQL is ready!${NC}"
fi

# Wait for Redis to be ready
if [ -n "$AIRFLOW__CELERY__BROKER_URL" ]; then
    echo -e "${YELLOW}Waiting for Redis...${NC}"
    while ! nc -z redis 6379; do
        sleep 1
    done
    echo -e "${GREEN}Redis is ready!${NC}"
fi

# Initialize Airflow database
if [ "$_AIRFLOW_DB_MIGRATE" = "true" ]; then
    echo -e "${YELLOW}Running database migrations...${NC}"
    airflow db migrate
    echo -e "${GREEN}Database migrations completed!${NC}"
fi

# Create admin user
if [ "$_AIRFLOW_WWW_USER_CREATE" = "true" ]; then
    echo -e "${YELLOW}Creating admin user...${NC}"
    airflow users create \
        --username "${_AIRFLOW_WWW_USER_USERNAME:-airflow}" \
        --password "${_AIRFLOW_WWW_USER_PASSWORD:-airflow}" \
        --firstname Admin \
        --lastname User \
        --role Admin \
        --email admin@example.com || true
    echo -e "${GREEN}Admin user created!${NC}"
fi

# Setup Airflow connections from environment variables
if [ -n "$AWS_ACCESS_KEY_ID" ] && [ -n "$AWS_SECRET_ACCESS_KEY" ]; then
    echo -e "${YELLOW}Setting up AWS S3 connection...${NC}"
    airflow connections add 'my_s3_conn' \
        --conn-type 'aws' \
        --conn-login "$AWS_ACCESS_KEY_ID" \
        --conn-password "$AWS_SECRET_ACCESS_KEY" \
        --conn-extra "{\"region_name\": \"${AWS_DEFAULT_REGION:-us-west-2}\"}" || true
    echo -e "${GREEN}AWS S3 connection configured!${NC}"
fi

if [ -n "$SNOWFLAKE_ACCOUNT" ] && [ -n "$SNOWFLAKE_USER" ] && [ -n "$SNOWFLAKE_PASSWORD" ]; then
    echo -e "${YELLOW}Setting up Snowflake connection...${NC}"
    airflow connections add 'my_snowflake_conn' \
        --conn-type 'snowflake' \
        --conn-login "$SNOWFLAKE_USER" \
        --conn-password "$SNOWFLAKE_PASSWORD" \
        --conn-schema "$SNOWFLAKE_SCHEMA" \
        --conn-extra "{
            \"account\": \"$SNOWFLAKE_ACCOUNT\",
            \"warehouse\": \"$SNOWFLAKE_WAREHOUSE\",
            \"database\": \"$SNOWFLAKE_DATABASE\",
            \"role\": \"$SNOWFLAKE_ROLE\",
            \"region\": \"${AWS_DEFAULT_REGION:-us-west-2}\"
        }" || true
    echo -e "${GREEN}Snowflake connection configured!${NC}"
fi

# Setup Airflow variables
if [ -n "$FMP_API_KEY" ]; then
    echo -e "${YELLOW}Setting up Airflow variables...${NC}"
    airflow variables set FMP_API_KEY "$FMP_API_KEY" || true
    echo -e "${GREEN}FMP_API_KEY variable set!${NC}"
fi

if [ -n "$SNS_TOPIC_ARN" ]; then
    airflow variables set SNS_TOPIC_ARN "$SNS_TOPIC_ARN" || true
    echo -e "${GREEN}SNS_TOPIC_ARN variable set!${NC}"
fi

echo -e "${GREEN}Airflow initialization completed!${NC}"
echo -e "${GREEN}Starting Airflow service: $@${NC}"

# Execute the main command
exec "$@"
