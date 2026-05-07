# Deployment Guide

This guide provides step-by-step instructions for deploying the FMP Stock Data Pipeline to production.

## Table of Contents

- [Prerequisites](#prerequisites)
- [AWS Infrastructure Setup](#aws-infrastructure-setup)
- [EC2 Instance Configuration](#ec2-instance-configuration)
- [Application Deployment](#application-deployment)
- [Post-Deployment Verification](#post-deployment-verification)
- [Rollback Procedures](#rollback-procedures)

## Prerequisites

### Required Accounts

- ✅ AWS account with appropriate permissions
- ✅ Snowflake account with database and warehouse
- ✅ Financial Modeling Prep API key
- ✅ GitHub account (for code repository)

### Required Tools

- ✅ AWS CLI configured with credentials
- ✅ SSH client
- ✅ Git

### Required Permissions

**AWS IAM Permissions**:
- EC2: Launch instances, manage security groups
- S3: Create buckets, upload/download objects
- SNS: Create topics, publish messages
- IAM: Create roles and policies (optional)

**Snowflake Permissions**:
- CREATE DATABASE
- CREATE SCHEMA
- CREATE TABLE
- INSERT, UPDATE, SELECT on tables
- USAGE on warehouse

## AWS Infrastructure Setup

### Step 1: Create S3 Bucket

```bash
# Create S3 bucket
aws s3 mb s3://your-fmp-pipeline-bucket --region us-west-2

# Enable versioning (recommended)
aws s3api put-bucket-versioning \
    --bucket your-fmp-pipeline-bucket \
    --versioning-configuration Status=Enabled

# Enable encryption
aws s3api put-bucket-encryption \
    --bucket your-fmp-pipeline-bucket \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }'
```

### Step 2: Create SNS Topic

```bash
# Create SNS topic
aws sns create-topic --name fmp-pipeline-notifications --region us-west-2

# Subscribe email to topic
aws sns subscribe \
    --topic-arn arn:aws:sns:us-west-2:YOUR_ACCOUNT_ID:fmp-pipeline-notifications \
    --protocol email \
    --notification-endpoint your-email@example.com

# Confirm subscription via email
```

### Step 3: Create IAM Role (Optional but Recommended)

```bash
# Create IAM role for EC2
aws iam create-role \
    --role-name FMPPipelineEC2Role \
    --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "ec2.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }'

# Attach policies
aws iam attach-role-policy \
    --role-name FMPPipelineEC2Role \
    --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

aws iam attach-role-policy \
    --role-name FMPPipelineEC2Role \
    --policy-arn arn:aws:iam::aws:policy/AmazonSNSFullAccess

# Create instance profile
aws iam create-instance-profile --instance-profile-name FMPPipelineEC2Profile

# Add role to instance profile
aws iam add-role-to-instance-profile \
    --instance-profile-name FMPPipelineEC2Profile \
    --role-name FMPPipelineEC2Role
```

### Step 4: Create Security Group

```bash
# Create security group
aws ec2 create-security-group \
    --group-name fmp-pipeline-sg \
    --description "Security group for FMP pipeline" \
    --region us-west-2

# Allow SSH (restrict to your IP)
aws ec2 authorize-security-group-ingress \
    --group-name fmp-pipeline-sg \
    --protocol tcp \
    --port 22 \
    --cidr YOUR_IP_ADDRESS/32

# Allow Airflow UI (optional, for debugging)
aws ec2 authorize-security-group-ingress \
    --group-name fmp-pipeline-sg \
    --protocol tcp \
    --port 8080 \
    --cidr YOUR_IP_ADDRESS/32
```

## EC2 Instance Configuration

### Step 1: Launch EC2 Instance

**Via AWS Console**:
1. Navigate to EC2 Dashboard
2. Click "Launch Instance"
3. Choose Amazon Linux 2 AMI
4. Select instance type: **t2.large** (minimum)
5. Configure instance:
   - Network: Default VPC
   - IAM role: FMPPipelineEC2Profile (if created)
6. Add storage: **16 GB** minimum
7. Add tags: Name=fmp-pipeline
8. Select security group: fmp-pipeline-sg
9. Review and launch
10. Create or select key pair
11. Launch instance

**Via AWS CLI**:
```bash
aws ec2 run-instances \
    --image-id ami-0c55b159cbfafe1f0 \
    --instance-type t2.large \
    --key-name your-key-pair \
    --security-groups fmp-pipeline-sg \
    --iam-instance-profile Name=FMPPipelineEC2Profile \
    --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":16}}]' \
    --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=fmp-pipeline}]'
```

### Step 2: Connect to EC2 Instance

```bash
# Get instance public DNS
aws ec2 describe-instances \
    --filters "Name=tag:Name,Values=fmp-pipeline" \
    --query "Reservations[0].Instances[0].PublicDnsName" \
    --output text

# SSH into instance with port forwarding
ssh -i "your-key-pair.pem" ec2-user@your-ec2-instance.compute-1.amazonaws.com -L 8080:localhost:8080
```

### Step 3: Install Docker

```bash
# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker

# Add user to docker group
sudo usermod -aG docker $USER

# Apply group changes
newgrp docker

# Verify Docker installation
docker --version
```

### Step 4: Install Docker Compose

```bash
# Download Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

# Make executable
sudo chmod +x /usr/local/bin/docker-compose

# Verify installation
docker-compose --version
```

### Step 5: Install Git

```bash
# Install Git
sudo yum install -y git

# Verify installation
git --version
```

## Application Deployment

### Step 1: Clone Repository

```bash
# Clone repository
git clone https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline.git

# Navigate to project directory
cd fmp-ec2-docker-airflow-pipeline
```

### Step 2: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit environment file
nano .env
```

**Required Configuration**:
```bash
# Airflow
AIRFLOW_UID=50000
AIRFLOW__CORE__FERNET_KEY=<generate-with-python>
AIRFLOW__API_AUTH__JWT_SECRET=<generate-with-python>
AIRFLOW__CORE__AUTH_MANAGER=airflow.providers.fab.auth_manager.fab_auth_manager.FabAuthManager

# Admin User
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=airflow

# FMP API
FMP_API_KEY=your_fmp_api_key
FMP_SYMBOLS=AAPL,MSFT,GOOGL,AMZN,TSLA

# AWS
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_DEFAULT_REGION=us-west-2
S3_BUCKET_NAME=your-fmp-pipeline-bucket
S3_PREFIX=raw/

# Snowflake
SNOWFLAKE_ACCOUNT=your_account.region
SNOWFLAKE_USER=your_user
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_DATABASE=FMP_DB
SNOWFLAKE_SCHEMA=FMP_schema
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_ROLE=your_role
SNOWFLAKE_TABLE=STOCK_PROFILES

# SNS
SNS_TOPIC_ARN=arn:aws:sns:us-west-2:YOUR_ACCOUNT_ID:fmp-pipeline-notifications
```

**Generate Secrets**:
```bash
# Generate Fernet key
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Generate JWT secret
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Step 3: Create Snowflake Objects

```sql
-- Connect to Snowflake and run these commands

-- Create database
CREATE DATABASE IF NOT EXISTS FMP_DB;

-- Create schema
CREATE SCHEMA IF NOT EXISTS FMP_DB.FMP_schema;

-- Create table
CREATE TABLE IF NOT EXISTS FMP_DB.FMP_schema.STOCK_PROFILES (
    SYMBOL VARCHAR(10),
    PROFILE VARIANT,
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create or replace the table with proper structure
CREATE OR REPLACE TABLE FMP_DB.FMP_schema.STOCK_PROFILES (
    SYMBOL VARCHAR(10) PRIMARY KEY,
    PROFILE VARIANT,
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
```

### Step 4: Start Services

```bash
# Navigate to docker directory
cd docker

# Start services in detached mode
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### Step 5: Wait for Initialization

```bash
# Monitor initialization
docker-compose logs -f airflow-init

# Wait for message: "Airflow initialization completed!"
```

## Post-Deployment Verification

### Step 1: Access Airflow UI

1. Open browser and navigate to http://localhost:8080
2. Login with credentials:
   - Username: `airflow`
   - Password: `airflow` (or from .env)

### Step 2: Verify DAG

1. Check that `fmp_stock_pipeline` DAG appears in the list
2. Verify DAG is not paused (toggle should be green)
3. Check for any import errors

### Step 3: Verify Connections

```bash
# Access Airflow CLI
docker-compose exec airflow-webserver airflow connections list

# Should see:
# - my_s3_conn
# - my_snowflake_conn
```

### Step 4: Verify Variables

```bash
# List variables
docker-compose exec airflow-webserver airflow variables list

# Should see:
# - FMP_API_KEY
# - SNS_TOPIC_ARN
```

### Step 5: Test DAG Execution

1. In Airflow UI, click on `fmp_stock_pipeline`
2. Click the play button (▶) to trigger manually
3. Monitor task execution in Graph view
4. Check task logs for any errors
5. Verify data in S3 bucket
6. Verify data in Snowflake table
7. Check for SNS notification email

### Step 6: Verify Data

**Check S3**:
```bash
aws s3 ls s3://your-fmp-pipeline-bucket/raw/
```

**Check Snowflake**:
```sql
SELECT * FROM FMP_DB.FMP_schema.STOCK_PROFILES;
```

## Rollback Procedures

### Rollback Application

```bash
# Stop services
docker-compose down

# Checkout previous version
git checkout <previous-commit-hash>

# Restart services
docker-compose up -d
```

### Rollback Data

**S3 Data**:
```bash
# List versions
aws s3api list-object-versions --bucket your-fmp-pipeline-bucket --prefix raw/

# Restore specific version
aws s3api copy-object \
    --copy-source your-fmp-pipeline-bucket/raw/AAPL.json?versionId=<version-id> \
    --bucket your-fmp-pipeline-bucket \
    --key raw/AAPL.json
```

**Snowflake Data**:
```sql
-- Use time travel to restore
CREATE OR REPLACE TABLE FMP_DB.FMP_schema.STOCK_PROFILES
CLONE FMP_DB.FMP_schema.STOCK_PROFILES AT(TIMESTAMP => '2026-05-07 10:00:00'::TIMESTAMP_NTZ);
```

## Maintenance

### Update Application

```bash
# Pull latest changes
git pull origin main

# Rebuild containers
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f airflow-scheduler
docker-compose logs -f airflow-webserver
docker-compose logs -f airflow-worker
```

### Restart Services

```bash
# Restart all services
docker-compose restart

# Restart specific service
docker-compose restart airflow-scheduler
```

### Stop Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes data)
docker-compose down -v
```

## Troubleshooting

See [Troubleshooting Guide](troubleshooting.md) for common issues and solutions.

## Security Checklist

Before going to production:

- [ ] Change default Airflow admin password
- [ ] Restrict security group to specific IPs
- [ ] Enable S3 bucket encryption
- [ ] Enable S3 bucket versioning
- [ ] Use IAM roles instead of access keys
- [ ] Rotate all credentials
- [ ] Enable CloudWatch logging
- [ ] Set up monitoring and alerts
- [ ] Review IAM policies (least privilege)
- [ ] Enable MFA for AWS account
- [ ] Enable MFA for Snowflake account
- [ ] Review Snowflake network policies
- [ ] Set up backup procedures
- [ ] Document disaster recovery plan

## Next Steps

- Set up monitoring dashboards
- Configure alerting
- Implement automated backups
- Set up CI/CD pipeline
- Add more data sources
- Implement data quality checks
