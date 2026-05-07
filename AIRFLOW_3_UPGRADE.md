# FMP Stock Data Pipeline - Airflow 3.2.1 Upgrade

## ✅ Updated to Airflow 3.2.1

The project has been upgraded to use **Apache Airflow 3.2.1**, the latest stable version.

### Key Changes in Airflow 3.2.1

#### New Architecture
- **API Server**: New dedicated service for API requests (replaces webserver for API)
- **DAG Processor**: Separate service for DAG parsing (improves performance)
- **Execution API**: New execution API server for better task execution

#### Services in Docker Compose
1. **airflow-apiserver** - API and Web UI (port 8080)
2. **airflow-scheduler** - Task scheduling
3. **airflow-dag-processor** - DAG parsing and processing
4. **airflow-worker** - Task execution (Celery)
5. **airflow-triggerer** - Deferred task handling
6. **postgres** - Metadata database (PostgreSQL 16)
7. **redis** - Message broker (Redis 7.2)

#### Environment Variable Changes
- `AIRFLOW__CORE__AUTH_MANAGER` - New auth manager configuration
- `AIRFLOW__API_AUTH__JWT_SECRET` - JWT authentication for API
- `AIRFLOW__CORE__EXECUTION_API_SERVER_URL` - Execution API endpoint
- `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN` - Updated database config key

#### Breaking Changes from 2.x
- Webserver replaced with API server for UI
- New auth manager system (FAB Auth Manager)
- Updated database connection format
- Separate DAG processor service

### Migration Notes

If you were using Airflow 2.x:

1. **Update environment variables** in `.env`:
   ```bash
   # Old (2.x)
   AIRFLOW__CORE__SQL_ALCHEMY_CONN=...
   AIRFLOW__WEBSERVER__SECRET_KEY=...
   
   # New (3.x)
   AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=...
   AIRFLOW__API_AUTH__JWT_SECRET=...
   AIRFLOW__CORE__AUTH_MANAGER=airflow.providers.fab.auth_manager.fab_auth_manager.FabAuthManager
   ```

2. **Database migration** will run automatically on first start

3. **Access UI** at http://localhost:8080 (same as before)

### Benefits of Airflow 3.2.1

- **Better Performance**: Separate DAG processor improves parsing speed
- **Improved Scalability**: Dedicated API server handles requests better
- **Enhanced Security**: New auth manager with JWT support
- **Modern Architecture**: Microservices-based design
- **Better Resource Management**: Services can be scaled independently

### Quick Start with Airflow 3.2.1

```bash
# 1. Update .env with new variables
cp .env.example .env
# Edit .env with your credentials

# 2. Start services
cd docker
docker-compose up -d

# 3. Access UI
# Open http://localhost:8080
# Login: airflow / airflow
```

### Service Health Checks

```bash
# Check all services
docker-compose ps

# API Server health
curl http://localhost:8080/api/v2/monitor/health

# Scheduler health
docker-compose exec airflow-scheduler curl http://localhost:8974/health
```

### Troubleshooting

**Issue**: Services not starting
- **Solution**: Ensure you have updated environment variables for Airflow 3.x

**Issue**: Database migration errors
- **Solution**: Clean start with `docker-compose down -v && docker-compose up -d`

**Issue**: Cannot access UI
- **Solution**: Check airflow-apiserver logs: `docker-compose logs airflow-apiserver`

### Documentation Updates

All documentation has been updated to reflect Airflow 3.2.1:
- README.md
- docs/architecture.md
- docs/deployment.md
- docker/docker-compose.yml
- Dockerfile
- requirements.txt

---

**Last Updated**: 2026-05-07
**Airflow Version**: 3.2.1
