# Contributing to dqdq

Thank you for your interest in contributing to dqdq! This guide will help you get started with contributing to the project.

## Ways to Contribute

There are many ways to contribute to dqdq:

- 🐛 **Report bugs** - Help us identify and fix issues
- 💡 **Suggest features** - Share ideas for new functionality
- 📝 **Improve documentation** - Help make the docs clearer and more comprehensive
- 🔧 **Submit code** - Fix bugs or implement new features
- 🧪 **Write tests** - Help improve test coverage
- 💬 **Help others** - Answer questions in discussions and issues

## Getting Started

### Development Setup

1. **Fork and clone the repository**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/dqdq.git
   cd dqdq
   ```

2. **Set up your development environment**:
   ```bash
   # Create a virtual environment
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Install development dependencies
   pip install -e .[all,dev]
   ```

3. **Install pre-commit hooks**:
   ```bash
   pre-commit install
   ```

4. **Run tests to verify setup**:
   ```bash
   pytest
   ```

### Project Structure

```
dqdq/
├── src/dqdq/           # Main package code
│   ├── checks.py       # Check definitions
│   ├── validate.py     # Validation logic
│   ├── results.py      # Result handling
│   ├── reporting.py    # Report generation
│   └── backends/       # Backend implementations
├── tests/              # Test suite
├── docs/               # Documentation
├── examples/           # Example scripts
└── pyproject.toml      # Project configuration
```

## Development Workflow

### 1. Create a Branch

Create a new branch for your work:

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-description
```

### 2. Make Your Changes

- Write clean, readable code
- Follow existing code style and conventions
- Add tests for new functionality
- Update documentation as needed

### 3. Test Your Changes

Run the test suite:

```bash
# Run all tests
pytest

# Run tests with coverage
pytest --cov=dqdq

# Run specific test file
pytest tests/test_specific_file.py

# Run tests for specific backend
pytest tests/test_pandas_backend.py
```

### 4. Update Documentation

If your changes affect the public API or add new features:

- Update relevant documentation in `docs/`
- Add examples if appropriate
- Update the changelog

### 5. Submit a Pull Request

1. Push your branch to your fork
2. Create a pull request against the main repository
3. Fill out the pull request template
4. Wait for review and address feedback

## Code Style Guidelines

### Python Code Style

We follow PEP 8 with some modifications:

- **Line length**: 120 characters
- **Imports**: Use absolute imports, group by standard library, third-party, local
- **Type hints**: Use type hints for all public functions
- **Docstrings**: Use Google-style docstrings

Example:

```python
from typing import List, Optional

from dqdq.checks import BaseCheck
from dqdq.results import ValidationResult


def validate_data(
    checks: List[BaseCheck], 
    data: Any, 
    backend: Optional[str] = None
) -> ValidationResult:
    """Validate data using the specified checks.
    
    Args:
        checks: List of checks to run
        data: Data to validate
        backend: Backend to use for validation
        
    Returns:
        ValidationResult containing check outcomes
        
    Raises:
        ValueError: If no valid backend is found
    """
    # Implementation here
    pass
```

### Documentation Style

- Use clear, concise language
- Include code examples for new features
- Use proper Markdown formatting
- Add cross-references where helpful

## Testing Guidelines

### Writing Tests

- Write tests for all new functionality
- Use descriptive test names
- Test both success and failure cases
- Mock external dependencies

Example test structure:

```python
import pytest
import pandas as pd
from dqdq import SQLCheck, validate


class TestSQLCheck:
    def test_sql_check_passes_with_no_results(self):
        """Test that SQLCheck passes when query returns no rows."""
        df = pd.DataFrame({"id": [1, 2, 3], "value": [10, 20, 30]})
        check = SQLCheck("No negatives", "SELECT * FROM df WHERE value < 0")
        
        results = validate(checks=[check], backend="pandas", df=df)
        
        assert results.all_passed()
        assert results.passed_checks_count == 1
    
    def test_sql_check_fails_with_results(self):
        """Test that SQLCheck fails when query returns rows."""
        df = pd.DataFrame({"id": [1, 2, 3], "value": [10, -5, 30]})
        check = SQLCheck("No negatives", "SELECT * FROM df WHERE value < 0")
        
        results = validate(checks=[check], backend="pandas", df=df)
        
        assert not results.all_passed()
        assert results.failed_checks_count == 1
        assert len(results.failed_checks[0].df_result) == 1
```

### Test Organization

- Group related tests in classes
- Use fixtures for common setup
- Test each backend separately when relevant
- Include integration tests

## Documentation Guidelines

### Writing Documentation

- **Be clear and concise** - Explain concepts simply
- **Include examples** - Show how to use features
- **Use consistent formatting** - Follow existing patterns
- **Cross-reference** - Link to related sections

### Documentation Structure

- **Getting Started** - Installation, quick start, basic concepts
- **User Guide** - Detailed feature documentation
- **API Reference** - Auto-generated from docstrings
- **Examples** - Real-world usage patterns

### Building Documentation Locally

```bash
# Install documentation dependencies
pip install mkdocs mkdocs-material mkdocstrings

# Serve documentation locally
mkdocs serve

# Build documentation
mkdocs build
```

## Submitting Issues

### Bug Reports

When reporting bugs, please include:

- **Description** - Clear description of the issue
- **Steps to reproduce** - Minimal example that reproduces the bug
- **Expected behavior** - What you expected to happen
- **Actual behavior** - What actually happened
- **Environment** - Python version, dqdq version, OS, DataFrame library versions

Example bug report:

```markdown
## Bug Description
SQLCheck fails with pandas DataFrames containing datetime columns

## Steps to Reproduce
```python
import pandas as pd
from dqdq import SQLCheck, validate

df = pd.DataFrame({
    "id": [1, 2, 3],
    "created_at": pd.to_datetime(["2023-01-01", "2023-01-02", "2023-01-03"])
})

check = SQLCheck("Recent data", "SELECT * FROM df WHERE created_at < '2023-01-01'")
results = validate(checks=[check], backend="pandas", df=df)
```

## Expected Behavior
Check should execute successfully and return results

## Actual Behavior
Raises TypeError: unsupported operand type(s) for '<': 'datetime64[ns]' and 'str'

## Environment
- Python: 3.9.7
- dqdq: 0.1.0
- pandas: 1.5.0
- OS: macOS 12.6
```

### Feature Requests

When requesting features, please include:

- **Use case** - Why you need this feature
- **Proposed solution** - How you think it should work
- **Alternatives** - Other ways to achieve the same goal
- **Examples** - Code examples of how it would be used

## Release Process

### Versioning

We use [Semantic Versioning](https://semver.org/):

- **MAJOR** version for incompatible API changes
- **MINOR** version for backwards-compatible functionality additions
- **PATCH** version for backwards-compatible bug fixes

### Changelog

We maintain a changelog following [Keep a Changelog](https://keepachangelog.com/) format:

- **Added** for new features
- **Changed** for changes in existing functionality
- **Deprecated** for soon-to-be removed features
- **Removed** for now removed features
- **Fixed** for any bug fixes
- **Security** for vulnerability fixes

## Community Guidelines

### Code of Conduct

We are committed to providing a welcoming and inclusive environment. Please:

- **Be respectful** - Treat everyone with respect and kindness
- **Be inclusive** - Welcome newcomers and help them learn
- **Be constructive** - Provide helpful feedback and suggestions
- **Be patient** - Remember that everyone has different experience levels

### Communication

- **GitHub Issues** - For bug reports and feature requests
- **GitHub Discussions** - For questions and general discussion
- **Pull Requests** - For code contributions

## Recognition

Contributors are recognized in several ways:

- **Contributors list** - All contributors are listed in the repository
- **Changelog** - Significant contributions are mentioned in release notes
- **Documentation** - Contributors may be mentioned in relevant documentation

## Getting Help

If you need help contributing:

- Check existing issues and discussions
- Ask questions in GitHub Discussions
- Reach out to maintainers in issues or pull requests

## Thank You!

Thank you for contributing to dqdq! Your contributions help make data quality testing better for everyone.

---

*This contributing guide is inspired by best practices from the open source community. If you have suggestions for improvements, please let us know!*
