# Troubleshooting Guide

Common issues and solutions for the FMP Stock Data Pipeline.

## Table of Contents

- [Airflow Issues](#airflow-issues)
- [DAG Issues](#dag-issues)
- [Connection Issues](#connection-issues)
- [Task Failures](#task-failures)
- [Docker Issues](#docker-issues)
- [Performance Issues](#performance-issues)

## Airflow Issues

### Airflow Webserver Not Starting

**Symptoms**:
- Cannot access http://localhost:8080
- Container exits immediately
- Health check failing

**Solutions**:

1. **Check logs**:
   ```bash
   docker-compose logs airflow-webserver
   ```

2. **Verify environment variables**:
   ```bash
   # Check .env file exists and has required variables
   cat .env | grep AIRFLOW__CORE__FERNET_KEY
   cat .env | grep AIRFLOW__WEBSERVER__SECRET_KEY
   ```

3. **Check port availability**:
   ```bash
   # On Linux/Mac
   lsof -i :8080
   
   # On Windows
   netstat -ano | findstr :8080
   ```

4. **Restart services**:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

### Airflow Scheduler Not Running

**Symptoms**:
- DAGs not being triggered
- Tasks stuck in "scheduled" state
- No scheduler heartbeat

**Solutions**:

1. **Check scheduler logs**:
   ```bash
   docker-compose logs airflow-scheduler
   ```

2. **Verify scheduler is running**:
   ```bash
   docker-compose ps airflow-scheduler
   ```

3. **Check database connection**:
   ```bash
   docker-compose exec airflow-scheduler airflow db check
   ```

4. **Restart scheduler**:
   ```bash
   docker-compose restart airflow-scheduler
   ```

### Database Migration Errors

**Symptoms**:
- "Airflow database needs to be upgraded"
- Migration errors in logs

**Solutions**:

1. **Run database upgrade**:
   ```bash
   docker-compose exec airflow-webserver airflow db upgrade
   ```

2. **Reset database** (WARNING: deletes all data):
   ```bash
   docker-compose down -v
   docker-compose up -d
   ```

## DAG Issues

### DAG Not Appearing in UI

**Symptoms**:
- DAG file exists but not visible in Airflow UI
- No errors in logs

**Solutions**:

1. **Check for Python syntax errors**:
   ```bash
   python dags/fmp_stock_pipeline.py
   ```

2. **Check DAG import errors**:
   ```bash
   docker-compose exec airflow-scheduler airflow dags list
   ```

3. **Check scheduler logs**:
   ```bash
   docker-compose logs airflow-scheduler | grep -i error
   ```

4. **Verify DAG file location**:
   ```bash
   ls -la dags/
   ```

5. **Check DAG parsing**:
   ```bash
   docker-compose exec airflow-scheduler airflow dags show fmp_stock_pipeline
   ```

### DAG Import Errors

**Symptoms**:
- "Broken DAG" message in UI
- Import errors in scheduler logs

**Solutions**:

1. **Check error message**:
   - Click on DAG name in UI
   - View import error details

2. **Common import issues**:
   ```python
   # Missing __init__.py files
   touch dags/__init__.py
   touch plugins/__init__.py
   
   # Wrong import paths
   # Use: from plugins.hooks.fmp_hook import FMPHook
   # Not: from hooks.fmp_hook import FMPHook
   ```

3. **Test imports manually**:
   ```bash
   docker-compose exec airflow-scheduler python
   >>> from dags.fmp_stock_pipeline import dag
   ```

### DAG Not Triggering on Schedule

**Symptoms**:
- DAG scheduled but not running
- No DAG runs created

**Solutions**:

1. **Check DAG is unpaused**:
   - Toggle should be green in UI
   - Or via CLI:
     ```bash
     docker-compose exec airflow-scheduler airflow dags unpause fmp_stock_pipeline
     ```

2. **Check schedule interval**:
   ```python
   # In DAG definition
   schedule="@daily"  # Correct
   # Not: schedule_interval="@daily"  # Old syntax
   ```

3. **Check start_date**:
   ```python
   # start_date must be in the past
   start_date=datetime(2026, 4, 5)
   ```

4. **Check catchup setting**:
   ```python
   catchup=False  # Don't backfill
   ```

## Connection Issues

### AWS S3 Connection Failed

**Symptoms**:
- "Unable to locate credentials"
- "Access Denied" errors
- S3 upload/download failures

**Solutions**:

1. **Verify connection exists**:
   ```bash
   docker-compose exec airflow-webserver airflow connections list | grep my_s3_conn
   ```

2. **Test connection**:
   ```bash
   docker-compose exec airflow-webserver airflow connections test my_s3_conn
   ```

3. **Check credentials**:
   ```bash
   # Verify environment variables
   docker-compose exec airflow-webserver env | grep AWS
   ```

4. **Recreate connection**:
   ```bash
   docker-compose exec airflow-webserver airflow connections delete my_s3_conn
   docker-compose restart airflow-webserver
   # Connection will be recreated by entrypoint script
   ```

5. **Check IAM permissions**:
   - Verify AWS user has S3 permissions
   - Check bucket policy
   - Verify bucket exists

### Snowflake Connection Failed

**Symptoms**:
- "Unable to connect to Snowflake"
- Authentication errors
- Network timeout errors

**Solutions**:

1. **Verify connection**:
   ```bash
   docker-compose exec airflow-webserver airflow connections list | grep my_snowflake_conn
   ```

2. **Test connection**:
   ```bash
   docker-compose exec airflow-webserver airflow connections test my_snowflake_conn
   ```

3. **Check credentials**:
   ```bash
   docker-compose exec airflow-webserver env | grep SNOWFLAKE
   ```

4. **Verify Snowflake account**:
   - Check account identifier format: `account.region`
   - Verify user has permissions
   - Check warehouse is running
   - Verify database and schema exist

5. **Test manually**:
   ```python
   docker-compose exec airflow-webserver python
   >>> from snowflake.connector import connect
   >>> conn = connect(
   ...     account='your_account',
   ...     user='your_user',
   ...     password='your_password'
   ... )
   ```

### FMP API Connection Failed

**Symptoms**:
- "API key not found"
- "Invalid API key"
- HTTP 401/403 errors

**Solutions**:

1. **Verify API key variable**:
   ```bash
   docker-compose exec airflow-webserver airflow variables list | grep FMP_API_KEY
   ```

2. **Check API key validity**:
   ```bash
   curl "https://financialmodelingprep.com/stable/profile?symbol=AAPL&apikey=YOUR_KEY"
   ```

3. **Recreate variable**:
   ```bash
   docker-compose exec airflow-webserver airflow variables delete FMP_API_KEY
   docker-compose restart airflow-webserver
   ```

## Task Failures

### Task Stuck in "Running" State

**Symptoms**:
- Task shows as running but not progressing
- No recent log entries

**Solutions**:

1. **Check task logs**:
   - View logs in UI
   - Look for last log entry timestamp

2. **Check worker health**:
   ```bash
   docker-compose ps airflow-worker
   docker-compose logs airflow-worker
   ```

3. **Kill zombie task**:
   ```bash
   # Mark task as failed
   docker-compose exec airflow-scheduler airflow tasks clear fmp_stock_pipeline fetch_and_upload_to_s3 --yes
   ```

4. **Restart worker**:
   ```bash
   docker-compose restart airflow-worker
   ```

### Task Failing with Timeout

**Symptoms**:
- "Task exceeded execution_timeout"
- Task killed after specific duration

**Solutions**:

1. **Increase timeout**:
   ```python
   # In default_args
   'execution_timeout': timedelta(minutes=60)  # Increase from 30
   ```

2. **Optimize task**:
   - Reduce data volume
   - Add pagination
   - Parallelize operations

3. **Check external service**:
   - Verify API is responding
   - Check network latency
   - Monitor service health

### Task Failing with Memory Error

**Symptoms**:
- "MemoryError"
- "Killed" in logs
- Container OOM

**Solutions**:

1. **Increase container memory**:
   ```yaml
   # In docker-compose.yml
   services:
     airflow-worker:
       deploy:
         resources:
           limits:
             memory: 4G
   ```

2. **Optimize code**:
   - Process data in chunks
   - Use generators instead of lists
   - Clear variables after use

3. **Increase EC2 instance size**:
   - Upgrade from t2.large to t2.xlarge
   - Monitor memory usage

## Docker Issues

### Container Keeps Restarting

**Symptoms**:
- Container exits and restarts repeatedly
- "Restarting" status in `docker-compose ps`

**Solutions**:

1. **Check container logs**:
   ```bash
   docker-compose logs <service-name>
   ```

2. **Check health check**:
   ```bash
   docker inspect <container-id> | grep -A 10 Health
   ```

3. **Disable restart policy temporarily**:
   ```yaml
   # In docker-compose.yml
   restart: "no"  # Instead of "always"
   ```

4. **Check resource limits**:
   ```bash
   docker stats
   ```

### Volume Permission Issues

**Symptoms**:
- "Permission denied" errors
- Cannot write to mounted volumes

**Solutions**:

1. **Check AIRFLOW_UID**:
   ```bash
   echo $AIRFLOW_UID
   # Should be 50000 or your user ID
   ```

2. **Fix permissions**:
   ```bash
   sudo chown -R 50000:0 logs/ dags/ plugins/
   ```

3. **Run init container**:
   ```bash
   docker-compose up airflow-init
   ```

### Docker Compose Version Issues

**Symptoms**:
- "version is obsolete"
- Syntax errors in docker-compose.yml

**Solutions**:

1. **Check Docker Compose version**:
   ```bash
   docker-compose --version
   ```

2. **Upgrade Docker Compose**:
   ```bash
   sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

## Performance Issues

### Slow DAG Execution

**Symptoms**:
- Tasks taking longer than expected
- High task duration

**Solutions**:

1. **Profile task execution**:
   - Check task logs for timing
   - Identify bottlenecks

2. **Optimize queries**:
   - Add indexes to Snowflake tables
   - Use MERGE instead of INSERT
   - Batch operations

3. **Parallelize tasks**:
   - Use dynamic task mapping
   - Split large tasks into smaller ones

4. **Increase resources**:
   - Add more workers
   - Increase worker memory
   - Upgrade EC2 instance

### High Memory Usage

**Symptoms**:
- Containers using excessive memory
- System slowdown
- OOM kills

**Solutions**:

1. **Monitor memory**:
   ```bash
   docker stats
   ```

2. **Identify memory leaks**:
   - Check task logs
   - Profile Python code
   - Look for unclosed connections

3. **Optimize code**:
   - Use generators
   - Process in chunks
   - Clear large variables

4. **Increase memory limits**:
   ```yaml
   # In docker-compose.yml
   deploy:
     resources:
       limits:
         memory: 4G
   ```

### Database Performance Issues

**Symptoms**:
- Slow Airflow UI
- Task scheduling delays
- Database connection timeouts

**Solutions**:

1. **Check database size**:
   ```bash
   docker-compose exec postgres psql -U airflow -c "SELECT pg_size_pretty(pg_database_size('airflow'));"
   ```

2. **Clean old data**:
   ```bash
   docker-compose exec airflow-scheduler airflow db clean --clean-before-timestamp "2026-04-01"
   ```

3. **Optimize database**:
   ```bash
   docker-compose exec postgres psql -U airflow -c "VACUUM ANALYZE;"
   ```

4. **Upgrade to RDS** (production):
   - Use AWS RDS for PostgreSQL
   - Enable read replicas
   - Configure backups

## Getting Help

If you're still experiencing issues:

1. **Check logs thoroughly**:
   ```bash
   docker-compose logs --tail=100 -f
   ```

2. **Search GitHub issues**:
   - Check existing issues
   - Search for error messages

3. **Create new issue**:
   - Include error messages
   - Provide logs
   - Describe steps to reproduce

4. **Community resources**:
   - [Airflow Slack](https://apache-airflow-slack.herokuapp.com/)
   - [Stack Overflow](https://stackoverflow.com/questions/tagged/airflow)
   - [Airflow Documentation](https://airflow.apache.org/docs/)
