# Architecture Documentation

## System Overview

The FMP Stock Data Pipeline is a production-grade ETL system that automates the collection, storage, and warehousing of stock market data. The system is built on Apache Airflow for orchestration and leverages AWS and Snowflake for data infrastructure.

## Architecture Diagram

![Architecture Diagram](diagrams/project-architecture.jpg)

## Components

### 1. Orchestration Layer - Apache Airflow

**Purpose**: Workflow orchestration, scheduling, and monitoring

**Components**:
- **Airflow Webserver**: Web UI for monitoring and management (port 8080)
- **Airflow Scheduler**: Triggers and schedules DAG runs
- **Airflow Worker**: Executes tasks using Celery executor
- **Airflow Triggerer**: Handles deferred tasks and async operations

**Technology Stack**:
- Apache Airflow 3.2.1
- Python 3.9
- Docker containers

**Key Features**:
- DAG-based workflow definition
- Task dependency management
- Retry and error handling
- Execution history and logging
- REST API for automation

### 2. Data Source - Financial Modeling Prep API

**Purpose**: Stock market data provider

**Endpoints Used**:
- `/profile` - Company profile data

**Data Format**: JSON

**Rate Limiting**: 
- Implemented in custom FMPHook
- 0.2 second delay between requests
- Exponential backoff on failures

**Authentication**: API key-based

### 3. Data Lake - AWS S3

**Purpose**: Raw data storage and staging

**Structure**:
```
s3://bucket-name/
└── raw/
    ├── AAPL.json
    ├── MSFT.json
    ├── GOOGL.json
    ├── AMZN.json
    └── TSLA.json
```

**Features**:
- Versioning enabled (recommended)
- Server-side encryption
- Lifecycle policies for cost optimization
- Object metadata for tracking

### 4. Data Warehouse - Snowflake

**Purpose**: Analytics-ready data storage

**Schema**:
```sql
DATABASE: FMP_DB
SCHEMA: FMP_schema
TABLE: STOCK_PROFILES
  - SYMBOL (VARCHAR)
  - PROFILE (VARIANT/JSON)
```

**Features**:
- MERGE operations for idempotency
- JSON data type support (VARIANT)
- Automatic clustering
- Time travel for data recovery

### 5. Notification Service - AWS SNS

**Purpose**: Pipeline status notifications

**Triggers**:
- Successful DAG completion
- Execution summary with metrics

**Subscribers**:
- Email
- SMS
- Lambda functions
- SQS queues

### 6. Supporting Services

#### PostgreSQL
- **Purpose**: Airflow metadata database
- **Stores**: DAG runs, task instances, connections, variables
- **Version**: PostgreSQL 13

#### Redis
- **Purpose**: Celery message broker
- **Handles**: Task queue management
- **Version**: Redis 7.2

## Data Flow

### End-to-End Pipeline

```
┌─────────────────┐
│   FMP API       │
│  (Data Source)  │
└────────┬────────┘
         │
         │ HTTP GET
         │ (Custom FMPHook)
         ▼
┌─────────────────┐
│  Airflow DAG    │
│  (Orchestrator) │
└────────┬────────┘
         │
         │ JSON Upload
         │ (FMPToS3Operator)
         ▼
┌─────────────────┐
│    AWS S3       │
│  (Data Lake)    │
└────────┬────────┘
         │
         │ Read & MERGE
         │ (SnowflakeHook)
         ▼
┌─────────────────┐
│   Snowflake     │
│ (Data Warehouse)│
└────────┬────────┘
         │
         │ Success Notification
         │ (SNS Client)
         ▼
┌─────────────────┐
│    AWS SNS      │
│ (Notifications) │
└─────────────────┘
```

### Task-Level Flow

**Task 1: fetch_and_upload_to_s3**
1. Initialize FMPHook with API key from Airflow Variables
2. For each symbol in configuration:
   - Call FMP API `/profile` endpoint
   - Validate response structure
   - Rate limit between requests
3. Initialize S3Hook with AWS credentials
4. Upload JSON files to S3 with replace=True
5. Return summary to XCom

**Task 2: load_s3_to_snowflake**
1. Retrieve upload summary from XCom
2. Initialize S3Hook and SnowflakeHook
3. Set Snowflake context (warehouse, database, schema)
4. For each JSON file in S3:
   - Read and parse JSON
   - Validate data structure
   - Execute MERGE statement (upsert)
5. Commit transaction
6. Return summary to XCom

**Task 3: send_sns_notification**
1. Retrieve Snowflake summary from XCom
2. Get SNS topic ARN from Airflow Variables
3. Initialize AWS SNS client
4. Format notification message with metrics
5. Publish to SNS topic
6. Return confirmation

## Design Decisions

### 1. Idempotency via MERGE

**Decision**: Use Snowflake MERGE instead of INSERT

**Rationale**:
- Prevents duplicate records on DAG reruns
- Allows safe backfills
- Updates existing records with latest data
- Production-ready pattern

**Implementation**:
```sql
MERGE INTO STOCK_PROFILES AS target
USING (SELECT %s AS symbol, PARSE_JSON(%s) AS profile) AS source
ON target.SYMBOL = source.symbol
WHEN MATCHED THEN UPDATE SET target.PROFILE = source.profile
WHEN NOT MATCHED THEN INSERT (SYMBOL, PROFILE) VALUES (source.symbol, source.profile)
```

### 2. Custom Hooks and Operators

**Decision**: Create custom FMPHook and FMPToS3Operator

**Rationale**:
- Encapsulates FMP API logic
- Reusable across multiple DAGs
- Easier to test and maintain
- Follows Airflow best practices

**Benefits**:
- Separation of concerns
- Rate limiting in one place
- Consistent error handling
- Better code organization

### 3. Configuration Externalization

**Decision**: Use environment variables and PipelineConfig class

**Rationale**:
- No hardcoded values in DAG code
- Easy to change per environment
- Supports multiple deployments
- Follows 12-factor app principles

### 4. CeleryExecutor

**Decision**: Use CeleryExecutor instead of LocalExecutor

**Rationale**:
- Horizontal scalability
- Better resource utilization
- Production-ready
- Supports distributed workers

**Trade-offs**:
- More complex setup (requires Redis)
- Higher resource usage
- Better for production workloads

### 5. Docker Containerization

**Decision**: Run entire stack in Docker containers

**Rationale**:
- Consistent environments
- Easy deployment
- Dependency isolation
- Infrastructure as code

## Security Architecture

### Secrets Management

**Airflow Variables** (encrypted):
- FMP_API_KEY
- SNS_TOPIC_ARN

**Airflow Connections** (encrypted):
- my_s3_conn (AWS credentials)
- my_snowflake_conn (Snowflake credentials)

**Environment Variables** (not committed):
- All sensitive configuration in .env file
- .env file in .gitignore

### Network Security

**Inbound**:
- Port 8080: Airflow UI (restrict to trusted IPs)
- Port 22: SSH (key-based authentication only)

**Outbound**:
- HTTPS to FMP API
- HTTPS to AWS services
- HTTPS to Snowflake

### Data Security

**In Transit**:
- TLS/SSL for all API calls
- HTTPS for S3 uploads
- Encrypted Snowflake connections

**At Rest**:
- S3 server-side encryption
- Snowflake encryption by default
- Encrypted Airflow metadata database

## Scalability Considerations

### Horizontal Scaling

**Airflow Workers**:
- Add more worker containers
- Scale based on task queue depth
- Use Kubernetes for auto-scaling

**Database**:
- PostgreSQL can be replaced with RDS
- Enable read replicas for reporting

### Vertical Scaling

**EC2 Instance**:
- Start with t2.large
- Monitor CPU and memory usage
- Upgrade to t2.xlarge or larger as needed

**Snowflake Warehouse**:
- Start with SMALL or MEDIUM
- Auto-suspend when idle
- Scale up for heavy queries

### Performance Optimization

**Parallel Processing**:
- Fetch multiple symbols in parallel (future enhancement)
- Use dynamic task mapping (Airflow 2.3+)

**Caching**:
- Cache FMP API responses (future enhancement)
- Use Snowflake result cache

**Batch Processing**:
- Batch S3 uploads
- Batch Snowflake inserts

## Monitoring and Observability

### Metrics

**DAG-Level**:
- Execution duration
- Success/failure rate
- Task duration breakdown

**Task-Level**:
- API response times
- S3 upload times
- Snowflake query times
- Records processed

**System-Level**:
- CPU usage
- Memory usage
- Disk I/O
- Network I/O

### Logging

**Airflow Logs**:
- Task logs in `logs/` directory
- Structured logging format
- Log rotation enabled

**Application Logs**:
- Custom logging in hooks/operators
- Error tracking with stack traces
- Debug mode for troubleshooting

### Alerting

**SNS Notifications**:
- Success notifications
- Failure alerts (future enhancement)
- SLA breach alerts (future enhancement)

**Airflow Alerts**:
- Email on task failure
- Slack integration (future enhancement)
- PagerDuty integration (future enhancement)

## Disaster Recovery

### Backup Strategy

**Airflow Metadata**:
- PostgreSQL backups (daily)
- Backup retention: 7 days

**S3 Data**:
- Versioning enabled
- Cross-region replication (optional)
- Lifecycle policies for archival

**Snowflake Data**:
- Time travel (1-90 days)
- Fail-safe (7 days)
- Cloning for testing

### Recovery Procedures

**DAG Failure**:
1. Check task logs
2. Fix issue
3. Clear failed task
4. Rerun from failed task

**Data Corruption**:
1. Identify affected date range
2. Use Snowflake time travel to restore
3. Backfill from S3 if needed

**Complete System Failure**:
1. Restore PostgreSQL from backup
2. Redeploy Docker containers
3. Verify connections and variables
4. Resume DAG execution

## Future Enhancements

### Short-term
- Add data quality checks (Great Expectations)
- Implement failure notifications
- Add more stock symbols
- Create Grafana dashboards

### Medium-term
- Add incremental loading
- Implement data lineage tracking
- Add more data sources
- Create dbt transformations

### Long-term
- Migrate to Kubernetes
- Implement streaming pipeline
- Add machine learning models
- Build analytics dashboard

## Technology Stack Summary

| Component | Technology | Version |
|-----------|-----------|---------|
| Orchestration | Apache Airflow | 3.2.1 |
| Language | Python | 3.9+ |
| Containerization | Docker | 20.10+ |
| Container Orchestration | Docker Compose | 2.0+ |
| Metadata Database | PostgreSQL | 16 |
| Message Broker | Redis | 7.2 |
| Data Lake | AWS S3 | - |
| Data Warehouse | Snowflake | - |
| Notifications | AWS SNS | - |
| Data Source | FMP API | v3 |

## References

- [Apache Airflow Documentation](https://airflow.apache.org/docs/)
- [AWS S3 Documentation](https://docs.aws.amazon.com/s3/)
- [Snowflake Documentation](https://docs.snowflake.com/)
- [Financial Modeling Prep API](https://site.financialmodelingprep.com/developer/docs)
