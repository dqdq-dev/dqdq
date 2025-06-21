# Installation

## Requirements

- Python 3.10 or higher
- At least one of: pandas, polars, or pyspark (depending on your use case)

## Basic Installation

Install dqdq using pip:

```bash
pip install dqdq
```

This installs the core dqdq library without any DataFrame dependencies, giving you maximum flexibility to choose your own versions.

## Installation with DataFrame Libraries

If you don't already have your preferred DataFrame library installed, you can install dqdq with optional dependencies:

=== "Pandas"

    ```bash
    pip install dqdq[pandas]
    ```

=== "Polars"

    ```bash
    pip install dqdq[polars]
    ```

=== "PySpark"

    ```bash
    pip install dqdq[pyspark]
    ```

=== "All Libraries"

    ```bash
    pip install dqdq[all]
    ```

## Development Installation

If you want to contribute to dqdq or run the latest development version:

```bash
# Clone the repository
git clone https://github.com/dmschauer/dqdq.git
cd dqdq

# Install in development mode
pip install -e .

# Or with all optional dependencies
pip install -e .[all]
```

## Verify Installation

Test your installation by running:

```python
import dqdq
print(dqdq.__version__)
```

Or run a quick test:

```python
from dqdq import SQLCheck, validate
import pandas as pd

# Create test data
df = pd.DataFrame({"id": [1, 2, 3], "value": [10, 20, 30]})

# Create a simple check
check = SQLCheck(name="Test", query="SELECT * FROM df WHERE id > 10")

# Run validation
result = validate(checks=[check], backend="pandas", df=df)
print(f"Installation successful! Result: {result}")
```

## Troubleshooting

### Import Errors

If you get import errors related to DataFrame libraries:

```python
# This error means you need to install the DataFrame library
ImportError: No module named 'pandas'
```

Solution: Install the required library:
```bash
pip install pandas  # or polars, or pyspark
```

### Backend Not Found

If you get an error like "Backend 'pandas' not found":

```python
ValueError: Backend 'pandas' not found
```

This usually means the corresponding DataFrame library isn't installed. Install it using:
```bash
pip install pandas
```

### Version Conflicts

If you encounter version conflicts, try creating a fresh virtual environment:

```bash
python -m venv dqdq-env
source dqdq-env/bin/activate  # On Windows: dqdq-env\Scripts\activate
pip install dqdq[all]
```

## Next Steps

Once you have dqdq installed, check out the [Quick Start Guide](quick-start.md) to learn the basics, or dive into [Basic Concepts](concepts.md) to understand how dqdq works.
