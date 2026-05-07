# Contributing to FMP Stock Data Pipeline

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to the project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Process](#development-process)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Testing Requirements](#testing-requirements)
- [Documentation](#documentation)
- [Community](#community)

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors, regardless of experience level, gender, gender identity and expression, sexual orientation, disability, personal appearance, body size, race, ethnicity, age, religion, or nationality.

### Our Standards

**Positive behavior includes**:
- Using welcoming and inclusive language
- Being respectful of differing viewpoints and experiences
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

**Unacceptable behavior includes**:
- Trolling, insulting/derogatory comments, and personal or political attacks
- Public or private harassment
- Publishing others' private information without explicit permission
- Other conduct which could reasonably be considered inappropriate

## Getting Started

### Prerequisites

Before contributing, ensure you have:
- Python 3.9 or higher
- Docker and Docker Compose
- Git
- A GitHub account

### Setting Up Development Environment

1. **Fork the repository**
   ```bash
   # Click "Fork" button on GitHub
   ```

2. **Clone your fork**
   ```bash
   git clone https://github.com/YOUR_USERNAME/fmp-ec2-docker-airflow-pipeline.git
   cd fmp-ec2-docker-airflow-pipeline
   ```

3. **Add upstream remote**
   ```bash
   git remote add upstream https://github.com/ORIGINAL_OWNER/fmp-ec2-docker-airflow-pipeline.git
   ```

4. **Set up development environment**
   ```bash
   make dev-setup
   ```

5. **Start development services**
   ```bash
   make start-dev
   ```

## Development Process

### 1. Choose an Issue

- Browse [open issues](https://github.com/yourusername/fmp-ec2-docker-airflow-pipeline/issues)
- Look for issues labeled `good first issue` or `help wanted`
- Comment on the issue to let others know you're working on it

### 2. Create a Branch

```bash
# Update your fork
git checkout main
git pull upstream main

# Create feature branch
git checkout -b feature/your-feature-name
```

Branch naming conventions:
- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation updates
- `refactor/description` - Code refactoring
- `test/description` - Test additions/updates

### 3. Make Changes

- Write clean, readable code
- Follow coding standards (see below)
- Add tests for new functionality
- Update documentation as needed
- Keep commits focused and atomic

### 4. Test Your Changes

```bash
# Run all tests
make test

# Run code quality checks
make quality

# Run specific tests
pytest tests/unit/test_your_feature.py
```

### 5. Commit Your Changes

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```bash
git add .
git commit -m "feat: add new feature description"
```

Commit message format:
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, no logic change)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks
- `perf`: Performance improvements

**Examples**:
```
feat(dag): add data validation task

Add validation task to check data quality before loading to Snowflake.
Includes schema validation and null checks.

Closes #123
```

```
fix(hook): handle API rate limiting correctly

Add exponential backoff when FMP API returns 429 status.
Prevents pipeline failures during high-traffic periods.

Fixes #456
```

### 6. Push to Your Fork

```bash
git push origin feature/your-feature-name
```

### 7. Create Pull Request

1. Go to your fork on GitHub
2. Click "New Pull Request"
3. Select your feature branch
4. Fill out the PR template
5. Submit the pull request

## Pull Request Process

### PR Requirements

Before submitting a PR, ensure:

- [ ] Code follows project coding standards
- [ ] All tests pass (`make test`)
- [ ] Code is properly formatted (`make format`)
- [ ] Linting passes (`make lint`)
- [ ] Type checking passes (`make type-check`)
- [ ] Documentation is updated
- [ ] Commit messages follow conventions
- [ ] PR description is clear and complete

### PR Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe testing performed

## Checklist
- [ ] Tests pass
- [ ] Code formatted
- [ ] Documentation updated
- [ ] No breaking changes (or documented)
```

### Review Process

1. **Automated Checks**: CI pipeline runs automatically
2. **Code Review**: Maintainers review your code
3. **Feedback**: Address any requested changes
4. **Approval**: Once approved, PR will be merged
5. **Merge**: Maintainer merges your PR

### After Your PR is Merged

1. Delete your feature branch
   ```bash
   git branch -d feature/your-feature-name
   git push origin --delete feature/your-feature-name
   ```

2. Update your fork
   ```bash
   git checkout main
   git pull upstream main
   git push origin main
   ```

## Coding Standards

### Python Style

- Follow [PEP 8](https://pep8.org/)
- Use [Black](https://black.readthedocs.io/) for formatting
- Line length: 100 characters
- Use type hints for all functions
- Write docstrings for all public functions/classes

### Code Quality Tools

```bash
# Format code
black dags/ plugins/ tests/

# Sort imports
isort dags/ plugins/ tests/

# Lint code
flake8 dags/ plugins/ tests/
pylint dags/ plugins/ tests/

# Type check
mypy dags/ plugins/ tests/
```

### Naming Conventions

- **Functions/methods**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private methods**: `_leading_underscore`
- **DAG IDs**: `snake_case`
- **Task IDs**: `snake_case`

### Documentation

- Use Google-style docstrings
- Include type hints
- Document parameters, returns, and exceptions
- Add examples for complex functions

Example:
```python
def fetch_data(symbol: str, api_key: str) -> Dict[str, Any]:
    """
    Fetch company profile from FMP API
    
    Args:
        symbol: Stock symbol (e.g., 'AAPL')
        api_key: FMP API key
        
    Returns:
        Company profile data as dictionary
        
    Raises:
        AirflowException: If API request fails
        
    Example:
        >>> data = fetch_data('AAPL', 'your_api_key')
        >>> print(data['symbol'])
        'AAPL'
    """
    pass
```

## Testing Requirements

### Test Coverage

- Aim for 80%+ overall coverage
- 100% coverage for critical paths
- 90%+ coverage for hooks and operators

### Writing Tests

**Unit Tests**:
- Fast and isolated
- Mock external dependencies
- Test one thing at a time

**Integration Tests**:
- Test with real services (or mocks like moto)
- Test end-to-end workflows
- Use fixtures for test data

**Test Structure**:
```python
import pytest
from unittest.mock import Mock, patch

class TestYourFeature:
    """Test suite for your feature"""
    
    def test_basic_functionality(self):
        """Test basic functionality"""
        # Arrange
        input_data = "test"
        
        # Act
        result = your_function(input_data)
        
        # Assert
        assert result == expected_output
    
    @patch('module.external_dependency')
    def test_with_mock(self, mock_dependency):
        """Test with mocked dependency"""
        mock_dependency.return_value = "mocked"
        result = your_function()
        assert result == "expected"
```

### Running Tests

```bash
# All tests
make test

# Unit tests only
make test-unit

# Integration tests only
make test-integration

# With coverage
make test-coverage
```

## Documentation

### Types of Documentation

1. **Code Documentation**: Docstrings and comments
2. **User Documentation**: README, guides in `docs/`
3. **API Documentation**: Function/class documentation
4. **Architecture Documentation**: System design docs

### Documentation Standards

- Keep documentation up-to-date with code changes
- Use clear, concise language
- Include examples where helpful
- Add diagrams for complex concepts
- Update README if adding new features

### Documentation Files

- `README.md`: Project overview and quick start
- `docs/architecture.md`: System architecture
- `docs/deployment.md`: Deployment instructions
- `docs/development.md`: Development guide
- `docs/troubleshooting.md`: Common issues

## Community

### Getting Help

- **GitHub Issues**: For bugs and feature requests
- **GitHub Discussions**: For questions and discussions
- **Pull Requests**: For code contributions

### Communication

- Be respectful and professional
- Provide context and details
- Be patient with responses
- Help others when you can

### Recognition

Contributors are recognized in:
- GitHub contributors page
- Release notes
- Project documentation

## Questions?

If you have questions about contributing:
1. Check existing documentation
2. Search closed issues
3. Open a new issue with the `question` label
4. Reach out to maintainers

## Thank You!

Your contributions make this project better for everyone. We appreciate your time and effort!

---

**Happy Contributing! 🎉**
