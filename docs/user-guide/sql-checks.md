# SQL Checks

SQL checks are the heart of dqdq - they give you complete freedom to define any validation logic you can express in SQL. This guide covers everything you need to know about writing effective SQL checks.

## Basic SQL Check

The simplest form of a SQL check:

```python
from dqdq import SQLCheck

check = SQLCheck(
    name="No negative amounts",
    query="SELECT * FROM df WHERE amount < 0"
)
```

## The Query Convention

!!! tip "Remember the Rule"
    **Your query should return rows that represent problems.**
    
    - 0 rows returned = Check PASSED ✅
    - 1+ rows returned = Check FAILED ❌
    - Query error = Check ERROR 💥

## Common Validation Patterns

### Completeness Checks

Check for missing or null values:

```python
checks = [
    # Single column null check
    SQLCheck(
        "No missing customer IDs",
        "SELECT * FROM orders WHERE customer_id IS NULL"
    ),
    
    # Multiple column null check
    SQLCheck(
        "Required fields present",
        """SELECT * FROM customers 
           WHERE name IS NULL 
              OR email IS NULL 
              OR phone IS NULL"""
    ),
    
    # Empty string check
    SQLCheck(
        "No empty names",
        "SELECT * FROM customers WHERE TRIM(name) = ''"
    )
]
```

### Uniqueness Checks

Identify duplicate values:

```python
checks = [
    # Simple duplicates
    SQLCheck(
        "Unique email addresses",
        """SELECT email, COUNT(*) as count
           FROM customers 
           GROUP BY email 
           HAVING COUNT(*) > 1"""
    ),
    
    # Composite key duplicates
    SQLCheck(
        "Unique order line items",
        """SELECT order_id, product_id, COUNT(*) as count
           FROM order_items
           GROUP BY order_id, product_id
           HAVING COUNT(*) > 1"""
    ),
    
    # Case-insensitive duplicates
    SQLCheck(
        "Unique usernames (case insensitive)",
        """SELECT LOWER(username), COUNT(*) as count
           FROM users
           GROUP BY LOWER(username)
           HAVING COUNT(*) > 1"""
    )
]
```

### Range and Boundary Checks

Validate numeric ranges and boundaries:

```python
checks = [
    # Numeric ranges
    SQLCheck(
        "Valid ages",
        "SELECT * FROM customers WHERE age < 0 OR age > 150"
    ),
    
    # Date ranges
    SQLCheck(
        "Future order dates invalid",
        "SELECT * FROM orders WHERE order_date > CURRENT_DATE"
    ),
    
    # Percentage bounds
    SQLCheck(
        "Valid discount percentages",
        "SELECT * FROM products WHERE discount < 0 OR discount > 100"
    ),
    
    # Logical constraints
    SQLCheck(
        "End date after start date",
        "SELECT * FROM events WHERE end_date <= start_date"
    )
]
```

### Format and Pattern Checks

Validate data formats using pattern matching:

```python
checks = [
    # Email format
    SQLCheck(
        "Valid email format",
        """SELECT * FROM customers 
           WHERE email NOT LIKE '%@%.%' 
           OR email LIKE '%@%@%'"""
    ),
    
    # Phone number format (US)
    SQLCheck(
        "Valid US phone format",
        """SELECT * FROM customers 
           WHERE phone NOT REGEXP '^\\+?1?[2-9][0-9]{2}[2-9][0-9]{2}[0-9]{4}$'"""
    ),
    
    # Postal code format
    SQLCheck(
        "Valid ZIP codes",
        """SELECT * FROM addresses 
           WHERE zip_code NOT REGEXP '^[0-9]{5}(-[0-9]{4})?$'"""
    ),
    
    # URL format
    SQLCheck(
        "Valid website URLs",
        """SELECT * FROM companies 
           WHERE website IS NOT NULL 
           AND website NOT LIKE 'http%://%'"""
    )
]
```

### Referential Integrity Checks

Validate relationships between tables:

```python
# For multiple DataFrame validation
checks = [
    # Foreign key constraint
    SQLCheck(
        "Valid customer references",
        """SELECT o.* FROM orders o
           LEFT JOIN customers c ON o.customer_id = c.id
           WHERE c.id IS NULL"""
    ),
    
    # Orphaned records
    SQLCheck(
        "No orphaned order items",
        """SELECT oi.* FROM order_items oi
           LEFT JOIN orders o ON oi.order_id = o.id
           WHERE o.id IS NULL"""
    ),
    
    # Valid enum values
    SQLCheck(
        "Valid order status",
        """SELECT * FROM orders 
           WHERE status NOT IN ('pending', 'processing', 'shipped', 'delivered', 'cancelled')"""
    )
]
```

### Business Logic Checks

Implement domain-specific validation rules:

```python
checks = [
    # Inventory logic
    SQLCheck(
        "Sufficient inventory",
        """SELECT * FROM order_items oi
           JOIN products p ON oi.product_id = p.id
           WHERE oi.quantity > p.stock_quantity"""
    ),
    
    # Financial logic
    SQLCheck(
        "Order total matches line items",
        """SELECT o.id, o.total, SUM(oi.quantity * oi.unit_price) as calculated_total
           FROM orders o
           JOIN order_items oi ON o.id = oi.order_id
           GROUP BY o.id, o.total
           HAVING ABS(o.total - calculated_total) > 0.01"""
    ),
    
    # Temporal logic
    SQLCheck(
        "Logical event sequence",
        """SELECT * FROM user_events
           WHERE event_type = 'purchase' 
           AND user_id NOT IN (
               SELECT user_id FROM user_events 
               WHERE event_type = 'registration'
           )"""
    )
]
```

## Advanced SQL Techniques

### Window Functions

Use window functions for complex validations:

```python
checks = [
    # Detect sudden spikes
    SQLCheck(
        "No unusual sales spikes",
        """SELECT *
           FROM (
               SELECT date, sales,
                      LAG(sales) OVER (ORDER BY date) as prev_sales,
                      sales / LAG(sales) OVER (ORDER BY date) as growth_ratio
               FROM daily_sales
           ) t
           WHERE growth_ratio > 5.0"""  # 500% increase
    ),
    
    # Running totals validation
    SQLCheck(
        "Monotonic account balances",
        """SELECT *
           FROM (
               SELECT account_id, transaction_date,
                      SUM(amount) OVER (
                          PARTITION BY account_id 
                          ORDER BY transaction_date
                      ) as running_balance
               FROM transactions
           ) t
           WHERE running_balance < 0"""
    )
]
```

### Common Table Expressions (CTEs)

Break down complex logic with CTEs:

```python
check = SQLCheck(
    "Customer lifetime value consistency",
    """
    WITH customer_orders AS (
        SELECT customer_id, 
               COUNT(*) as order_count,
               SUM(total) as total_spent
        FROM orders
        GROUP BY customer_id
    ),
    customer_segments AS (
        SELECT customer_id,
               CASE 
                   WHEN total_spent > 1000 THEN 'premium'
                   WHEN total_spent > 500 THEN 'standard'
                   ELSE 'basic'
               END as calculated_segment
        FROM customer_orders
    )
    SELECT c.id, c.segment, cs.calculated_segment
    FROM customers c
    JOIN customer_segments cs ON c.id = cs.customer_id
    WHERE c.segment != cs.calculated_segment
    """
)
```

### Subqueries and Aggregations

Complex validation with subqueries:

```python
checks = [
    # Statistical outliers
    SQLCheck(
        "No extreme outliers in prices",
        """SELECT *
           FROM products
           WHERE price > (
               SELECT AVG(price) + 3 * STDDEV(price)
               FROM products
           )
           OR price < (
               SELECT AVG(price) - 3 * STDDEV(price)
               FROM products
           )"""
    ),
    
    # Percentage-based checks
    SQLCheck(
        "Returns rate not too high",
        """SELECT product_id, return_rate
           FROM (
               SELECT p.id as product_id,
                      COUNT(r.id) * 100.0 / COUNT(oi.id) as return_rate
               FROM products p
               JOIN order_items oi ON p.id = oi.product_id
               LEFT JOIN returns r ON oi.id = r.order_item_id
               GROUP BY p.id
           ) t
           WHERE return_rate > 20.0"""  # More than 20% returns
    )
]
```

## SQL Dialect Considerations

### DuckDB (Pandas/Polars)

DuckDB provides rich SQL functionality:

```python
checks = [
    # Array operations
    SQLCheck(
        "Valid tags",
        "SELECT * FROM posts WHERE NOT list_has_all(tags, ['published'])"
    ),
    
    # JSON operations
    SQLCheck(
        "Valid JSON metadata",
        "SELECT * FROM products WHERE json_extract(metadata, '$.price') IS NULL"
    ),
    
    # Regular expressions
    SQLCheck(
        "Valid product codes",
        "SELECT * FROM products WHERE NOT regexp_matches(code, '^[A-Z]{2}[0-9]{4}$')"
    )
]
```

### Spark SQL (PySpark)

Spark SQL has some syntax differences:

```python
checks = [
    # Array operations
    SQLCheck(
        "Valid tags",
        "SELECT * FROM posts WHERE NOT array_contains(tags, 'published')"
    ),
    
    # JSON operations  
    SQLCheck(
        "Valid JSON metadata",
        "SELECT * FROM products WHERE get_json_object(metadata, '$.price') IS NULL"
    ),
    
    # Date functions
    SQLCheck(
        "Recent data only",
        "SELECT * FROM events WHERE event_date < date_sub(current_date(), 30)"
    )
]
```

## Performance Optimization

### Efficient Query Patterns

Write queries that perform well:

```python
# ✅ Good - Uses indexes effectively
SQLCheck(
    "Recent high-value orders",
    """SELECT * FROM orders 
       WHERE order_date >= '2023-01-01' 
       AND total > 1000"""
)

# ❌ Avoid - Function calls on every row
SQLCheck(
    "Recent high-value orders",
    """SELECT * FROM orders 
       WHERE YEAR(order_date) >= 2023 
       AND total > 1000"""
)
```

### Limiting Result Sets

For large datasets, consider limiting results:

```python
# Limit to first N violations
SQLCheck(
    "Sample of invalid emails",
    """SELECT * FROM customers 
       WHERE email NOT LIKE '%@%.%'
       LIMIT 1000"""
)

# Focus on most severe violations
SQLCheck(
    "Worst inventory shortfalls",
    """SELECT * FROM products 
       WHERE stock_quantity < 0
       ORDER BY stock_quantity
       LIMIT 100"""
)
```

## Error Handling

Handle potential SQL errors gracefully:

```python
checks = [
    # This might fail if 'amount' column doesn't exist
    SQLCheck(
        "Valid amounts",
        "SELECT * FROM df WHERE amount < 0"
    ),
    
    # This will continue even if the above fails
    SQLCheck(
        "Valid IDs",
        "SELECT * FROM df WHERE id IS NULL"
    )
]

results = validate(checks=checks, backend="pandas", df=df)

# Check for execution errors
if results.execution_errors_count > 0:
    print("Some checks had SQL errors:")
    for error_result in results.execution_errors:
        print(f"- {error_result.check.name}: {error_result.error_message}")
```

## Best Practices

### 1. Use Descriptive Names

```python
# ✅ Good
SQLCheck("Customer emails must be valid format", query)

# ❌ Avoid  
SQLCheck("Check 1", query)
```

### 2. Add Comments to Complex Queries

```python
SQLCheck(
    "Revenue reconciliation",
    """
    -- Check that order totals match sum of line items
    -- Allows for small rounding differences (< $0.01)
    SELECT o.id, o.total, SUM(oi.quantity * oi.unit_price) as calculated
    FROM orders o
    JOIN order_items oi ON o.id = oi.order_id
    GROUP BY o.id, o.total
    HAVING ABS(o.total - calculated) > 0.01
    """
)
```

### 3. Use Appropriate Severity Levels

```python
from dqdq import SeverityLevel

checks = [
    # Critical business rule
    SQLCheck(
        "No negative account balances",
        "SELECT * FROM accounts WHERE balance < 0",
        severity=SeverityLevel.CRITICAL
    ),
    
    # Nice to have but not blocking
    SQLCheck(
        "Prefer complete customer profiles",
        "SELECT * FROM customers WHERE bio IS NULL",
        severity=SeverityLevel.WARNING
    )
]
```

### 4. Test Your Queries

Always test your SQL queries independently before using them in checks:

```python
# Test the query logic first
test_query = "SELECT * FROM df WHERE amount < 0"

# Then use in a check
check = SQLCheck("No negative amounts", test_query)
```

## Next Steps

- Learn about [Built-in Checks](builtin-checks.md) for common validations
- Explore [Multiple DataFrames](multiple-dataframes.md) for cross-table validation
- See [Results & Reporting](results-reporting.md) for analyzing check outcomes
