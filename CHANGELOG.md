# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Production-grade project structure with proper folder organization
- Custom FMPHook for Financial Modeling Prep API integration
- Custom FMPToS3Operator for reusable data transfer operations
- Comprehensive Docker setup with docker-compose for easy deployment
- Environment-based configuration management
- Idempotent Snowflake MERGE operations to prevent duplicates
- Comprehensive documentation (architecture, deployment, development, troubleshooting)
- Pre-commit hooks for code quality
- Testing infrastructure with pytest
- CI/CD pipeline configuration
- Makefile for common development tasks
- Security policy and contributing guidelines
- AIRFLOW_3_UPGRADE.md guide for migration

### Changed
- **MAJOR**: Upgraded to Apache Airflow 3.2.1 from 2.8.1
- **BREAKING**: Replaced webserver with API server architecture
- **BREAKING**: Added separate DAG processor service
- **BREAKING**: Updated environment variables for Airflow 3.x compatibility
- Updated PostgreSQL from 13 to 16
- Updated authentication to use FAB Auth Manager
- Updated database connection configuration keys
- Refactored main DAG to use custom hooks and operators
- Externalized all configuration to environment variables
- Improved error handling and logging throughout the pipeline
- Enhanced data validation before Snowflake insertion
- Updated README with complete setup instructions

### Fixed
- Hardcoded S3 bucket name now uses environment variable
- Non-idempotent INSERT operations replaced with MERGE
- Missing error handling for API failures
- Exposed infrastructure details removed from documentation

### Security
- Comprehensive .gitignore to prevent committing sensitive files
- Environment variable template (.env.example) for secure configuration
- Secrets management via Airflow Variables and Connections
- Security policy documentation (SECURITY.md)
- JWT authentication for API server

## [1.0.0] - 2026-05-07

### Added
- Initial release of FMP Stock Data Pipeline
- Basic Airflow DAG for fetching stock data from FMP API
- S3 integration for data lake storage
- Snowflake integration for data warehousing
- SNS notifications for pipeline status
- Basic documentation and setup instructions

[Unreleased]: https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline/releases/tag/v1.0.0
