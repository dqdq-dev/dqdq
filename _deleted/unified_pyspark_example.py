"""
Comprehensive PySpark Backend Example for DQDQ
===============================================

This example demonstrates all available features of the DQDQ library using the PySpark backend:
- All check types (NotNull, NotNullAnd, NotNullOr, Unique, UniqueAll, UniqueAllExcept, SQLCheck)
- Both severity levels (CRITICAL, WARNING)
- Single and multiple DataFrame validation
- All reporting types and formats
- HTML report generation
- Custom report configurations
- Error handling examples
- PySpark-specific optimizations
"""

from pyspark.sql import SparkSession
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

from dqdq.checks import NotNull, NotNullAnd, NotNullOr, SeverityLevel, SQLCheck, Unique, UniqueAll, UniqueAllExcept
from dqdq.reporting import generate_html_report
from dqdq.results import ReportConfig
from dqdq.validate import validate

# =============================================================================
# Spark Session Setup
# =============================================================================

print("=" * 80)
print("INITIALIZING SPARK SESSION")
print("=" * 80)

# Initialize Spark session with optimized configuration
spark = (
    SparkSession.builder.appName("DQDQ Comprehensive PySpark Example")
    .config("spark.sql.adaptive.enabled", "true")
    .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
    .getOrCreate()
)

print(f"Spark version: {spark.version}")
print(f"Spark context: {spark.sparkContext.appName}")

# =============================================================================
# Sample Data Setup
# =============================================================================

print("\n" + "=" * 80)
print("CREATING SAMPLE SPARK DATAFRAMES")
print("=" * 80)

# Create sample Spark DataFrames with various data quality issues
df_users = spark.createDataFrame(
    [
        (1, "Alice", "alice@test.com", 25, "Engineering"),
        (None, "Bob", "bob@test.com", 30, "Sales"),
        (3, None, "charlie@test.com", None, "Engineering"),
        (4, "David", None, 35, "Marketing"),
        (5, "Eve", "eve@test.com", 28, None),
    ],
    ["user_id", "name", "email", "age", "department"],
)

df_orders = spark.createDataFrame(
    [
        (1, 1, 100.0, "Laptop", "2024-01-01"),
        (2, None, 200.0, "Mouse", "2024-01-02"),
        (3, 3, 300.0, "Keyboard", None),
        (4, 3, 300.0, "Keyboard", "2024-01-04"),  # Duplicate
        (5, 5, 150.0, "Monitor", "2024-01-05"),
        (6, 1, None, "Laptop", "2024-01-06"),  # Null amount
    ],
    ["order_id", "user_id", "amount", "product", "order_date"],
)

df_products = spark.createDataFrame(
    [
        (1, "Laptop", 999.99, "Electronics", True),
        (2, "Mouse", 25.99, "Accessories", True),
        (3, "Keyboard", 75.50, "Accessories", False),
        (4, "Monitor", 299.99, "Electronics", True),
        (5, "Tablet", None, "Electronics", None),  # Null price and stock
    ],
    ["product_id", "product_name", "price", "category", "in_stock"],
)

print("Sample DataFrames created:")
print(f"- Users: {df_users.count()} rows")
print(f"- Orders: {df_orders.count()} rows")
print(f"- Products: {df_products.count()} rows")

# =============================================================================
# Multi-DataFrame Validation Examples
# =============================================================================

print("\n" + "=" * 80)
print("MULTI-DATAFRAME VALIDATION EXAMPLES - PYSPARK BACKEND")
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
    # Complex SQL checks leveraging Spark SQL capabilities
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
    # Spark SQL specific functions
    SQLCheck(
        """
        SELECT user_id, COUNT(*) as order_count,
               COLLECT_LIST(product) as products
        FROM orders
        WHERE user_id IS NOT NULL
        GROUP BY user_id
        HAVING COUNT(*) > 1
    """,
        name="Users with multiple orders (with product list)",
        severity=SeverityLevel.WARNING,
    ),
]

# Run validation
print("\nRunning multi-DataFrame validation...")
results_multi = validate(checks=checks_multi, backend="pyspark", dfs=dfs_multi, backend_options={"spark": spark})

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
    title="Critical Issues Report - PySpark Backend",
    show_passed=False,
    show_details=True,
    show_execution_times=True,
    max_sample_rows=5,
    use_emojis=True,
)
print(results_multi.custom_report(custom_config))

print("\n9. Quick Summary:")
print(results_multi.quick_summary(title="Quick Validation Summary - PySpark"))

print("\n10. Failures Only with Details:")
print(results_multi.failures_only(title="Issues Found - PySpark", show_details=True))

# 4. Rich console output examples
print("\n" + "=" * 60)
print("RICH CONSOLE OUTPUT EXAMPLES")
print("=" * 60)

print("\n11. Rich Default Report:")
results_multi.print_report()

print("\n12. Rich Custom Report:")
results_multi.print_custom_report(
    title="Comprehensive Validation Results - PySpark Backend",
    show_details=True,
    show_execution_times=True,
    timezone="UTC",
)

print("\n13. Rich Quick Summary:")
results_multi.print_quick_summary(title="Quick Overview - PySpark")

print("\n14. Rich Failures Only:")
results_multi.print_failures_only(title="Issues Requiring Attention - PySpark")

# 5. HTML Report Generation
print("\n" + "=" * 60)
print("HTML REPORT GENERATION")
print("=" * 60)

html_report_multi = generate_html_report(
    results_multi, max_rows=10, title="Comprehensive Multi-DataFrame Validation Report - PySpark Backend"
)

with open("dqdq_examples/pyspark_multi_comprehensive.html", "w") as f:
    f.write(html_report_multi)
print("Multi-DataFrame HTML report saved to: pyspark_multi_comprehensive.html")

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
    # Spark SQL specific functions
    SQLCheck("SELECT * FROM df_default WHERE LENGTH(name) < 3", name="Short names", severity=SeverityLevel.WARNING),
    SQLCheck(
        "SELECT * FROM df_default WHERE department = 'Engineering' AND age > 40",
        name="Senior engineers",
        severity=SeverityLevel.WARNING,
    ),
    SQLCheck(
        "SELECT *, UPPER(name) as name_upper FROM df_default WHERE name IS NOT NULL",
        name="Name transformations",
        severity=SeverityLevel.WARNING,
    ),
    # Error handling test
    SQLCheck("INVALID SQL SYNTAX HERE", name="SQL syntax error test", severity=SeverityLevel.WARNING),
]

# Run single DataFrame validation
print("\nRunning single DataFrame validation...")
results_single = validate(checks=checks_single, backend="pyspark", df=df_users, backend_options={"spark": spark})

# Single DataFrame reporting
print("\n" + "=" * 60)
print("SINGLE DATAFRAME REPORTING")
print("=" * 60)

print("\n1. Single DataFrame Results:")
print(results_single)

print("\n2. Rich Report for Single DataFrame:")
results_single.print_custom_report(
    title="Single DataFrame Validation - Users Table (PySpark)", show_details=True, show_execution_times=True
)

# Generate HTML report for single DataFrame
html_report_single = generate_html_report(
    results_single, max_rows=5, title="Single DataFrame Validation Report - Users (PySpark)"
)

with open("dqdq_examples/pyspark_single_comprehensive.html", "w") as f:
    f.write(html_report_single)
print("\nSingle DataFrame HTML report saved to: pyspark_single_comprehensive.html")

# =============================================================================
# PySpark-Specific Features and Optimizations
# =============================================================================

print("\n" + "=" * 80)
print("PYSPARK-SPECIFIC FEATURES AND OPTIMIZATIONS")
print("=" * 80)

# Test with partitioned data
print("\n1. Partitioned DataFrame Validation:")
partitioned_df = (
    spark.range(10000)
    .withColumn("value", spark.sql("SELECT rand()").collect()[0][0])
    .withColumn("category", (spark.sql("SELECT floor(rand() * 5)").collect()[0][0]).cast("int"))
    .repartition(4, "category")
)

partitioned_checks = [
    NotNull(column="id", name="ID completeness on partitioned DataFrame"),
    Unique(column="id", name="ID uniqueness on partitioned DataFrame"),
    SQLCheck("SELECT category, COUNT(*) as cnt FROM df_default GROUP BY category", name="Category distribution"),
]

results_partitioned = validate(
    checks=partitioned_checks, backend="pyspark", df=partitioned_df, backend_options={"spark": spark}
)
results_partitioned.print_custom_report(title="Partitioned DataFrame Validation Results")

# Test with cached DataFrame
print("\n2. Cached DataFrame Validation:")
cached_df = df_users.cache()
cached_df.count()  # Trigger caching

cached_checks = [
    NotNull(column="user_id", name="ID completeness on cached DataFrame"),
    Unique(column="user_id", name="ID uniqueness on cached DataFrame"),
]

results_cached = validate(checks=cached_checks, backend="pyspark", df=cached_df, backend_options={"spark": spark})
results_cached.print_custom_report(title="Cached DataFrame Validation Results")

cached_df.unpersist()  # Clean up cache

# =============================================================================
# Advanced Features and Edge Cases
# =============================================================================

print("\n" + "=" * 80)
print("ADVANCED FEATURES AND EDGE CASES")
print("=" * 80)

# Test with empty DataFrame
print("\n1. Validation on Empty DataFrame:")
empty_schema = StructType([
    StructField("id", IntegerType(), True),
    StructField("name", StringType(), True),
    StructField("value", DoubleType(), True),
])
df_empty = spark.createDataFrame([], empty_schema)

checks_empty = [
    NotNull(column="id", name="ID check on empty DataFrame"),
    SQLCheck("SELECT * FROM df_default WHERE id IS NULL", name="SQL on empty DataFrame"),
]

results_empty = validate(checks=checks_empty, backend="pyspark", df=df_empty, backend_options={"spark": spark})
print(results_empty.report("summary"))

# Test with all-null column
print("\n2. Validation with Null Columns:")
df_nulls = spark.createDataFrame([(1, None, 1), (2, None, None), (3, None, 3)], ["id", "all_null", "some_null"])

checks_nulls = [
    NotNull(column="all_null", name="Check all-null column"),
    NotNull(column="some_null", name="Check partially-null column"),
    Unique(column="all_null", name="Unique check on all-null column"),
]

results_nulls = validate(checks=checks_nulls, backend="pyspark", df=df_nulls, backend_options={"spark": spark})
results_nulls.print_custom_report(title="Null Column Tests - PySpark", show_details=True)

# Test with different data types
print("\n3. Validation with Different Data Types:")
df_types = spark.createDataFrame(
    [
        (1, 1.1, "a", True, "2024-01-01"),
        (2, 2.2, "b", False, "2024-01-02"),
        (3, None, None, None, None),
        (4, 4.4, "d", True, "2024-01-04"),
    ],
    ["int_col", "float_col", "str_col", "bool_col", "date_col"],
)

checks_types = [
    NotNull(column="int_col", name="Integer column completeness"),
    NotNull(column="float_col", name="Float column completeness"),
    NotNull(column="str_col", name="String column completeness"),
    NotNull(column="bool_col", name="Boolean column completeness"),
    NotNull(column="date_col", name="Date column completeness"),
    UniqueAll(name="All columns unique together"),
]

results_types = validate(checks=checks_types, backend="pyspark", df=df_types, backend_options={"spark": spark})
results_types.print_custom_report(title="Data Types Validation - PySpark", show_details=True)

# =============================================================================
# Performance and Execution Time Analysis
# =============================================================================

print("\n" + "=" * 80)
print("PERFORMANCE AND EXECUTION TIME ANALYSIS")
print("=" * 80)

# Create larger dataset for performance testing
print("\nCreating large dataset for performance testing...")
large_df = (
    spark.range(100000)
    .toDF("id")
    .withColumn("value", spark.sql("SELECT rand() * 100").collect()[0][0])
    .withColumn("category", (spark.sql("SELECT floor(rand() * 10)").collect()[0][0]).cast("string"))
    .withColumn("flag", spark.sql("SELECT rand() > 0.5").collect()[0][0])
)

# Add some nulls randomly
large_df = large_df.withColumn(
    "value", spark.sql("SELECT CASE WHEN rand() < 0.01 THEN NULL ELSE value END").collect()[0][0]
).withColumn("category", spark.sql("SELECT CASE WHEN rand() < 0.005 THEN NULL ELSE category END").collect()[0][0])

performance_checks = [
    NotNull(column="id", name="ID completeness"),
    NotNull(column="value", name="Value completeness"),
    NotNull(column="category", name="Category completeness"),
    Unique(column="id", name="ID uniqueness"),
    Unique(columns=["category", "flag"], name="Category-Flag uniqueness"),
    SQLCheck("SELECT * FROM df_default WHERE value > 90", name="High values"),
    SQLCheck(
        "SELECT category, COUNT(*) as cnt FROM df_default GROUP BY category HAVING COUNT(*) < 5000",
        name="Rare categories",
    ),
]

print("\nRunning performance test on 100,000 rows...")
results_performance = validate(
    checks=performance_checks, backend="pyspark", df=large_df, backend_options={"spark": spark}
)

# Show execution times
results_performance.print_custom_report(
    title="Performance Test Results - PySpark Backend", show_execution_times=True, show_details=False
)

# =============================================================================
# Complex SQL Queries with Spark SQL
# =============================================================================

print("\n" + "=" * 80)
print("COMPLEX SQL QUERIES WITH SPARK SQL")
print("=" * 80)

# Advanced SQL checks leveraging Spark SQL's capabilities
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
                   AVG(amount) as avg_amount,
                   COLLECT_LIST(product) as products
            FROM orders
            WHERE user_id IS NOT NULL
            GROUP BY user_id
        )
        SELECT * FROM user_stats WHERE order_count > 1 AND avg_amount > 200
    """,
        name="High-value frequent customers",
        severity=SeverityLevel.WARNING,
    ),
    # Array/List operations
    SQLCheck(
        """
        SELECT product, COUNT(*) as frequency,
               PERCENTILE_APPROX(amount, 0.5) as median_amount
        FROM orders
        WHERE amount IS NOT NULL
        GROUP BY product
        HAVING COUNT(*) > 1
        ORDER BY frequency DESC
    """,
        name="Popular products with median amounts",
        severity=SeverityLevel.WARNING,
    ),
    # Advanced aggregations
    SQLCheck(
        """
        SELECT department,
               COUNT(*) as user_count,
               AVG(age) as avg_age,
               STDDEV(age) as age_stddev
        FROM users
        WHERE department IS NOT NULL AND age IS NOT NULL
        GROUP BY department
        HAVING COUNT(*) > 0
    """,
        name="Department statistics",
        severity=SeverityLevel.WARNING,
    ),
]

print("\nRunning advanced SQL checks...")
results_advanced = validate(
    checks=advanced_sql_checks, backend="pyspark", dfs=dfs_multi, backend_options={"spark": spark}
)
results_advanced.print_custom_report(title="Advanced SQL Checks - Spark SQL", show_details=True)

# =============================================================================
# Spark Configuration and Optimization Tests
# =============================================================================

print("\n" + "=" * 80)
print("SPARK CONFIGURATION AND OPTIMIZATION TESTS")
print("=" * 80)

# Test with different Spark configurations
print("\n1. Current Spark Configuration:")
spark_configs = spark.sparkContext.getConf().getAll()
for key, value in sorted(spark_configs):
    if "sql" in key.lower() or "adaptive" in key.lower():
        print(f"  {key}: {value}")

# Test broadcast joins (if applicable)
print("\n2. Testing with Broadcast Hint:")
broadcast_check = SQLCheck(
    """
    SELECT /*+ BROADCAST(p) */ u.name, p.product_name, o.amount
    FROM users u
    JOIN orders o ON u.user_id = o.user_id
    JOIN products p ON o.product = p.product_name
    WHERE o.amount > 100
""",
    name="High-value orders with product details (broadcast)",
    severity=SeverityLevel.WARNING,
)

results_broadcast = validate(
    checks=[broadcast_check], backend="pyspark", dfs=dfs_multi, backend_options={"spark": spark}
)
results_broadcast.print_custom_report(title="Broadcast Join Test")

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

# =============================================================================
# Cleanup
# =============================================================================

print("\n" + "=" * 80)
print("CLEANUP")
print("=" * 80)

# Stop Spark session
spark.stop()
print("Spark session stopped.")

print("\n" + "=" * 80)
print("PYSPARK BACKEND COMPREHENSIVE EXAMPLE COMPLETED")
print("=" * 80)
print("\nGenerated files:")
print("- pyspark_multi_comprehensive.html")
print("- pyspark_single_comprehensive.html")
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
print("✓ PySpark-specific features and optimizations")
print("✓ Advanced Spark SQL queries")
print("✓ Different data types validation")
print("✓ Partitioned and cached DataFrames")
print("✓ Complex window functions and CTEs")
print("✓ Broadcast joins and optimization hints")
print("✓ Spark configuration analysis")
