# Quick Start

This guide will get you up and running with dqdq in just a few minutes. We'll cover the basic workflow and show you how to write your first data quality checks.

## The Basic Workflow

dqdq follows a simple 3-step workflow:

1. **Define Checks** - Specify what to validate
2. **Run Validation** - Execute checks against your data
3. **Review Results** - Analyze the outcomes

## Your First Data Quality Check

Let's start with a simple example using pandas:

```python
import pandas as pd
from dqdq import SQLCheck, validate

# Step 1: Create some sample data
df = pd.DataFrame({
    "user_id": [1, 2, 3, None, 5],
    "email": ["alice@example.com", "bob@example.com", None, "charlie@example.com", "dave@example.com"],
    "age": [25, 30, 35, 40, -5]  # Note: negative age is invalid
})

# Step 2: Define your checks
checks = [
    SQLCheck(
        name="No missing user IDs",
        query="SELECT * FROM df WHERE user_id IS NULL"
    ),
    SQLCheck(
        name="No missing emails", 
        query="SELECT * FROM df WHERE email IS NULL"
    ),
    SQLCheck(
        name="Age must be positive",
        query="SELECT * FROM df WHERE age <= 0"
    )
]

# Step 3: Run validation
results = validate(checks=checks, backend="pandas", df=df)

# Step 4: Check the results
print(results)
# Output: ValidationResult(total=3, passed=1, failed=2, errors=0)

print(f"All checks passed: {results.all_passed()}")
# Output: All checks passed: False
```

## Understanding the Results

The `ValidationResult` object provides several ways to inspect your results:

```python
# Basic summary
print(results)
# ValidationResult(total=3, passed=1, failed=2, errors=0)

# Detailed console report
results.print_custom_report()
```

This will output a nicely formatted report showing which checks passed and failed, along with sample rows of problematic data.

## The dqdq Convention

!!! tip "Key Concept"
    **A check passes if the SQL query returns 0 rows.**
    
    If your query returns any rows, those rows represent the data quality issues that were found.

This means you write queries that **find the bad data**, not the good data. For example:

- ✅ `SELECT * FROM df WHERE age < 0` (finds negative ages)
- ❌ `SELECT * FROM df WHERE age >= 0` (finds valid ages)

## Working with Different DataFrame Libraries

The same checks work across different DataFrame libraries:

=== "Pandas"

    ```python
    import pandas as pd
    from dqdq import SQLCheck, validate

    df = pd.DataFrame({"id": [1, 2, None], "value": [10, 20, 30]})
    
    checks = [SQLCheck(name="No nulls", query="SELECT * FROM df WHERE id IS NULL")]
    results = validate(checks=checks, backend="pandas", df=df)
    ```

=== "Polars"

    ```python
    import polars as pl
    from dqdq import SQLCheck, validate

    df = pl.DataFrame({"id": [1, 2, None], "value": [10, 20, 30]})
    
    checks = [SQLCheck(name="No nulls", query="SELECT * FROM df WHERE id IS NULL")]
    results = validate(checks=checks, backend="polars", df=df)
    ```

=== "PySpark"

    ```python
    from pyspark.sql import SparkSession
    from dqdq import SQLCheck, validate

    spark = SparkSession.builder.appName("dqdq").getOrCreate()
    df = spark.createDataFrame([(1, 10), (2, 20), (None, 30)], ["id", "value"])
    
    checks = [SQLCheck(name="No nulls", query="SELECT * FROM df WHERE id IS NULL")]
    results = validate(checks=checks, backend="pyspark", df=df)
    ```

## Built-in Checks

In addition to SQL checks, dqdq provides built-in checks for common validations:

```python
from dqdq import NotNull, Unique, validate

checks = [
    NotNull(column="user_id"),
    NotNull(column="email"), 
    Unique(column="user_id")
]

results = validate(checks=checks, backend="pandas", df=df)
```

## Generating Reports

dqdq can generate rich HTML reports for sharing and documentation:

```python
from dqdq.reporting import generate_html_report

# Generate HTML report
html_report = generate_html_report(results)

# Save to file
with open("data_quality_report.html", "w") as f:
    f.write(html_report)
```

The HTML report includes:

- Executive summary with pass/fail counts
- Detailed results for each check
- Sample rows of failed data
- Interactive toggles to show/hide details

## Setting Check Severity

You can control how failures are treated using severity levels:

```python
from dqdq import SQLCheck, SeverityLevel

checks = [
    SQLCheck(
        name="Critical: No missing IDs",
        query="SELECT * FROM df WHERE user_id IS NULL",
        severity=SeverityLevel.CRITICAL  # Default
    ),
    SQLCheck(
        name="Warning: Prefer not missing emails",
        query="SELECT * FROM df WHERE email IS NULL", 
        severity=SeverityLevel.WARNING
    )
]
```

- **CRITICAL** failures indicate serious data quality issues
- **WARNING** failures are logged but don't necessarily stop processing

## Next Steps

Now that you understand the basics, you can:

- Learn about [Basic Concepts](concepts.md) for deeper understanding
- Explore [SQL Checks](../user-guide/sql-checks.md) for advanced query patterns
- Check out [Built-in Checks](../user-guide/builtin-checks.md) for common validations
- See [Results & Reporting](../user-guide/results-reporting.md) for output options

## Common Patterns

Here are some common data quality checks you might want to implement:

```python
checks = [
    # Completeness checks
    SQLCheck("No missing required fields", 
             "SELECT * FROM df WHERE user_id IS NULL OR email IS NULL"),
    
    # Uniqueness checks  
    SQLCheck("Duplicate user IDs",
             "SELECT user_id, COUNT(*) FROM df GROUP BY user_id HAVING COUNT(*) > 1"),
    
    # Range checks
    SQLCheck("Age in valid range",
             "SELECT * FROM df WHERE age < 0 OR age > 150"),
    
    # Format checks
    SQLCheck("Valid email format", 
             "SELECT * FROM df WHERE email NOT LIKE '%@%.%'"),
    
    # Referential integrity
    SQLCheck("Valid status codes",
             "SELECT * FROM df WHERE status NOT IN ('active', 'inactive', 'pending')")
]
```

These patterns will handle most common data quality scenarios!
