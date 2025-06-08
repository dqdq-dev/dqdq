# dqdq - Data Quality Testing

<p align="center">
    <img src="../img/dqdq_logo_banner.png" alt="dqdq Logo" style="max-width: 600px; width: 100%;">
</p>

<p align="center">
    <em>Lightweight Data Quality Testing using SQL for Pandas, Polars and PySpark dataframes</em>
</p>

<p align="center">
    <a href="https://pypi.org/project/dqdq" target="_blank">
        <img src="https://img.shields.io/pypi/v/dqdq?color=%2334D058&label=pypi%20package" alt="Package version">
    </a>
    <a href="https://pypi.org/project/dqdq" target="_blank">
        <img src="https://img.shields.io/pypi/pyversions/dqdq.svg?color=%2334D058" alt="Supported Python versions">
    </a>
    <a href="https://github.com/dmschauer/dqdq/actions" target="_blank">
        <img src="https://github.com/dmschauer/dqdq/actions/workflows/main.yml/badge.svg?branch=main" alt="Test">
    </a>
    <a href="https://github.com/dmschauer/dqdq" target="_blank">
        <img src="https://img.shields.io/github/license/dmschauer/dqdq" alt="License">
    </a>
</p>

## What is dqdq?

**dqdq** is a lightweight, flexible data quality testing library that works seamlessly across multiple DataFrame libraries. It provides a simple yet powerful API for defining and running data quality checks using SQL queries and built-in validation functions.

## Key Features

✅ **DataFrame Agnostic** - Works with Pandas, Polars, and PySpark  
✅ **SQL-First Approach** - Write custom checks using familiar SQL syntax  
✅ **Built-in Checks** - Common validations like null checks, uniqueness, etc.  
✅ **Rich Reporting** - HTML reports, console output, and programmatic access  
✅ **Multi-table Support** - Validate across multiple DataFrames with joins  
✅ **Lightweight** - Minimal dependencies, easy to integrate  

## Supported DataFrame Libraries

- **Pandas** - The most popular data analysis library
- **Polars** - Fast DataFrame library with lazy evaluation
- **PySpark** - Distributed computing with Apache Spark

## Future Expansion

- AWS Athena/Glue Data Catalogue
- Snowflake
- BigQuery
- Azure Synapse
- PostgreSQL
- Trino
- And more...

## Quick Example

```python
import pandas as pd
from dqdq import SQLCheck, validate

# Your data
df = pd.DataFrame({
    "id": [1, 2, 3, None],
    "amount": [100.0, 50.0, 200.0, 300.0]
})

# Define checks
checks = [
    SQLCheck(
        name="No missing IDs",
        query="SELECT * FROM df WHERE id IS NULL"
    ),
    SQLCheck(
        name="No negative amounts", 
        query="SELECT * FROM df WHERE amount < 0"
    )
]

# Run validation
results = validate(checks=checks, backend="pandas", df=df)

# Check results
print(results)  # ValidationResult(total=2, passed=1, failed=1, errors=0)
print(results.all_passed())  # False

# Generate report
results.print_custom_report()
```

## Why dqdq?

### Problems with Other Libraries

- **Too complex** - Overly complicated setup and configuration
- **Too restrictive** - Limited in what kinds of checks you can define
- **Single-purpose** - Only work with one DataFrame library
- **Poor reporting** - Limited options for understanding results

### dqdq's Solution

- **Super lightweight** - Minimal setup, just install and go
- **Complete freedom** - Define any check you can write in SQL
- **DataFrame agnostic** - Same API works across Pandas, Polars, PySpark
- **Rich reporting** - Multiple output formats for different use cases
- **Programmatic access** - Easy to integrate into data pipelines

## Core Philosophy

!!! tip "The dqdq Convention"
    **A check passes if the SQL query returns 0 rows.**
    
    If the query returns any rows, those rows represent the data quality issues found.

This simple convention makes it intuitive to write checks - just write a query that finds the "bad" data!

## Getting Started

Ready to improve your data quality? Check out our [Installation Guide](getting-started/installation.md) and [Quick Start](getting-started/quick-start.md) to get up and running in minutes.

## Community & Support

- 📖 **Documentation**: You're reading it!
- 🐛 **Issues**: [GitHub Issues](https://github.com/dmschauer/dqdq/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/dmschauer/dqdq/discussions)
- 🔧 **Contributing**: [Contributing Guide](contributing.md)

## License

dqdq is released under the [MIT License](https://github.com/dmschauer/dqdq/blob/main/LICENSE).
