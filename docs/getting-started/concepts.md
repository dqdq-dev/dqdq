# Basic Concepts

Understanding these core concepts will help you get the most out of dqdq and write effective data quality checks.

## The dqdq Philosophy

dqdq is built around a simple but powerful philosophy:

!!! quote "Core Principle"
    **Write SQL queries that find the problematic data, not the good data.**

This approach is intuitive because:

- You naturally think about what makes data "bad"
- SQL is great at filtering and finding specific conditions
- The results directly show you the problems to fix

## Key Components

### 1. Checks

Checks define **what** to validate in your data. dqdq supports two types:

#### SQL Checks
Write custom validation logic using SQL:

```python
from dqdq import SQLCheck

check = SQLCheck(
    name="No negative prices",
    query="SELECT * FROM products WHERE price < 0"
)
```

#### Built-in Checks
Pre-defined checks for common validations:

```python
from dqdq import NotNull, Unique

checks = [
    NotNull(column="customer_id"),
    Unique(column="email")
]
```

### 2. Backends

Backends determine **how** checks are executed. dqdq automatically detects the appropriate backend based on your DataFrame type:

- **Pandas Backend** - Uses DuckDB SQL engine
- **Polars Backend** - Uses DuckDB SQL engine  
- **PySpark Backend** - Uses Spark SQL engine
- **Athena Backend** - Executes queries on AWS Athena

### 3. Validation

The validation process executes your checks against your data:

```python
from dqdq import validate

results = validate(
    checks=checks,
    backend="pandas",  # or auto-detected
    df=your_dataframe
)
```

### 4. Results

Results contain the outcomes of all checks and provide multiple ways to analyze them:

```python
# Quick status check
print(results.all_passed())  # True/False

# Detailed reporting
results.print_custom_report()

# Programmatic access
for check_result in results.failed_checks:
    print(f"Failed: {check_result.check.name}")
```

## Check Lifecycle

Understanding how checks are processed helps you write better validations:

```mermaid
graph TD
    A[Define Checks] --> B[Validate Input]
    B --> C[Execute SQL Query]
    C --> D[Analyze Results]
    D --> E{Query returned rows?}
    E -->|Yes| F[FAILED - Rows show problems]
    E -->|No| G[PASSED - No problems found]
    E -->|Error| H[ERROR - Query failed]
    F --> I[Collect Sample Rows]
    G --> I
    H --> I
    I --> J[Return CheckResult]
```

### Check Status

Each check can have one of three statuses:

- **PASSED** ✅ - Query returned 0 rows (no problems found)
- **FAILED** ❌ - Query returned 1+ rows (problems found)  
- **ERROR** 💥 - Query failed to execute (syntax error, etc.)

## Severity Levels

Checks can be marked with different severity levels to control how failures are handled:

```python
from dqdq import SQLCheck, SeverityLevel

checks = [
    SQLCheck(
        name="Must have customer ID",
        query="SELECT * FROM orders WHERE customer_id IS NULL",
        severity=SeverityLevel.CRITICAL  # Default
    ),
    SQLCheck(
        name="Prefer to have phone number", 
        query="SELECT * FROM customers WHERE phone IS NULL",
        severity=SeverityLevel.WARNING
    )
]
```

- **CRITICAL** - Serious data quality issues that should stop processing
- **WARNING** - Issues to be aware of but don't necessarily block processing

## Data Flow Patterns

### Single DataFrame Validation

The most common pattern - validate one DataFrame:

```python
import pandas as pd
from dqdq import SQLCheck, validate

df = pd.DataFrame({"id": [1, 2, 3], "value": [10, 20, 30]})

checks = [
    SQLCheck("No nulls", "SELECT * FROM df WHERE id IS NULL")
]

results = validate(checks=checks, backend="pandas", df=df)
```

### Multiple DataFrame Validation

Validate across multiple DataFrames with joins and cross-references:

```python
customers = pd.DataFrame({"id": [1, 2, 3], "name": ["A", "B", "C"]})
orders = pd.DataFrame({"id": [1, 2], "customer_id": [1, 999]})

checks = [
    SQLCheck(
        "Valid customer references",
        """SELECT o.* FROM orders o 
           LEFT JOIN customers c ON o.customer_id = c.id 
           WHERE c.id IS NULL"""
    )
]

results = validate(
    checks=checks, 
    backend="pandas", 
    dfs={"customers": customers, "orders": orders}
)
```

## SQL Dialect Considerations

dqdq uses different SQL engines depending on the backend:

| Backend | SQL Engine | Notes |
|---------|------------|-------|
| Pandas | DuckDB | Full SQL support, great performance |
| Polars | DuckDB | Same as Pandas |
| PySpark | Spark SQL | Slightly different syntax for some functions |
| Athena | Presto SQL | Cloud-based, supports large datasets |

### Common Differences

Most SQL is identical across backends, but be aware of:

=== "DuckDB (Pandas/Polars)"

    ```sql
    -- String functions
    SELECT * FROM df WHERE name LIKE '%pattern%'
    
    -- Date functions  
    SELECT * FROM df WHERE date_col > '2023-01-01'::DATE
    
    -- Array functions
    SELECT * FROM df WHERE list_contains(tags, 'important')
    ```

=== "Spark SQL (PySpark)"

    ```sql
    -- String functions (same)
    SELECT * FROM df WHERE name LIKE '%pattern%'
    
    -- Date functions
    SELECT * FROM df WHERE date_col > DATE('2023-01-01')
    
    -- Array functions
    SELECT * FROM df WHERE array_contains(tags, 'important')
    ```

## Error Handling

dqdq handles errors gracefully:

```python
checks = [
    SQLCheck("Valid syntax", "SELECT * FROM df WHERE id > 0"),
    SQLCheck("Invalid syntax", "SELCT * FROM df"),  # Typo!
]

results = validate(checks=checks, backend="pandas", df=df)

print(f"Passed: {results.passed_checks_count}")
print(f"Failed: {results.failed_checks_count}")  
print(f"Errors: {results.execution_errors_count}")  # 1 error
```

Execution errors don't stop the validation process - other checks continue to run.

## Performance Considerations

### Query Optimization

Write efficient queries for better performance:

```python
# ✅ Good - Uses indexes effectively
SQLCheck("Recent orders", "SELECT * FROM orders WHERE created_date > '2023-01-01'")

# ❌ Avoid - Function calls on every row
SQLCheck("Recent orders", "SELECT * FROM orders WHERE YEAR(created_date) > 2022")
```

### Sampling Large Datasets

For very large datasets, consider sampling:

```python
# Sample 10% of data for validation
SQLCheck(
    "Sample validation",
    "SELECT * FROM (SELECT * FROM large_table TABLESAMPLE(10%)) WHERE condition"
)
```

### Limiting Result Sets

Control memory usage by limiting failed row samples:

```python
# Built-in checks automatically limit to 10 rows by default
# For SQL checks, you can add LIMIT clauses if needed
SQLCheck(
    "Top violations only",
    "SELECT * FROM df WHERE amount < 0 ORDER BY amount LIMIT 100"
)
```

## Next Steps

Now that you understand the core concepts:

- Explore [SQL Checks](../user-guide/sql-checks.md) for advanced query patterns
- Learn about [Built-in Checks](../user-guide/builtin-checks.md) for common validations
- See [Validation](../user-guide/validation.md) for execution details
- Check out [Results & Reporting](../user-guide/results-reporting.md) for output options
