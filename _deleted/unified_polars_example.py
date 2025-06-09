"""
Comprehensive Polars Backend Example for DQDQ
==============================================

This example demonstrates all available features of the DQDQ library using the Polars backend:
- All check types (NotNull, NotNullAnd, NotNullOr, Unique, UniqueAll, UniqueAllExcept, SQLCheck)
- Both severity levels (CRITICAL, WARNING)
- Single and multiple DataFrame validation
- All reporting types and formats
- HTML report generation
- Custom report configurations
- Error handling examples
"""

import numpy as np
import polars as pl

from dqdq.checks import NotNull, NotNullAnd, NotNullOr, SeverityLevel, SQLCheck, Unique, UniqueAll, UniqueAllExcept
from dqdq.reporting import generate_html_report
from dqdq.results import ReportConfig
from dqdq.validate import validate

# =============================================================================
# Sample Data Setup
# =============================================================================

# Create sample Polars DataFrames with various data quality issues
df_users = pl.DataFrame({
    "user_id": [1, None, 3, 4, 5],
    "name": ["Alice", "Bob", None, "David", "Eve"],
    "email": ["alice@test.com", "bob@test.com", "charlie@test.com", None, "eve@test.com"],
    "age": [25, 30, None, 35, 28],
    "department": ["Engineering", "Sales", "Engineering", "Marketing", None],
})

df_orders = pl.DataFrame({
    "order_id": [1, 2, 3, 4, 5, 6],
    "user_id": [1, None, 3, 3, 5, 1],  # Duplicate user_ids for testing
    "amount": [100.0, 200.0, 300.0, 300.0, 150.0, None],  # Duplicate amounts and null
    "product": ["Laptop", "Mouse", "Keyboard", "Keyboard", "Monitor", "Laptop"],
    "order_date": ["2024-01-01", "2024-01-02", None, "2024-01-04", "2024-01-05", "2024-01-06"],
})

df_products = pl.DataFrame({
    "product_id": [1, 2, 3, 4, 5],
    "product_name": ["Laptop", "Mouse", "Keyboard", "Monitor", "Tablet"],
    "price": [999.99, 25.99, 75.50, 299.99, None],
    "category": ["Electronics", "Accessories", "Accessories", "Electronics", "Electronics"],
    "in_stock": [True, True, False, True, None],
})

# =============================================================================
# Multi-DataFrame Validation Examples
# =============================================================================

print("=" * 80)
print("MULTI-DATAFRAME VALIDATION EXAMPLES - POLARS BACKEND")
print("=" * 80)

# Setup multiple DataFrames
dfs_multi = {"users": df_users, "orders": df_orders, "products": df_products}

# Comprehensive check suite covering all check types and severities
checks_multi = [
    # NotNull checks with different severities
    NotNull(table="users", column="user_id", name="Users must have ID", severity=SeverityLevel.CRITICAL),
    NotNull(table="users", column="name", name="Users must have name", severity=SeverityLevel.WARNING),
    NotNull(table="orders", column="order_id", name="Orders must have ID", severity=SeverityLevel.CRITICAL),
    NotNull(table="orders", column="amount", name="Orders must have amount", severity=SeverityLevel.WARNING),
    NotNull(table="products", column="product_id", name="Products must have ID", severity=SeverityLevel.CRITICAL),
    # NotNullAnd checks (ALL columns must be non-null)
    NotNullAnd(
        table="users", columns=["user_id", "name"], name="Users need ID and name", severity=SeverityLevel.CRITICAL
    ),
    NotNullAnd(
        table="orders",
        columns=["order_id", "user_id", "amount"],
        name="Complete order info required",
        severity=SeverityLevel.WARNING,
    ),
    # NotNullOr checks (AT LEAST ONE column must be non-null)
    NotNullOr(
        table="users",
        columns=["email", "department"],
        name="Users need email or department",
        severity=SeverityLevel.WARNING,
    ),
    NotNullOr(
        table="products",
        columns=["price", "in_stock"],
        name="Products need price or stock info",
        severity=SeverityLevel.WARNING,
    ),
    # Unique checks (single column)
    Unique(table="users", column="user_id", name="User IDs must be unique", severity=SeverityLevel.CRITICAL),
    Unique(table="orders", column="order_id", name="Order IDs must be unique", severity=SeverityLevel.CRITICAL),
    Unique(table="products", column="product_id", name="Product IDs must be unique", severity=SeverityLevel.CRITICAL),
    # Unique checks (multiple columns)
    Unique(
        table="orders",
        columns=["user_id", "product"],
        name="User-Product combinations should be unique",
        severity=SeverityLevel.WARNING,
    ),
    Unique(
        table="orders",
        columns=["amount", "order_date"],
        name="Amount-Date combinations should be unique",
        severity=SeverityLevel.WARNING,
    ),
    # UniqueAll checks (all columns must be unique together)
    UniqueAll(table="users", name="Complete user records must be unique", severity=SeverityLevel.WARNING),
    UniqueAll(table="products", name="Complete product records must be unique", severity=SeverityLevel.CRITICAL),
    # UniqueAllExcept checks (all columns except specified ones must be unique)
    UniqueAllExcept(
        table="orders", exclude_columns=["order_id"], name="Orders unique except ID", severity=SeverityLevel.WARNING
    ),
    UniqueAllExcept(
        table="users",
        exclude_columns=["user_id", "age"],
        name="Users unique except ID and age",
        severity=SeverityLevel.WARNING,
    ),
    # SQL checks with different severities and purposes
    SQLCheck(
        "SELECT * FROM users WHERE user_id IS NULL", name="Find users without ID", severity=SeverityLevel.CRITICAL
    ),
    SQLCheck(
        "SELECT * FROM orders WHERE amount < 0", name="Find negative order amounts", severity=SeverityLevel.CRITICAL
    ),
    SQLCheck("SELECT * FROM users WHERE age > 100", name="Find unrealistic ages", severity=SeverityLevel.WARNING),
    SQLCheck(
        "SELECT * FROM products WHERE price > 1000", name="Find expensive products", severity=SeverityLevel.WARNING
    ),
    # Intentional syntax error for testing error handling
    SQLCheck("SELECT * FROMM users WHERE user_id IS NULL", name="Syntax error test", severity=SeverityLevel.WARNING),
    # Complex SQL checks leveraging Polars/DuckDB capabilities
    SQLCheck(
        """
        SELECT u.user_id, u.name, COUNT(o.order_id) as order_count
        FROM users u
        LEFT JOIN orders o ON u.user_id = o.user_id
        GROUP BY u.user_id, u.name
        HAVING COUNT(o.order_id) = 0
    """,
        name="Users without orders",
        severity=SeverityLevel.WARNING,
    ),
    # Advanced SQL with window functions
    SQLCheck(
        """
        SELECT *
        FROM (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY order_id) as rn
            FROM orders
        ) ranked
        WHERE rn > 1
    """,
        name="Users with multiple orders",
        severity=SeverityLevel.WARNING,
    ),
]

# Run validation
print("\nRunning multi-DataFrame validation...")
results_multi = validate(checks=checks_multi, backend="polars", dfs=dfs_multi)

# =============================================================================
# Comprehensive Reporting Examples
# =============================================================================

print("\n" + "=" * 60)
print("COMPREHENSIVE REPORTING EXAMPLES")
print("=" * 60)

# 1. Default string representation
print("\n1. Default Results String Representation:")
print(results_multi)

# 2. All available report types using the legacy interface
print("\n2. Summary Report:")
print(results_multi.report("summary"))

print("\n3. Failures Only Report:")
print(results_multi.report("failures"))

print("\n4. Full Detailed Report:")
print(results_multi.report("full"))

print("\n5. Status Overview Report:")
print(results_multi.report("statuses"))

print("\n6. Compact Report:")
print(results_multi.report("compact"))

print("\n7. Report with Different Timezone:")
print(results_multi.report("summary", tz="CET"))

# 3. Custom report configurations
print("\n8. Custom Report - Failures Only with Details:")
custom_config = ReportConfig(
    title="Critical Issues Report - Polars Backend",
    show_passed=False,
    show_details=True,
    show_execution_times=True,
    max_sample_rows=5,
    use_emojis=True,
)
print(results_multi.custom_report(custom_config))

print("\n9. Quick Summary:")
print(results_multi.quick_summary(title="Quick Validation Summary - Polars"))

print("\n10. Failures Only with Details:")
print(results_multi.failures_only(title="Issues Found - Polars", show_details=True))

# 4. Rich console output examples
print("\n" + "=" * 60)
print("RICH CONSOLE OUTPUT EXAMPLES")
print("=" * 60)

print("\n11. Rich Default Report:")
results_multi.print_report()

print("\n12. Rich Custom Report:")
results_multi.print_custom_report(
    title="Comprehensive Validation Results - Polars Backend",
    show_details=True,
    show_execution_times=True,
    timezone="UTC",
)

print("\n13. Rich Quick Summary:")
results_multi.print_quick_summary(title="Quick Overview - Polars")

print("\n14. Rich Failures Only:")
results_multi.print_failures_only(title="Issues Requiring Attention - Polars")

# 5. HTML Report Generation
print("\n" + "=" * 60)
print("HTML REPORT GENERATION")
print("=" * 60)

html_report_multi = generate_html_report(
    results_multi, max_rows=10, title="Comprehensive Multi-DataFrame Validation Report - Polars Backend"
)

with open("dqdq_examples/polars_multi_comprehensive.html", "w") as f:
    f.write(html_report_multi)
print("Multi-DataFrame HTML report saved to: polars_multi_comprehensive.html")

# =============================================================================
# Single DataFrame Validation Examples
# =============================================================================

print("\n" + "=" * 80)
print("SINGLE DATAFRAME VALIDATION EXAMPLES")
print("=" * 80)

# Single DataFrame checks (no table parameter needed)
checks_single = [
    # Basic NotNull checks
    NotNull(column="user_id", name="User ID required", severity=SeverityLevel.CRITICAL),
    NotNull(column="name", name="Name required", severity=SeverityLevel.WARNING),
    NotNull(column="email", name="Email required", severity=SeverityLevel.WARNING),
    # NotNullAnd and NotNullOr
    NotNullAnd(columns=["user_id", "name"], name="ID and name both required", severity=SeverityLevel.CRITICAL),
    NotNullOr(columns=["email", "department"], name="Email or department required", severity=SeverityLevel.WARNING),
    # Unique checks
    Unique(column="user_id", name="Unique user IDs", severity=SeverityLevel.CRITICAL),
    Unique(columns=["name", "email"], name="Unique name-email combinations", severity=SeverityLevel.WARNING),
    # UniqueAll and UniqueAllExcept
    UniqueAll(name="All user records unique", severity=SeverityLevel.WARNING),
    UniqueAllExcept(exclude_columns=["age"], name="Users unique except age", severity=SeverityLevel.WARNING),
    # SQL checks (using default table name 'df_default')
    SQLCheck(
        "SELECT * FROM df_default WHERE user_id IS NULL", name="Users without ID", severity=SeverityLevel.CRITICAL
    ),
    SQLCheck("SELECT * FROM df_default WHERE age < 18", name="Underage users", severity=SeverityLevel.WARNING),
    SQLCheck(
        "SELECT * FROM df_default WHERE email NOT LIKE '%@%'",
        name="Invalid email format",
        severity=SeverityLevel.WARNING,
    ),
    # Polars-specific SQL features
    SQLCheck("SELECT * FROM df_default WHERE LENGTH(name) < 3", name="Short names", severity=SeverityLevel.WARNING),
    SQLCheck(
        "SELECT * FROM df_default WHERE department = 'Engineering' AND age > 40",
        name="Senior engineers",
        severity=SeverityLevel.WARNING,
    ),
    # Error handling test
    SQLCheck("INVALID SQL SYNTAX HERE", name="SQL syntax error test", severity=SeverityLevel.WARNING),
]

# Run single DataFrame validation
print("\nRunning single DataFrame validation...")
results_single = validate(checks=checks_single, backend="polars", df=df_users)

# Single DataFrame reporting
print("\n" + "=" * 60)
print("SINGLE DATAFRAME REPORTING")
print("=" * 60)

print("\n1. Single DataFrame Results:")
print(results_single)

print("\n2. Rich Report for Single DataFrame:")
results_single.print_custom_report(
    title="Single DataFrame Validation - Users Table (Polars)", show_details=True, show_execution_times=True
)

# Generate HTML report for single DataFrame
html_report_single = generate_html_report(
    results_single, max_rows=5, title="Single DataFrame Validation Report - Users (Polars)"
)

with open("dqdq_examples/polars_single_comprehensive.html", "w") as f:
    f.write(html_report_single)
print("\nSingle DataFrame HTML report saved to: polars_single_comprehensive.html")

# =============================================================================
# Polars-Specific Features and Optimizations
# =============================================================================

print("\n" + "=" * 80)
print("POLARS-SPECIFIC FEATURES AND OPTIMIZATIONS")
print("=" * 80)

# Test with Polars lazy evaluation
print("\n1. Lazy DataFrame Validation:")
lazy_df = pl.DataFrame({
    "id": range(1000),
    "value": np.random.randn(1000),
    "category": np.random.choice(["A", "B", "C"], 1000),
}).lazy()

# Convert back to eager for validation (DQDQ currently works with eager DataFrames)
eager_df = lazy_df.collect()

lazy_checks = [
    NotNull(column="id", name="ID completeness on lazy-converted DataFrame"),
    Unique(column="id", name="ID uniqueness on lazy-converted DataFrame"),
    SQLCheck("SELECT * FROM df_default WHERE value > 2", name="High values on lazy-converted DataFrame"),
]

results_lazy = validate(checks=lazy_checks, backend="polars", df=eager_df)
results_lazy.print_custom_report(title="Lazy DataFrame Validation Results")

# =============================================================================
# Advanced Features and Edge Cases
# =============================================================================

print("\n" + "=" * 80)
print("ADVANCED FEATURES AND EDGE CASES")
print("=" * 80)

# Test with empty DataFrame
df_empty = pl.DataFrame(schema={"id": pl.Int64, "name": pl.Utf8, "value": pl.Float64})
checks_empty = [
    NotNull(column="id", name="ID check on empty DataFrame"),
    SQLCheck("SELECT * FROM df_default WHERE id IS NULL", name="SQL on empty DataFrame"),
]

print("\n1. Validation on Empty DataFrame:")
results_empty = validate(checks=checks_empty, backend="polars", df=df_empty)
print(results_empty.report("summary"))

# Test with all-null column
df_nulls = pl.DataFrame({"id": [1, 2, 3], "all_null": [None, None, None], "some_null": [1, None, 3]})

checks_nulls = [
    NotNull(column="all_null", name="Check all-null column"),
    NotNull(column="some_null", name="Check partially-null column"),
    Unique(column="all_null", name="Unique check on all-null column"),
]

print("\n2. Validation with Null Columns:")
results_nulls = validate(checks=checks_nulls, backend="polars", df=df_nulls)
results_nulls.print_custom_report(title="Null Column Tests - Polars", show_details=True)

# Test with different data types
df_types = pl.DataFrame({
    "int_col": [1, 2, 3, None],
    "float_col": [1.1, 2.2, None, 4.4],
    "str_col": ["a", "b", None, "d"],
    "bool_col": [True, False, None, True],
    "date_col": [pl.date(2024, 1, 1), pl.date(2024, 1, 2), None, pl.date(2024, 1, 4)],
})

checks_types = [
    NotNull(column="int_col", name="Integer column completeness"),
    NotNull(column="float_col", name="Float column completeness"),
    NotNull(column="str_col", name="String column completeness"),
    NotNull(column="bool_col", name="Boolean column completeness"),
    NotNull(column="date_col", name="Date column completeness"),
    UniqueAll(name="All columns unique together"),
]

print("\n3. Validation with Different Data Types:")
results_types = validate(checks=checks_types, backend="polars", df=df_types)
results_types.print_custom_report(title="Data Types Validation - Polars", show_details=True)

# =============================================================================
# Performance and Execution Time Analysis
# =============================================================================

print("\n" + "=" * 80)
print("PERFORMANCE AND EXECUTION TIME ANALYSIS")
print("=" * 80)

# Create larger dataset for performance testing
large_df = pl.DataFrame({
    "id": range(50000),
    "value": np.random.randn(50000),
    "category": np.random.choice(["A", "B", "C", "D", "E"], 50000),
    "flag": np.random.choice([True, False, None], 50000),
    "score": np.random.uniform(0, 100, 50000),
})

# Add some nulls randomly
null_indices = np.random.choice(50000, 500, replace=False)
large_df = large_df.with_columns([
    pl.when(pl.int_range(pl.len()).is_in(null_indices[:250])).then(None).otherwise(pl.col("value")).alias("value"),
    pl.when(pl.int_range(pl.len()).is_in(null_indices[250:]))
    .then(None)
    .otherwise(pl.col("category"))
    .alias("category"),
])

performance_checks = [
    NotNull(column="id", name="ID completeness"),
    NotNull(column="value", name="Value completeness"),
    NotNull(column="category", name="Category completeness"),
    Unique(column="id", name="ID uniqueness"),
    Unique(columns=["category", "flag"], name="Category-Flag uniqueness"),
    UniqueAll(name="Full record uniqueness"),
    SQLCheck("SELECT * FROM df_default WHERE value > 2", name="High values"),
    SQLCheck(
        "SELECT category, COUNT(*) as cnt FROM df_default GROUP BY category HAVING COUNT(*) < 5000",
        name="Rare categories",
    ),
]

print("\nRunning performance test on 50,000 rows...")
results_performance = validate(checks=performance_checks, backend="polars", df=large_df)

# Show execution times
results_performance.print_custom_report(
    title="Performance Test Results - Polars Backend", show_execution_times=True, show_details=False
)

# =============================================================================
# Complex SQL Queries with Polars/DuckDB
# =============================================================================

print("\n" + "=" * 80)
print("COMPLEX SQL QUERIES WITH POLARS/DUCKDB")
print("=" * 80)

# Advanced SQL checks leveraging DuckDB's capabilities
advanced_sql_checks = [
    # Window functions
    SQLCheck(
        """
        SELECT *
        FROM (
            SELECT *,
                   LAG(amount) OVER (PARTITION BY user_id ORDER BY order_id) as prev_amount
            FROM orders
        ) windowed
        WHERE amount < prev_amount
    """,
        name="Orders with decreasing amounts",
        severity=SeverityLevel.WARNING,
    ),
    # Common Table Expressions (CTEs)
    SQLCheck(
        """
        WITH user_stats AS (
            SELECT user_id,
                   COUNT(*) as order_count,
                   AVG(amount) as avg_amount
            FROM orders
            WHERE user_id IS NOT NULL
            GROUP BY user_id
        )
        SELECT * FROM user_stats WHERE order_count > 2 AND avg_amount > 200
    """,
        name="High-value frequent customers",
        severity=SeverityLevel.WARNING,
    ),
    # Array/List operations (if supported)
    SQLCheck(
        """
        SELECT product, COUNT(*) as frequency
        FROM orders
        GROUP BY product
        HAVING COUNT(*) > 1
        ORDER BY frequency DESC
    """,
        name="Popular products",
        severity=SeverityLevel.WARNING,
    ),
]

print("\nRunning advanced SQL checks...")
results_advanced = validate(checks=advanced_sql_checks, backend="polars", dfs=dfs_multi)
results_advanced.print_custom_report(title="Advanced SQL Checks - Polars/DuckDB", show_details=True)

# =============================================================================
# Summary and Statistics
# =============================================================================

print("\n" + "=" * 80)
print("VALIDATION SUMMARY AND STATISTICS")
print("=" * 80)


def print_validation_stats(results, title):
    print(f"\n{title}:")
    print(f"  Total checks: {results.total_checks_count}")
    print(f"  Passed: {results.passed_checks_count}")
    print(f"  Failed (Critical): {results.critical_failures_count}")
    print(f"  Failed (Warning): {results.warning_failures_count}")
    print(f"  Execution errors: {results.execution_errors_count}")
    print(f"  All passed: {results.all_passed()}")
    print(f"  Any failed: {results.any_failed()}")
    print(f"  Any errors: {results.any_errors()}")
    print(f"  Any warnings: {results.any_warnings()}")
    print(f"  Any critical: {results.any_critical()}")


print_validation_stats(results_multi, "Multi-DataFrame Validation")
print_validation_stats(results_single, "Single DataFrame Validation")
print_validation_stats(results_performance, "Performance Test")
print_validation_stats(results_advanced, "Advanced SQL Checks")

print("\n" + "=" * 80)
print("POLARS BACKEND COMPREHENSIVE EXAMPLE COMPLETED")
print("=" * 80)
print("\nGenerated files:")
print("- polars_multi_comprehensive.html")
print("- polars_single_comprehensive.html")
print("\nThis example demonstrated:")
print("✓ All check types (NotNull, NotNullAnd, NotNullOr, Unique, UniqueAll, UniqueAllExcept, SQLCheck)")
print("✓ Both severity levels (CRITICAL, WARNING)")
print("✓ Single and multiple DataFrame validation")
print("✓ All reporting formats and configurations")
print("✓ HTML report generation")
print("✓ Rich console output")
print("✓ Error handling and edge cases")
print("✓ Performance testing with large datasets")
print("✓ Custom report configurations")
print("✓ Polars-specific features and optimizations")
print("✓ Advanced SQL queries with DuckDB backend")
print("✓ Different data types validation")
print("✓ Complex window functions and CTEs")
