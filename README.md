# FMP Stock Data Pipeline

[![Python Version](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-3.2.1-blue.svg)](https://airflow.apache.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> Production-grade data pipeline for fetching stock market data from Financial Modeling Prep API, storing in AWS S3, and loading into Snowflake data warehouse.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Development](#development)
- [Deployment](#deployment)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)
- [Security](#security)
- [Contributing](#contributing)
- [License](#license)

## 🎯 Overview

This project implements an automated ETL pipeline that:
1. **Extracts** stock profile data from Financial Modeling Prep (FMP) API
2. **Transforms** and stores raw JSON data in AWS S3 data lake
3. **Loads** data into Snowflake data warehouse using idempotent MERGE operations
4. **Notifies** stakeholders via AWS SNS upon successful completion

The pipeline is orchestrated using Apache Airflow running in Docker containers, designed for production deployment on AWS EC2.

## 🏗️ Architecture

![Architecture Diagram](docs/diagrams/project-architecture.jpg)

### Components

- **Apache Airflow**: Workflow orchestration and scheduling (v3.2.1)
- **Financial Modeling Prep API**: Stock market data source
- **AWS S3**: Data lake for raw JSON storage
- **Snowflake**: Cloud data warehouse for analytics
- **AWS SNS**: Notification service
- **Docker**: Containerization platform
- **PostgreSQL**: Airflow metadata database (v16)
- **Redis**: Celery message broker (v7.2)

### Data Flow

```
FMP API → Airflow DAG → AWS S3 → Snowflake → SNS Notification
```

1. Airflow scheduler triggers daily DAG execution
2. Custom FMP operator fetches stock profiles for configured symbols
3. JSON data is uploaded to S3 with proper partitioning
4. Snowflake hook reads from S3 and performs MERGE operations
5. SNS notification sent with execution summary

## ✨ Features

### Production-Ready
- ✅ **Idempotent operations** - MERGE statements prevent duplicates
- ✅ **Error handling** - Comprehensive exception handling and retries
- ✅ **Data validation** - Schema validation before loading
- ✅ **Logging** - Detailed logging at every step
- ✅ **Monitoring** - Health checks and metrics

### Scalable & Maintainable
- ✅ **Custom hooks & operators** - Reusable components
- ✅ **Configuration management** - Environment-based config
- ✅ **Docker containerization** - Easy deployment
- ✅ **Modular architecture** - Separation of concerns
- ✅ **Testing infrastructure** - Unit and integration tests

### Secure
- ✅ **Secrets management** - No hardcoded credentials
- ✅ **IAM roles** - AWS best practices
- ✅ **Encrypted connections** - TLS/SSL for all services
- ✅ **Comprehensive .gitignore** - No sensitive data in repo

## 📦 Prerequisites

### Required Accounts & Services
- **AWS Account** with permissions for:
  - EC2 (compute)
  - S3 (storage)
  - SNS (notifications)
  - IAM (access management)
- **Snowflake Account** with:
  - Database and schema created
  - Warehouse configured
  - User with appropriate permissions
- **FMP API Key** - Get from [financialmodelingprep.com](https://financialmodelingprep.com/)

### Required Software
- **Docker** (20.10+)
- **Docker Compose** (2.0+)
- **Git**
- **Python** 3.9+ (for local development)
- **Make** (optional, for convenience commands)

### System Requirements
- **Memory**: 4GB minimum, 8GB recommended
- **CPU**: 2 cores minimum, 4 cores recommended
- **Disk**: 10GB free space minimum

## 🚀 Quick Start

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline.git
   cd fmp-ec2-docker-airflow-pipeline
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Configure environment variables**
   Edit `.env` and fill in your credentials:
   ```bash
   # Required variables
   FMP_API_KEY=your_fmp_api_key
   AWS_ACCESS_KEY_ID=your_aws_access_key
   AWS_SECRET_ACCESS_KEY=your_aws_secret_key
   S3_BUCKET_NAME=your-s3-bucket-name
   SNOWFLAKE_ACCOUNT=your_account.region
   SNOWFLAKE_USER=your_user
   SNOWFLAKE_PASSWORD=your_password
   SNS_TOPIC_ARN=arn:aws:sns:region:account:topic
   ```

4. **Generate Airflow secrets**
   ```bash
   # Generate Fernet key
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   
   # Generate JWT secret
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   Add these to `.env` as `AIRFLOW__CORE__FERNET_KEY` and `AIRFLOW__API_AUTH__JWT_SECRET`

5. **Start the services**
   ```bash
   cd docker
   docker-compose up -d
   ```

6. **Access Airflow UI**
   - URL: http://localhost:8080
   - Username: `airflow`
   - Password: `airflow`

7. **Trigger the DAG**
   - Navigate to DAGs page
   - Find `fmp_stock_pipeline`
   - Click the play button to trigger manually

### Production Deployment

See [Deployment Guide](docs/deployment.md) for detailed EC2 deployment instructions.

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `FMP_API_KEY` | Financial Modeling Prep API key | Yes | - |
| `FMP_SYMBOLS` | Comma-separated stock symbols | No | `AAPL,MSFT,GOOGL,AMZN,TSLA` |
| `AWS_ACCESS_KEY_ID` | AWS access key | Yes | - |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key | Yes | - |
| `AWS_DEFAULT_REGION` | AWS region | No | `us-west-2` |
| `S3_BUCKET_NAME` | S3 bucket for data storage | Yes | - |
| `S3_PREFIX` | S3 key prefix | No | `raw/` |
| `SNOWFLAKE_ACCOUNT` | Snowflake account identifier | Yes | - |
| `SNOWFLAKE_USER` | Snowflake username | Yes | - |
| `SNOWFLAKE_PASSWORD` | Snowflake password | Yes | - |
| `SNOWFLAKE_DATABASE` | Snowflake database name | No | `FMP_DB` |
| `SNOWFLAKE_SCHEMA` | Snowflake schema name | No | `FMP_schema` |
| `SNOWFLAKE_WAREHOUSE` | Snowflake warehouse name | No | `COMPUTE_WH` |
| `SNOWFLAKE_ROLE` | Snowflake role | Yes | - |
| `SNOWFLAKE_TABLE` | Snowflake table name | No | `STOCK_PROFILES` |
| `SNS_TOPIC_ARN` | AWS SNS topic ARN | Yes | - |

### Airflow Connections

The pipeline requires two Airflow connections:

#### AWS S3 Connection (`my_s3_conn`)
- **Connection Type**: Amazon Web Services
- **Login**: AWS Access Key ID
- **Password**: AWS Secret Access Key
- **Extra**: `{"region_name": "us-west-2"}`

#### Snowflake Connection (`my_snowflake_conn`)
- **Connection Type**: Snowflake
- **Login**: Snowflake username
- **Password**: Snowflake password
- **Schema**: Your schema name
- **Extra**: 
  ```json
  {
    "account": "your_account.region",
    "warehouse": "COMPUTE_WH",
    "database": "FMP_DB",
    "role": "your_role",
    "region": "us-west-2"
  }
  ```

**Note**: Connections are automatically created from environment variables by the entrypoint script.

### Airflow Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `FMP_API_KEY` | FMP API key | Yes |
| `SNS_TOPIC_ARN` | SNS topic ARN | Yes |

**Note**: Variables are automatically created from environment variables by the entrypoint script.

## 💻 Development

### Project Structure

```
fmp-ec2-docker-airflow-pipeline/
├── dags/                       # Airflow DAGs
│   ├── config/                 # DAG configuration
│   └── fmp_stock_pipeline.py   # Main DAG
├── plugins/                    # Custom Airflow plugins
│   ├── hooks/                  # Custom hooks
│   │   └── fmp_hook.py
│   └── operators/              # Custom operators
│       └── fmp_operator.py
├── tests/                      # Test suite
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   └── fixtures/               # Test fixtures
├── docker/                     # Docker configuration
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── docker-compose.dev.yml
│   └── entrypoint.sh
├── scripts/                    # Utility scripts
│   ├── setup/                  # Setup scripts
│   ├── deploy/                 # Deployment scripts
│   └── utils/                  # Utility scripts
├── config/                     # Configuration files
├── docs/                       # Documentation
├── monitoring/                 # Monitoring configuration
├── infrastructure/             # Infrastructure as Code
├── .env.example                # Environment template
├── requirements.txt            # Production dependencies
├── requirements-dev.txt        # Development dependencies
└── requirements-test.txt       # Testing dependencies
```

### Setup Development Environment

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   pip install -r requirements-test.txt
   ```

3. **Install pre-commit hooks**
   ```bash
   pre-commit install
   ```

### Running Tests

```bash
# Run all tests
pytest

# Run unit tests only
pytest tests/unit/

# Run integration tests only
pytest tests/integration/

# Run with coverage
pytest --cov=dags --cov=plugins --cov-report=html
```

### Code Quality

```bash
# Format code
black dags/ plugins/ tests/

# Sort imports
isort dags/ plugins/ tests/

# Lint code
flake8 dags/ plugins/ tests/
pylint dags/ plugins/ tests/

# Type checking
mypy dags/ plugins/ tests/
```

## 🚢 Deployment

### EC2 Deployment

1. **Launch EC2 Instance**
   - Instance type: `t2.large` or larger
   - Storage: 16GB minimum
   - Security group: Allow inbound on ports 22 (SSH) and 8080 (Airflow UI)

2. **SSH into EC2**
   ```bash
   ssh -i "your-key-pair.pem" ec2-user@your-ec2-instance.compute-1.amazonaws.com -L 8080:localhost:8080
   ```

3. **Install Docker**
   ```bash
   sudo yum update -y
   sudo yum install -y docker
   sudo systemctl start docker
   sudo usermod -aG docker $USER
   newgrp docker
   ```

4. **Install Docker Compose**
   ```bash
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

5. **Clone and configure**
   ```bash
   git clone https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline.git
   cd fmp-ec2-docker-airflow-pipeline
   cp .env.example .env
   # Edit .env with your credentials
   ```

6. **Start services**
   ```bash
   cd docker
   docker-compose up -d
   ```

7. **Access Airflow**
   - Open http://localhost:8080 in your browser (via SSH tunnel)
   - Login with default credentials

For detailed deployment instructions, see [Deployment Guide](docs/deployment.md).

## 📊 Monitoring

### Health Checks

All services include health checks:
- **Airflow Webserver**: http://localhost:8080/health
- **Airflow Scheduler**: Automatic health check
- **PostgreSQL**: Connection check
- **Redis**: Ping check

### Logs

View logs for specific services:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f airflow-scheduler
docker-compose logs -f airflow-webserver
```

### Metrics

- DAG execution metrics available in Airflow UI
- Task duration and success rates
- Custom metrics logged in task output

## 🔧 Troubleshooting

### Common Issues

**Issue**: Airflow webserver not starting
- **Solution**: Check logs with `docker-compose logs airflow-webserver`
- Ensure ports are not already in use
- Verify environment variables are set correctly

**Issue**: DAG not appearing in UI
- **Solution**: Check for Python syntax errors in DAG file
- Verify DAG file is in the `dags/` directory
- Check scheduler logs for import errors

**Issue**: Connection to AWS/Snowflake fails
- **Solution**: Verify credentials in `.env` file
- Check Airflow connections are configured correctly
- Test network connectivity from container

For more troubleshooting tips, see [Troubleshooting Guide](docs/troubleshooting.md).

## 🔒 Security

### Best Practices

- ✅ Never commit `.env` files or credentials
- ✅ Use IAM roles instead of access keys when possible
- ✅ Rotate credentials regularly
- ✅ Enable MFA for AWS and Snowflake accounts
- ✅ Use least privilege principle for permissions
- ✅ Enable encryption at rest and in transit
- ✅ Regularly update dependencies

### Vulnerability Reporting

If you discover a security vulnerability, please see our [Security Policy](SECURITY.md) for reporting instructions.

## 🤝 Contributing

Contributions are welcome! Please see [Contributing Guidelines](CONTRIBUTING.md) for details.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support

- **Documentation**: See `docs/` directory
- **Issues**: Open an issue on GitHub
- **Questions**: Start a discussion on GitHub

## 🙏 Acknowledgments

- [Apache Airflow](https://airflow.apache.org/) - Workflow orchestration
- [Financial Modeling Prep](https://financialmodelingprep.com/) - Stock market data API
- [AWS](https://aws.amazon.com/) - Cloud infrastructure
- [Snowflake](https://www.snowflake.com/) - Data warehouse

---

**Built with ❤️ for production data pipelines**
