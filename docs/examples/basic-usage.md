# Basic Usage Examples

This page provides practical examples of using dqdq for common data quality scenarios. Each example includes complete, runnable code that you can adapt for your own use cases.

## Customer Data Validation

Let's start with a realistic customer database validation scenario:

```python
import pandas as pd
from dqdq import SQLCheck, NotNull, Unique, validate
from dqdq.reporting import generate_html_report

# Sample customer data with quality issues
customers = pd.DataFrame({
    "customer_id": [1, 2, 3, 4, 5, None],  # Missing ID
    "email": [
        "alice@example.com", 
        "bob@example.com", 
        "invalid-email",  # Invalid format
        "alice@example.com",  # Duplicate
        "charlie@example.com",
        "dave@example.com"
    ],
    "first_name": ["Alice", "Bob", "Charlie", None, "Dave", "Eve"],  # Missing name
    "last_name": ["Smith", "Jones", "Brown", "Wilson", "Davis", ""],  # Empty string
    "age": [25, 30, 35, -5, 150, 28],  # Invalid ages
    "phone": ["+1234567890", None, "+1987654321", "+1555123456", "+1999888777", None],
    "registration_date": ["2023-01-15", "2023-02-20", "2023-03-10", "2024-12-31", "2023-05-05", "2023-06-01"]
})

# Define comprehensive validation checks
checks = [
    # Required field checks
    NotNull(column="customer_id", name="Customer ID is required"),
    NotNull(column="email", name="Email is required"),
    NotNull(column="first_name", name="First name is required"),
    
    # Uniqueness checks
    Unique(column="customer_id", name="Customer IDs must be unique"),
    Unique(column="email", name="Email addresses must be unique"),
    
    # Format validation
    SQLCheck(
        name="Valid email format",
        query="""
        SELECT customer_id, email 
        FROM df 
        WHERE email IS NOT NULL 
        AND (email NOT LIKE '%@%.%' OR email LIKE '%@%@%')
        """
    ),
    
    # Business rules
    SQLCheck(
        name="Valid age range",
        query="SELECT customer_id, age FROM df WHERE age < 0 OR age > 120"
    ),
    
    SQLCheck(
        name="No empty last names",
        query="SELECT customer_id, last_name FROM df WHERE TRIM(last_name) = ''"
    ),
    
    SQLCheck(
        name="Registration date not in future",
        query="""
        SELECT customer_id, registration_date 
        FROM df 
        WHERE registration_date > CURRENT_DATE
        """
    ),
    
    # Contact information validation
    SQLCheck(
        name="At least one contact method",
        query="""
        SELECT customer_id 
        FROM df 
        WHERE (email IS NULL OR TRIM(email) = '') 
        AND (phone IS NULL OR TRIM(phone) = '')
        """
    )
]

# Run validation
results = validate(checks=checks, backend="pandas", df=customers)

# Display results
print("=== VALIDATION SUMMARY ===")
print(f"Total checks: {results.total_checks_count}")
print(f"Passed: {results.passed_checks_count}")
print(f"Failed: {results.failed_checks_count}")
print(f"Overall status: {'PASS' if results.all_passed() else 'FAIL'}")

# Show detailed results
print("\n=== DETAILED RESULTS ===")
results.print_custom_report()

# Generate HTML report
html_report = generate_html_report(
    results,
    title="Customer Data Quality Report",
    description="Validation of customer database after data import"
)

# Save report
with open("customer_validation_report.html", "w") as f:
    f.write(html_report)

print("\n📊 HTML report saved to: customer_validation_report.html")
```

## E-commerce Order Validation

Here's an example validating e-commerce order data across multiple tables:

```python
import pandas as pd
from dqdq import SQLCheck, NotNull, Unique, validate

# Sample data with referential integrity issues
customers = pd.DataFrame({
    "id": [1, 2, 3],
    "name": ["Alice", "Bob", "Charlie"],
    "email": ["alice@example.com", "bob@example.com", "charlie@example.com"]
})

products = pd.DataFrame({
    "id": [101, 102, 103],
    "name": ["Widget A", "Widget B", "Widget C"],
    "price": [19.99, 29.99, 39.99],
    "stock": [100, 50, 0]  # Widget C is out of stock
})

orders = pd.DataFrame({
    "id": [1, 2, 3, 4],
    "customer_id": [1, 2, 999, 1],  # Customer 999 doesn't exist
    "product_id": [101, 102, 103, 101],
    "quantity": [2, 1, 5, 0],  # Zero quantity and out-of-stock order
    "unit_price": [19.99, 29.99, 39.99, 19.99],
    "total": [39.98, 29.99, 199.95, 0.00],
    "order_date": ["2023-01-15", "2023-01-16", "2023-01-17", "2023-01-18"]
})

# Multi-table validation checks
checks = [
    # Basic data integrity
    NotNull(table="orders", column="customer_id", name="Orders must have customer ID"),
    NotNull(table="orders", column="product_id", name="Orders must have product ID"),
    Unique(table="orders", column="id", name="Order IDs must be unique"),
    
    # Referential integrity
    SQLCheck(
        name="Valid customer references",
        query="""
        SELECT o.id, o.customer_id
        FROM orders o
        LEFT JOIN customers c ON o.customer_id = c.id
        WHERE c.id IS NULL
        """
    ),
    
    SQLCheck(
        name="Valid product references", 
        query="""
        SELECT o.id, o.product_id
        FROM orders o
        LEFT JOIN products p ON o.product_id = p.id
        WHERE p.id IS NULL
        """
    ),
    
    # Business logic validation
    SQLCheck(
        name="Positive quantities only",
        query="SELECT id, quantity FROM orders WHERE quantity <= 0"
    ),
    
    SQLCheck(
        name="Order total matches calculation",
        query="""
        SELECT id, quantity, unit_price, total,
               (quantity * unit_price) as calculated_total
        FROM orders
        WHERE ABS(total - (quantity * unit_price)) > 0.01
        """
    ),
    
    SQLCheck(
        name="Sufficient inventory",
        query="""
        SELECT o.id, o.product_id, o.quantity, p.stock
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.quantity > p.stock
        """
    ),
    
    # Price consistency
    SQLCheck(
        name="Order prices match product prices",
        query="""
        SELECT o.id, o.product_id, o.unit_price, p.price
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE ABS(o.unit_price - p.price) > 0.01
        """
    )
]

# Run validation on multiple DataFrames
results = validate(
    checks=checks,
    backend="pandas",
    dfs={
        "customers": customers,
        "products": products,
        "orders": orders
    }
)

# Process results
print("=== E-COMMERCE DATA VALIDATION ===")
if results.all_passed():
    print("✅ All validation checks passed!")
else:
    print("❌ Validation issues found:")
    for failed_check in results.failed_checks:
        print(f"  - {failed_check.check.name}")
        if failed_check.df_result is not None:
            print(f"    Issues found: {len(failed_check.df_result)} rows")

# Show only failures for focused debugging
results.print_failures_only(show_details=True)
```

## Financial Data Validation

Example for validating financial transaction data:

```python
import pandas as pd
from dqdq import SQLCheck, NotNull, Unique, validate, SeverityLevel

# Financial transaction data
transactions = pd.DataFrame({
    "transaction_id": ["TXN001", "TXN002", "TXN003", "TXN002", "TXN005"],  # Duplicate
    "account_id": ["ACC001", "ACC002", "ACC001", "ACC003", None],  # Missing account
    "amount": [1000.00, -500.00, 250.75, 1500.00, 0.00],  # Zero amount
    "currency": ["USD", "USD", "EUR", "USD", "USD"],
    "transaction_type": ["credit", "debit", "credit", "invalid_type", "credit"],  # Invalid type
    "timestamp": [
        "2023-01-15 10:30:00",
        "2023-01-15 11:45:00", 
        "2023-01-15 14:20:00",
        "2023-01-15 16:10:00",
        "2025-01-15 09:00:00"  # Future date
    ],
    "description": ["Deposit", "Withdrawal", "Transfer", "Payment", ""],  # Empty description
    "status": ["completed", "completed", "pending", "completed", "failed"]
})

# Financial validation checks with different severity levels
checks = [
    # Critical data integrity (will stop processing)
    NotNull(
        column="transaction_id", 
        name="Transaction ID is mandatory",
        severity=SeverityLevel.CRITICAL
    ),
    NotNull(
        column="account_id",
        name="Account ID is mandatory", 
        severity=SeverityLevel.CRITICAL
    ),
    Unique(
        column="transaction_id",
        name="Transaction IDs must be unique",
        severity=SeverityLevel.CRITICAL
    ),
    
    # Business rule violations (critical)
    SQLCheck(
        name="No zero-amount transactions",
        query="SELECT * FROM df WHERE amount = 0",
        severity=SeverityLevel.CRITICAL
    ),
    
    SQLCheck(
        name="Valid transaction types",
        query="""
        SELECT transaction_id, transaction_type 
        FROM df 
        WHERE transaction_type NOT IN ('credit', 'debit', 'transfer')
        """,
        severity=SeverityLevel.CRITICAL
    ),
    
    SQLCheck(
        name="No future transactions",
        query="""
        SELECT transaction_id, timestamp
        FROM df 
        WHERE timestamp > CURRENT_TIMESTAMP
        """,
        severity=SeverityLevel.CRITICAL
    ),
    
    # Data quality warnings (log but don't stop)
    SQLCheck(
        name="Transactions should have descriptions",
        query="""
        SELECT transaction_id 
        FROM df 
        WHERE description IS NULL OR TRIM(description) = ''
        """,
        severity=SeverityLevel.WARNING
    ),
    
    SQLCheck(
        name="Large transaction amounts",
        query="""
        SELECT transaction_id, amount
        FROM df 
        WHERE ABS(amount) > 10000
        """,
        severity=SeverityLevel.WARNING
    ),
    
    # Audit checks
    SQLCheck(
        name="Consistent currency usage",
        query="""
        SELECT currency, COUNT(*) as count
        FROM df
        GROUP BY currency
        HAVING COUNT(*) < 2
        """,
        severity=SeverityLevel.WARNING
    )
]

# Run validation
results = validate(checks=checks, backend="pandas", df=transactions)

# Handle results based on severity
print("=== FINANCIAL DATA VALIDATION ===")

if results.critical_failures_count > 0:
    print("🚨 CRITICAL ISSUES FOUND - PROCESSING STOPPED")
    print(f"Critical failures: {results.critical_failures_count}")
    
    for failure in results.critical_failures:
        print(f"\n❌ {failure.check.name}")
        if failure.df_result is not None:
            print(f"   Affected records: {len(failure.df_result)}")
            print("   Sample data:")
            print(failure.df_result.head(3))
    
    # In a real system, you might raise an exception here
    # raise Exception("Critical data quality issues prevent processing")

elif results.warning_failures_count > 0:
    print("⚠️  DATA QUALITY WARNINGS FOUND")
    print(f"Warnings: {results.warning_failures_count}")
    print("Processing can continue but issues should be reviewed.")
    
    for warning in results.warning_failures:
        print(f"\n⚠️  {warning.check.name}")
        if warning.df_result is not None:
            print(f"   Records with issues: {len(warning.df_result)}")

else:
    print("✅ ALL FINANCIAL DATA VALIDATION CHECKS PASSED")

# Generate compliance report
html_report = generate_html_report(
    results,
    title="Financial Transaction Validation Report",
    description="Regulatory compliance and data quality validation"
)

with open("financial_validation_report.html", "w") as f:
    f.write(html_report)
```

## Data Pipeline Integration

Example of integrating dqdq into a data processing pipeline:

```python
import pandas as pd
from dqdq import SQLCheck, NotNull, validate
from dqdq.reporting import generate_html_report
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def validate_data_pipeline(df, stage_name):
    """Validate data at different pipeline stages."""
    
    # Define stage-specific checks
    if stage_name == "raw_data":
        checks = [
            NotNull(column="id", name="Raw data must have IDs"),
            SQLCheck(
                name="No completely empty rows",
                query="""
                SELECT * FROM df 
                WHERE id IS NULL 
                AND name IS NULL 
                AND value IS NULL
                """
            )
        ]
    elif stage_name == "cleaned_data":
        checks = [
            NotNull(column="id", name="Cleaned data must have IDs"),
            NotNull(column="name", name="Cleaned data must have names"),
            SQLCheck(
                name="Valid value ranges",
                query="SELECT * FROM df WHERE value < 0 OR value > 1000"
            ),
            SQLCheck(
                name="Proper name formatting",
                query="SELECT * FROM df WHERE name != UPPER(TRIM(name))"
            )
        ]
    elif stage_name == "final_data":
        checks = [
            NotNull(column="id", name="Final data completeness check"),
            NotNull(column="name", name="Final name completeness"),
            NotNull(column="value", name="Final value completeness"),
            SQLCheck(
                name="Final data quality check",
                query="SELECT * FROM df WHERE value IS NULL OR TRIM(name) = ''"
            )
        ]
    else:
        raise ValueError(f"Unknown pipeline stage: {stage_name}")
    
    # Run validation
    results = validate(checks=checks, backend="pandas", df=df)
    
    # Log results
    logger.info(f"Validation for {stage_name}: {results}")
    
    # Handle failures
    if not results.all_passed():
        logger.warning(f"Data quality issues in {stage_name}")
        
        # Generate report for failed stage
        html_report = generate_html_report(
            results,
            title=f"Data Quality Issues - {stage_name}",
            description=f"Issues found during {stage_name} validation"
        )
        
        report_filename = f"dq_issues_{stage_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        with open(report_filename, "w") as f:
            f.write(html_report)
        
        logger.info(f"Issue report saved: {report_filename}")
    
    return results

# Simulate data pipeline
def run_data_pipeline():
    """Simulate a data processing pipeline with validation at each stage."""
    
    # Stage 1: Raw data (with quality issues)
    raw_data = pd.DataFrame({
        "id": [1, 2, None, 4, 5],
        "name": ["alice", "bob", "charlie", "", "eve"],
        "value": [100, -50, 200, 1500, 300]  # Negative and out-of-range values
    })
    
    logger.info("Stage 1: Validating raw data")
    raw_results = validate_data_pipeline(raw_data, "raw_data")
    
    # Stage 2: Data cleaning
    cleaned_data = raw_data.copy()
    cleaned_data = cleaned_data.dropna(subset=["id"])  # Remove rows with null IDs
    cleaned_data["name"] = cleaned_data["name"].str.upper().str.strip()  # Clean names
    cleaned_data = cleaned_data[cleaned_data["name"] != ""]  # Remove empty names
    cleaned_data["value"] = cleaned_data["value"].clip(0, 1000)  # Fix value ranges
    
    logger.info("Stage 2: Validating cleaned data")
    cleaned_results = validate_data_pipeline(cleaned_data, "cleaned_data")
    
    # Stage 3: Final validation
    final_data = cleaned_data.dropna()  # Remove any remaining nulls
    
    logger.info("Stage 3: Final validation")
    final_results = validate_data_pipeline(final_data, "final_data")
    
    # Pipeline summary
    logger.info("=== PIPELINE SUMMARY ===")
    logger.info(f"Raw data issues: {raw_results.failed_checks_count}")
    logger.info(f"Cleaned data issues: {cleaned_results.failed_checks_count}")
    logger.info(f"Final data issues: {final_results.failed_checks_count}")
    
    if final_results.all_passed():
        logger.info("✅ Pipeline completed successfully!")
        return final_data
    else:
        logger.error("❌ Pipeline failed final validation")
        raise Exception("Data quality issues prevent pipeline completion")

# Run the pipeline
try:
    final_data = run_data_pipeline()
    print("Pipeline completed successfully!")
    print(f"Final dataset shape: {final_data.shape}")
except Exception as e:
    print(f"Pipeline failed: {e}")
```

## Key Takeaways

These examples demonstrate:

1. **Comprehensive Validation** - Combining built-in checks with custom SQL for complete coverage
2. **Multi-table Validation** - Checking referential integrity across related datasets
3. **Severity Levels** - Using CRITICAL vs WARNING to control pipeline behavior
4. **Integration Patterns** - Embedding validation into data processing workflows
5. **Reporting** - Generating both console output and HTML reports for different audiences

## Next Steps

- Explore [Advanced Patterns](advanced-patterns.md) for more complex scenarios
- Learn about [Real-world Scenarios](real-world.md) for industry-specific examples
- Check out the [User Guide](../user-guide/sql-checks.md) for detailed feature documentation
