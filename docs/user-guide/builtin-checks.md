# Built-in Checks

dqdq provides a collection of built-in checks for common data quality validations. These checks are pre-implemented, tested, and optimized for performance while still giving you the flexibility of SQL-based validation.

## Overview

Built-in checks are templated checks that generate SQL queries automatically. They provide:

- **Convenience** - No need to write SQL for common patterns
- **Consistency** - Standardized validation logic
- **Performance** - Optimized query generation
- **Flexibility** - Can be combined with custom SQL checks

## Null Value Checks

### NotNull

Check that a single column has no null values:

```python
from dqdq import NotNull

check = NotNull(column="customer_id")
```

This generates SQL equivalent to:
```sql
SELECT * FROM df WHERE customer_id IS NULL
```

**Parameters:**
- `column` (str): Column name to check
- `table` (str, optional): Table name for multi-table validation
- `name` (str, optional): Custom check name
- `severity` (SeverityLevel, optional): CRITICAL or WARNING

### NotNullAnd

Check that ALL specified columns are non-null (AND logic):

```python
from dqdq import NotNullAnd

check = NotNullAnd(columns=["first_name", "last_name", "email"])
```

This generates SQL equivalent to:
```sql
SELECT * FROM df 
WHERE first_name IS NULL 
   OR last_name IS NULL 
   OR email IS NULL
```

**Use case:** When all fields are required together.

### NotNullOr

Check that AT LEAST ONE of the specified columns is non-null (OR logic):

```python
from dqdq import NotNullOr

check = NotNullOr(columns=["phone", "email", "address"])
```

This generates SQL equivalent to:
```sql
SELECT * FROM df 
WHERE phone IS NULL 
  AND email IS NULL 
  AND address IS NULL
```

**Use case:** When you need at least one way to contact a customer.

## Uniqueness Checks

### Unique

Check uniqueness of one or more columns:

```python
from dqdq import Unique

# Single column uniqueness
check1 = Unique(column="email")

# Multi-column uniqueness (composite key)
check2 = Unique(columns=["order_id", "product_id"])
```

Single column generates:
```sql
SELECT email, COUNT(*) as count
FROM df 
GROUP BY email 
HAVING COUNT(*) > 1
```

Multi-column generates:
```sql
SELECT order_id, product_id, COUNT(*) as count
FROM df 
GROUP BY order_id, product_id 
HAVING COUNT(*) > 1
```

**Parameters:**
- `column` (str, optional): Single column name
- `columns` (list[str], optional): Multiple column names
- Must provide exactly one of `column` or `columns`

### UniqueAll

Check that all columns together form a unique combination:

```python
from dqdq import UniqueAll

check = UniqueAll()
```

This checks for exact duplicate rows across all columns.

**Use case:** Detecting completely duplicate records.

### UniqueAllExcept

Check uniqueness across all columns except specified ones:

```python
from dqdq import UniqueAllExcept

check = UniqueAllExcept(exclude_columns=["created_at", "updated_at"])
```

**Use case:** Finding business duplicates while ignoring timestamp columns.

## Practical Examples

### E-commerce Data Validation

```python
from dqdq import NotNull, Unique, NotNullAnd, validate

# Sample e-commerce data
import pandas as pd

customers = pd.DataFrame({
    "id": [1, 2, 3, 4],
    "email": ["alice@example.com", "bob@example.com", None, "alice@example.com"],
    "first_name": ["Alice", "Bob", "Charlie", "Alice"],
    "last_name": ["Smith", "Jones", None, "Smith"],
    "phone": ["+1234567890", None, "+1987654321", "+1234567890"]
})

checks = [
    # Required fields
    NotNull(column="id"),
    NotNull(column="email"),
    
    # Business rules
    Unique(column="email"),  # No duplicate emails
    NotNullAnd(columns=["first_name", "last_name"]),  # Need full name
    
    # At least one contact method
    NotNullOr(columns=["email", "phone"])
]

results = validate(checks=checks, backend="pandas", df=customers)
results.print_custom_report()
```

### Financial Data Validation

```python
transactions = pd.DataFrame({
    "transaction_id": ["T001", "T002", "T003", "T002"],  # Duplicate!
    "account_id": ["A001", "A002", "A003", "A004"],
    "amount": [100.0, -50.0, 200.0, 75.0],
    "currency": ["USD", "USD", None, "USD"],
    "timestamp": ["2023-01-01", "2023-01-02", "2023-01-03", "2023-01-04"]
})

checks = [
    # Data integrity
    NotNull(column="transaction_id"),
    NotNull(column="account_id"),
    NotNull(column="amount"),
    NotNull(column="currency"),
    
    # Business rules
    Unique(column="transaction_id"),  # No duplicate transactions
    UniqueAll(),  # No completely identical transactions
]

results = validate(checks=checks, backend="pandas", df=transactions)
```

### User Registration Validation

```python
users = pd.DataFrame({
    "username": ["alice", "bob", "charlie", "alice"],  # Duplicate username
    "email": ["alice@example.com", "bob@example.com", "charlie@example.com", "alice2@example.com"],
    "password_hash": ["hash1", "hash2", None, "hash4"],  # Missing password
    "terms_accepted": [True, True, True, False],  # Terms not accepted
    "profile_complete": [True, False, True, True]
})

checks = [
    # Required for registration
    NotNull(column="username"),
    NotNull(column="email"), 
    NotNull(column="password_hash"),
    
    # Uniqueness constraints
    Unique(column="username"),
    Unique(column="email"),
    
    # Business logic (would need SQL check for terms_accepted)
]

results = validate(checks=checks, backend="pandas", df=users)
```

## Multi-Table Validation

When validating multiple DataFrames, specify the table name:

```python
customers = pd.DataFrame({
    "id": [1, 2, 3],
    "email": ["alice@example.com", "bob@example.com", "charlie@example.com"]
})

orders = pd.DataFrame({
    "id": [1, 2, 3, 4],
    "customer_id": [1, 2, 1, None],  # Missing customer reference
    "total": [100.0, 200.0, 150.0, 300.0]
})

checks = [
    # Customer validation
    NotNull(table="customers", column="id"),
    Unique(table="customers", column="email"),
    
    # Order validation  
    NotNull(table="orders", column="id"),
    NotNull(table="orders", column="customer_id"),
    Unique(table="orders", column="id"),
]

results = validate(
    checks=checks, 
    backend="pandas", 
    dfs={"customers": customers, "orders": orders}
)
```

## Combining with SQL Checks

Built-in checks work seamlessly with SQL checks:

```python
from dqdq import NotNull, Unique, SQLCheck

checks = [
    # Built-in checks for common validations
    NotNull(column="customer_id"),
    Unique(column="email"),
    
    # Custom SQL for business logic
    SQLCheck(
        "Valid age range",
        "SELECT * FROM df WHERE age < 0 OR age > 150"
    ),
    SQLCheck(
        "Valid email format",
        "SELECT * FROM df WHERE email NOT LIKE '%@%.%'"
    )
]
```

## Customizing Built-in Checks

### Custom Names

Provide descriptive names for better reporting:

```python
checks = [
    NotNull(
        column="customer_id",
        name="Customer ID is required for all orders"
    ),
    Unique(
        column="email", 
        name="Email addresses must be unique across customers"
    )
]
```

### Severity Levels

Control how failures are handled:

```python
from dqdq import SeverityLevel

checks = [
    NotNull(
        column="customer_id",
        severity=SeverityLevel.CRITICAL  # Default
    ),
    NotNull(
        column="phone",
        severity=SeverityLevel.WARNING  # Nice to have
    )
]
```

## Performance Considerations

Built-in checks are optimized for performance:

### Efficient Query Generation

```python
# This built-in check:
NotNull(column="email")

# Generates optimized SQL:
# SELECT * FROM df WHERE email IS NULL

# Instead of less efficient alternatives like:
# SELECT * FROM df WHERE email IS NULL OR email = ''
```

### Batch Operations

Multiple checks on the same table can be optimized:

```python
# These checks:
checks = [
    NotNull(column="id"),
    NotNull(column="email"),
    NotNull(column="name")
]

# Could potentially be combined into:
# SELECT * FROM df WHERE id IS NULL OR email IS NULL OR name IS NULL
```

## Error Handling

Built-in checks handle common errors gracefully:

```python
# If column doesn't exist, you'll get a clear error
check = NotNull(column="nonexistent_column")

results = validate(checks=[check], backend="pandas", df=df)

# Check for errors
if results.execution_errors_count > 0:
    for error in results.execution_errors:
        print(f"Error in {error.check.name}: {error.error_message}")
```

## Best Practices

### 1. Use Built-ins for Common Patterns

```python
# ✅ Good - Use built-in for simple null check
NotNull(column="customer_id")

# ❌ Unnecessary - Don't write SQL for simple cases
SQLCheck("No nulls", "SELECT * FROM df WHERE customer_id IS NULL")
```

### 2. Combine with SQL for Complex Logic

```python
checks = [
    # Simple validations - use built-ins
    NotNull(column="order_id"),
    Unique(column="order_id"),
    
    # Complex business logic - use SQL
    SQLCheck(
        "Order total matches line items",
        """SELECT o.id FROM orders o
           JOIN order_items oi ON o.id = oi.order_id
           GROUP BY o.id, o.total
           HAVING ABS(o.total - SUM(oi.quantity * oi.price)) > 0.01"""
    )
]
```

### 3. Use Descriptive Names

```python
# ✅ Good
NotNull(column="email", name="Customer email is required")

# ❌ Less helpful
NotNull(column="email")  # Uses default name
```

### 4. Choose Appropriate Severity

```python
checks = [
    # Critical for business operations
    NotNull(column="customer_id", severity=SeverityLevel.CRITICAL),
    
    # Nice to have for analytics
    NotNull(column="marketing_consent", severity=SeverityLevel.WARNING)
]
```

## Available Built-in Checks Summary

| Check | Purpose | Example |
|-------|---------|---------|
| `NotNull` | Single column not null | `NotNull(column="id")` |
| `NotNullAnd` | All columns not null | `NotNullAnd(columns=["first", "last"])` |
| `NotNullOr` | At least one column not null | `NotNullOr(columns=["email", "phone"])` |
| `Unique` | Column(s) uniqueness | `Unique(column="email")` |
| `UniqueAll` | All columns unique together | `UniqueAll()` |
| `UniqueAllExcept` | Unique except specified columns | `UniqueAllExcept(exclude_columns=["timestamp"])` |

## Next Steps

- Learn about [Validation](validation.md) to understand how checks are executed
- Explore [Results & Reporting](results-reporting.md) for analyzing outcomes
- See [Multiple DataFrames](multiple-dataframes.md) for cross-table validation
