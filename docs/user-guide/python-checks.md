# Python Checks

PythonCheck allows you to execute arbitrary Python logic on dataframes, providing maximum flexibility for custom validation scenarios that go beyond the built-in checks.

## Overview

The `PythonCheck` class enables you to:
- Execute custom Python functions on your dataframes
- Implement complex business logic validation
- Integrate with external APIs for validation
- Perform statistical analysis and outlier detection
- Handle multi-dataframe referential integrity checks

## Basic Usage

```python
from dqdq.checks import PythonCheck, SeverityLevel
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
import polars as pl

# Your validation function
def validate_age_range(df):
    """Return rows where age is outside valid range (0-120)"""
    return df.filter((pl.col("age") < 0) | (pl.col("age") > 120))

# Create the check
check = PythonCheck(
    check_function=validate_age_range,
    table="users",
    name="Age Range Validation",
    severity=SeverityLevel.CRITICAL
)

# Run validation
results = validate(
    backend=PolarsBackend(),
    checks=[check],
    dfs={"users": df_users}
)
```

## Function Return Types

Your validation function can return different types of results:

### 1. DataFrame (Recommended)
Return a dataframe containing rows that **failed** the check. An empty dataframe means all rows passed.

```python
def validate_negative_amounts(df):
    # Return rows with negative amounts (failures)
    return df.filter(pl.col("amount") < 0)
```

### 2. Boolean
Return `True` if the check passed, `False` if it failed.

```python
def validate_minimum_records(df):
    # Check if dataframe has at least 100 records
    return len(df) >= 100
```

### 3. Tuple (DataFrame/Boolean, Details)
Return a tuple of `(result, details_string)` to provide additional context.

```python
def validate_email_format(df):
    invalid_emails = df.filter(~pl.col("email").str.contains("@"))
    details = f"Found {len(invalid_emails)} invalid email formats"
    return invalid_emails, details
```

## Constructor Parameters

- **`check_function`** (required): The callable function to execute
- **`table`** (optional): Name of the table/dataframe to validate. If not specified, passes all dataframes or the single dataframe
- **`name`** (optional): Custom name for the check
- **`severity`** (optional): `SeverityLevel.CRITICAL` (default) or `SeverityLevel.WARNING`
- **`description`** (optional): Description of what the check does

## Advanced Examples

### Multi-Dataframe Validation

```python
def validate_referential_integrity(dfs):
    """Check if all order user_ids exist in users table"""
    users_df = dfs['users']
    orders_df = dfs['orders']
    
    valid_user_ids = users_df['user_id'].to_list()
    invalid_orders = orders_df.filter(~pl.col("user_id").is_in(valid_user_ids))
    
    return invalid_orders, f"Found {len(invalid_orders)} orphaned orders"

# No table specified - all dataframes passed as dict
check = PythonCheck(
    check_function=validate_referential_integrity,
    name="Referential Integrity Check"
)
```

### API Integration

```python
import requests

def validate_emails_with_api(df):
    """Validate emails against external service"""
    invalid_emails = []
    
    for row in df.iter_rows(named=True):
        response = requests.post(
            "https://api.emailvalidation.com/validate",
            json={"email": row['email']}
        )
        if not response.json().get('valid', False):
            invalid_emails.append(row)
    
    if invalid_emails:
        return pl.DataFrame(invalid_emails), f"API rejected {len(invalid_emails)} emails"
    return pl.DataFrame(), "All emails validated successfully"
```

### Statistical Analysis

```python
def detect_outliers(df):
    """Detect statistical outliers in numeric columns"""
    mean_val = df['value'].mean()
    std_val = df['value'].std()
    
    # Values more than 3 standard deviations from mean
    outliers = df.filter(
        (pl.col("value") > mean_val + 3 * std_val) | 
        (pl.col("value") < mean_val - 3 * std_val)
    )
    
    details = f"Mean: {mean_val:.2f}, Std: {std_val:.2f}"
    return outliers, details
```

## Error Handling

PythonCheck automatically catches exceptions in your validation functions and reports them as execution errors:

```python
def risky_validation(df):
    # If this raises an exception, it will be caught and reported
    result = df.filter(pl.col("nonexistent_column") > 0)
    return result

# The check will show as "EXECUTION_ERROR" with the exception details
```

## Performance Tips

1. **Use vectorized operations**: Leverage Polars/Pandas vectorized operations instead of loops
2. **Filter early**: Apply filters as early as possible to reduce data size
3. **Cache expensive operations**: Store results of expensive computations
4. **Consider lazy evaluation**: Use Polars lazy frames for large datasets

```python
def efficient_validation(df):
    # Good: vectorized operation
    return df.filter((pl.col("age") < 0) | (pl.col("age") > 120))

def inefficient_validation(df):
    # Avoid: row-by-row processing
    invalid_rows = []
    for row in df.iter_rows(named=True):
        if row['age'] < 0 or row['age'] > 120:
            invalid_rows.append(row)
    return pl.DataFrame(invalid_rows)
```

## Integration with Other Checks

PythonCheck works seamlessly with built-in checks:

```python
from dqdq.checks import NotNull, Unique, PythonCheck

checks = [
    NotNull(column="email", table="users"),
    Unique(column="user_id", table="users"),
    PythonCheck(
        check_function=validate_email_format,
        table="users",
        name="Email Format Check"
    )
]
```

## Best Practices

1. **Keep functions focused**: Each function should validate one specific aspect
2. **Provide meaningful names**: Use descriptive names and descriptions
3. **Handle edge cases**: Check for empty dataframes, missing columns, etc.
4. **Use appropriate severity levels**: CRITICAL for data integrity, WARNING for data quality
5. **Add context with details**: Use tuple returns to provide additional information
6. **Test your functions**: Validate your check functions with sample data before deployment

## Complete Example

See `examples/tutorials/custom_checks_pythoncheck.py` for a comprehensive example demonstrating all features of PythonCheck.
