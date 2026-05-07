# Development Guide

This guide provides instructions for setting up a local development environment and contributing to the FMP Stock Data Pipeline project.

## Table of Contents

- [Local Setup](#local-setup)
- [Project Structure](#project-structure)
- [Development Workflow](#development-workflow)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Git Workflow](#git-workflow)
- [Debugging](#debugging)

## Local Setup

### Prerequisites

- Python 3.9 or higher
- Docker and Docker Compose
- Git
- Code editor (VS Code, PyCharm, etc.)

### Step 1: Clone Repository

```bash
git clone https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline.git
cd fmp-ec2-docker-airflow-pipeline
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt

# Install testing dependencies
pip install -r requirements-test.txt
```

### Step 4: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# Use test/development credentials, not production
```

### Step 5: Install Pre-commit Hooks

```bash
# Install pre-commit
pip install pre-commit

# Install git hooks
pre-commit install

# Run against all files (optional)
pre-commit run --all-files
```

### Step 6: Start Development Environment

```bash
# Navigate to docker directory
cd docker

# Start services with development overrides
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# View logs
docker-compose logs -f
```

### Step 7: Access Airflow UI

- URL: http://localhost:8080
- Username: `airflow`
- Password: `airflow`

## Project Structure

```
fmp-ec2-docker-airflow-pipeline/
├── dags/                           # Airflow DAGs
│   ├── __init__.py
│   ├── config/                     # DAG configuration
│   │   ├── __init__.py
│   │   └── dag_config.py
│   └── fmp_stock_pipeline.py       # Main DAG
│
├── plugins/                        # Custom Airflow plugins
│   ├── __init__.py
│   ├── hooks/                      # Custom hooks
│   │   ├── __init__.py
│   │   └── fmp_hook.py
│   ├── operators/                  # Custom operators
│   │   ├── __init__.py
│   │   └── fmp_operator.py
│   └── sensors/                    # Custom sensors
│       └── __init__.py
│
├── tests/                          # Test suite
│   ├── __init__.py
│   ├── unit/                       # Unit tests
│   │   ├── __init__.py
│   │   ├── test_fmp_hook.py
│   │   ├── test_fmp_operator.py
│   │   └── test_dag_validation.py
│   ├── integration/                # Integration tests
│   │   ├── __init__.py
│   │   ├── test_s3_integration.py
│   │   └── test_snowflake_integration.py
│   └── fixtures/                   # Test fixtures
│       ├── __init__.py
│       └── sample_fmp_response.json
│
├── docker/                         # Docker configuration
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── docker-compose.dev.yml
│   └── entrypoint.sh
│
├── scripts/                        # Utility scripts
│   ├── setup/                      # Setup scripts
│   ├── deploy/                     # Deployment scripts
│   └── utils/                      # Utility scripts
│
├── config/                         # Configuration files
├── docs/                           # Documentation
├── monitoring/                     # Monitoring configuration
└── infrastructure/                 # Infrastructure as Code
```

## Development Workflow

### Making Changes

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**
   - Edit code in `dags/`, `plugins/`, or `tests/`
   - Follow coding standards (see below)

3. **Test your changes**
   ```bash
   # Run tests
   pytest
   
   # Run specific test file
   pytest tests/unit/test_fmp_hook.py
   
   # Run with coverage
   pytest --cov=dags --cov=plugins
   ```

4. **Format and lint**
   ```bash
   # Format code
   black dags/ plugins/ tests/
   
   # Sort imports
   isort dags/ plugins/ tests/
   
   # Lint
   flake8 dags/ plugins/ tests/
   pylint dags/ plugins/ tests/
   ```

5. **Commit changes**
   ```bash
   git add .
   git commit -m "feat: add new feature"
   ```

6. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

### Hot Reload in Development

The development Docker Compose configuration mounts source code as volumes, enabling hot reload:

- Changes to DAG files are picked up automatically
- Changes to plugins require Airflow restart
- Changes to configuration require container restart

```bash
# Restart specific service
docker-compose restart airflow-scheduler

# Restart all services
docker-compose restart
```

## Coding Standards

### Python Style Guide

Follow PEP 8 with these specifics:

- **Line length**: 100 characters (not 79)
- **Indentation**: 4 spaces
- **Quotes**: Double quotes for strings
- **Imports**: Organized by stdlib, third-party, local

### Code Formatting

Use **Black** for automatic formatting:

```bash
black dags/ plugins/ tests/
```

Configuration in `pyproject.toml`:
```toml
[tool.black]
line-length = 100
target-version = ['py39']
```

### Import Sorting

Use **isort** for import organization:

```bash
isort dags/ plugins/ tests/
```

Configuration in `pyproject.toml`:
```toml
[tool.isort]
profile = "black"
line_length = 100
```

### Linting

Use **flake8** and **pylint**:

```bash
# Flake8
flake8 dags/ plugins/ tests/

# Pylint
pylint dags/ plugins/ tests/
```

### Type Hints

Use type hints for all function signatures:

```python
from typing import Dict, List, Optional

def get_profiles(symbols: List[str]) -> Dict[str, Dict]:
    """Fetch profiles for multiple symbols"""
    pass
```

### Docstrings

Use Google-style docstrings:

```python
def fetch_data(symbol: str, api_key: str) -> Dict:
    """
    Fetch company profile from FMP API
    
    Args:
        symbol: Stock symbol (e.g., 'AAPL')
        api_key: FMP API key
        
    Returns:
        Company profile data as dictionary
        
    Raises:
        AirflowException: If API request fails
    """
    pass
```

### Naming Conventions

- **Functions/methods**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private methods**: `_leading_underscore`
- **DAG IDs**: `snake_case`
- **Task IDs**: `snake_case`

## Testing Guidelines

### Test Structure

```
tests/
├── unit/           # Fast, isolated tests
├── integration/    # Tests with external services
└── fixtures/       # Test data
```

### Writing Unit Tests

```python
import pytest
from unittest.mock import Mock, patch
from plugins.hooks.fmp_hook import FMPHook

class TestFMPHook:
    """Test suite for FMPHook"""
    
    @patch('plugins.hooks.fmp_hook.Variable.get')
    def test_get_api_key(self, mock_variable):
        """Test API key retrieval"""
        mock_variable.return_value = "test_key"
        
        hook = FMPHook()
        api_key = hook._get_api_key()
        
        assert api_key == "test_key"
        mock_variable.assert_called_once_with("FMP_API_KEY")
```

### Writing Integration Tests

```python
import pytest
from moto import mock_s3
import boto3
from plugins.operators.fmp_operator import FMPToS3Operator

@mock_s3
class TestS3Integration:
    """Integration tests with S3"""
    
    def test_upload_to_s3(self):
        """Test S3 upload functionality"""
        # Setup mock S3
        s3 = boto3.client('s3', region_name='us-west-2')
        s3.create_bucket(
            Bucket='test-bucket',
            CreateBucketConfiguration={'LocationConstraint': 'us-west-2'}
        )
        
        # Test operator
        # ... test code ...
```

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_fmp_hook.py

# Run specific test
pytest tests/unit/test_fmp_hook.py::TestFMPHook::test_get_api_key

# Run with coverage
pytest --cov=dags --cov=plugins --cov-report=html

# Run with verbose output
pytest -v

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/
```

### Test Coverage

Aim for:
- **Overall**: 80%+ coverage
- **Critical paths**: 100% coverage
- **Hooks/Operators**: 90%+ coverage

View coverage report:
```bash
pytest --cov=dags --cov=plugins --cov-report=html
open htmlcov/index.html
```

## Git Workflow

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples**:
```
feat(dag): add data validation task

Add validation task to check data quality before loading to Snowflake.
Includes schema validation and null checks.

Closes #123
```

```
fix(hook): handle API rate limiting

Add exponential backoff when FMP API returns 429 status.
Prevents pipeline failures during high-traffic periods.
```

### Branch Naming

- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation updates
- `refactor/description` - Code refactoring
- `test/description` - Test additions/updates

### Pull Request Process

1. Create feature branch
2. Make changes and commit
3. Push to GitHub
4. Create pull request
5. Wait for CI checks to pass
6. Request review
7. Address feedback
8. Merge when approved

## Debugging

### Debugging DAGs

**Check DAG import errors**:
```bash
docker-compose exec airflow-scheduler airflow dags list
```

**Test DAG parsing**:
```bash
docker-compose exec airflow-scheduler python /opt/airflow/dags/fmp_stock_pipeline.py
```

**Check task logs**:
- Via UI: DAG → Task → Logs
- Via CLI:
  ```bash
  docker-compose exec airflow-scheduler airflow tasks test fmp_stock_pipeline fetch_and_upload_to_s3 2026-05-07
  ```

### Debugging Hooks/Operators

**Interactive Python shell**:
```bash
docker-compose exec airflow-scheduler python
```

```python
from plugins.hooks.fmp_hook import FMPHook

hook = FMPHook()
profile = hook.get_company_profile("AAPL")
print(profile)
```

**Add breakpoints** (with ipdb):
```python
import ipdb; ipdb.set_trace()
```

### Debugging Connections

**List connections**:
```bash
docker-compose exec airflow-webserver airflow connections list
```

**Test connection**:
```bash
docker-compose exec airflow-webserver airflow connections test my_s3_conn
```

**Export connection**:
```bash
docker-compose exec airflow-webserver airflow connections export connections.json
```

### Common Issues

**Issue**: DAG not appearing in UI
- Check for Python syntax errors
- Check DAG file is in `dags/` directory
- Check scheduler logs for import errors

**Issue**: Task failing with import error
- Verify plugin is in `plugins/` directory
- Check `__init__.py` files exist
- Restart scheduler after plugin changes

**Issue**: Connection not found
- Verify connection ID matches code
- Check connection is created in Airflow
- Verify credentials are correct

## IDE Setup

### VS Code

Recommended extensions:
- Python
- Pylance
- Docker
- GitLens

Settings (`.vscode/settings.json`):
```json
{
    "python.linting.enabled": true,
    "python.linting.flake8Enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black",
    "editor.formatOnSave": true,
    "python.testing.pytestEnabled": true
}
```

### PyCharm

1. Configure Python interpreter to use virtual environment
2. Enable Black formatter
3. Configure pytest as test runner
4. Enable type checking

## Resources

- [Airflow Best Practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- [Python Style Guide (PEP 8)](https://pep8.org/)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [Pytest Documentation](https://docs.pytest.org/)
