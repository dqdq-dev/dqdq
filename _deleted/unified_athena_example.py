"""
Comprehensive Athena Backend Example for DQDQ
==============================================

This example demonstrates all available features of the DQDQ library using the Athena backend:
- Available check types (NotNull, SQLCheck) - Note: Limited check types due to Athena's nature
- Both severity levels (CRITICAL, WARNING)
- SQL-based validation against Athena tables
- All reporting types and formats
- HTML report generation
- Custom report configurations
- Error handling examples
- AWS integration features

Note: Athena backend is designed for validating existing tables in AWS Athena,
so it has a different usage pattern compared to DataFrame backends.
"""

import boto3

from dqdq.checks import NotNull, SeverityLevel, SQLCheck
from dqdq.reporting import generate_html_report
from dqdq.results import ReportConfig
from dqdq.utils.aws import write_failed_check_results_to_s3
from dqdq.validate import validate

# =============================================================================
# AWS Configuration and Setup
# =============================================================================

print("=" * 80)
print("ATHENA BACKEND CONFIGURATION")
print("=" * 80)

# Note: This example assumes you have:
# 1. AWS credentials configured (via AWS CLI, environment variables, or IAM roles)
# 2. An Athena database with sample tables
# 3. Appropriate permissions for Athena queries and S3 access

# Configure your AWS session
# Replace with your actual AWS profile and region
AWS_PROFILE = "iamadmin-prod-north"  # Change to your AWS profile
AWS_REGION = "eu-north-1"  # Change to your preferred region
ATHENA_DATABASE = "my_database"  # Change to your Athena database
ATHENA_WORKGROUP = "primary"  # Change if using a different workgroup
S3_RESULTS_BUCKET = "dmnkprod-dq-results"  # Change to your S3 bucket

print(f"AWS Profile: {AWS_PROFILE}")
print(f"AWS Region: {AWS_REGION}")
print(f"Athena Database: {ATHENA_DATABASE}")
print(f"Athena Workgroup: {ATHENA_WORKGROUP}")

# Create boto3 session
try:
    boto3_session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    print("✓ AWS session created successfully")
except Exception as e:
    print(f"❌ Failed to create AWS session: {e}")
    print("Please ensure your AWS credentials are properly configured.")
    print("You can configure them using 'aws configure' or environment variables.")
    exit(1)

# =============================================================================
# Sample Table Setup Instructions
# =============================================================================

print("\n" + "=" * 80)
print("SAMPLE TABLE SETUP INSTRUCTIONS")
print("=" * 80)

print("""
For this example to work, you need to have sample tables in your Athena database.
Here are the DDL statements to create sample tables:

-- Users table
CREATE EXTERNAL TABLE users (
    user_id bigint,
    name string,
    email string,
    age bigint,
    department string
)
STORED AS PARQUET
LOCATION 's3://your-bucket/users/'

-- Orders table
CREATE EXTERNAL TABLE orders (
    order_id bigint,
    user_id bigint,
    amount double,
    product string,
    order_date string
)
STORED AS PARQUET
LOCATION 's3://your-bucket/orders/'

-- Products table
CREATE EXTERNAL TABLE products (
    product_id bigint,
    product_name string,
    price double,
    category string,
    in_stock boolean
)
STORED AS PARQUET
LOCATION 's3://your-bucket/products/'

You can also use existing tables in your Athena database by modifying the table names below.
""")

# =============================================================================
# Athena-Specific Validation Examples
# =============================================================================

print("\n" + "=" * 80)
print("ATHENA BACKEND VALIDATION EXAMPLES")
print("=" * 80)

# Note: Athena backend works differently from DataFrame backends
# It validates against existing tables in Athena, not in-memory DataFrames

# Define table names (modify these to match your actual tables)
USERS_TABLE = "users"
ORDERS_TABLE = "orders"
PRODUCTS_TABLE = "products"

print("Target tables:")
print(f"- {USERS_TABLE}")
print(f"- {ORDERS_TABLE}")
print(f"- {PRODUCTS_TABLE}")

# =============================================================================
# Comprehensive Check Suite for Athena
# =============================================================================

print("\n" + "=" * 60)
print("COMPREHENSIVE CHECK SUITE")
print("=" * 60)

# Athena backend supports NotNull and SQLCheck
# Note: Table parameter is required for NotNull checks in Athena
comprehensive_checks = [
    # NotNull checks with different severities
    NotNull(table=USERS_TABLE, column="user_id", name="Users must have ID", severity=SeverityLevel.CRITICAL),
    NotNull(table=USERS_TABLE, column="name", name="Users must have name", severity=SeverityLevel.WARNING),
    NotNull(table=ORDERS_TABLE, column="order_id", name="Orders must have ID", severity=SeverityLevel.CRITICAL),
    NotNull(table=ORDERS_TABLE, column="amount", name="Orders must have amount", severity=SeverityLevel.WARNING),
    NotNull(table=PRODUCTS_TABLE, column="product_id", name="Products must have ID", severity=SeverityLevel.CRITICAL),
    # Basic SQL checks for data quality
    SQLCheck(
        f"SELECT * FROM {USERS_TABLE} WHERE user_id IS NULL",
        name="Find users without ID",
        severity=SeverityLevel.CRITICAL,
    ),
    SQLCheck(
        f"SELECT * FROM {ORDERS_TABLE} WHERE amount < 0",
        name="Find negative order amounts",
        severity=SeverityLevel.CRITICAL,
    ),
    SQLCheck(
        f"SELECT * FROM {USERS_TABLE} WHERE age > 150", name="Find unrealistic ages", severity=SeverityLevel.WARNING
    ),
    SQLCheck(
        f"SELECT * FROM {PRODUCTS_TABLE} WHERE price < 0", name="Find negative prices", severity=SeverityLevel.CRITICAL
    ),
    # Data consistency checks
    SQLCheck(
        f"""
        SELECT o.user_id, COUNT(*) as order_count
        FROM {ORDERS_TABLE} o
        LEFT JOIN {USERS_TABLE} u ON o.user_id = u.user_id
        WHERE u.user_id IS NULL AND o.user_id IS NOT NULL
        GROUP BY o.user_id
    """,
        name="Orders with non-existent users",
        severity=SeverityLevel.CRITICAL,
    ),
    # Business rule validations
    SQLCheck(
        f"""
        SELECT * FROM {USERS_TABLE}
        WHERE email IS NOT NULL
        AND email NOT LIKE '%@%.%'
    """,
        name="Invalid email formats",
        severity=SeverityLevel.WARNING,
    ),
    SQLCheck(
        f"""
        SELECT user_id, COUNT(*) as duplicate_count
        FROM {USERS_TABLE}
        WHERE user_id IS NOT NULL
        GROUP BY user_id
        HAVING COUNT(*) > 1
    """,
        name="Duplicate user IDs",
        severity=SeverityLevel.CRITICAL,
    ),
    SQLCheck(
        f"""
        SELECT order_id, COUNT(*) as duplicate_count
        FROM {ORDERS_TABLE}
        WHERE order_id IS NOT NULL
        GROUP BY order_id
        HAVING COUNT(*) > 1
    """,
        name="Duplicate order IDs",
        severity=SeverityLevel.CRITICAL,
    ),
    # Advanced analytics checks
    SQLCheck(
        f"""
        SELECT department, COUNT(*) as user_count,
               AVG(age) as avg_age
        FROM {USERS_TABLE}
        WHERE department IS NOT NULL AND age IS NOT NULL
        GROUP BY department
        HAVING COUNT(*) < 2
    """,
        name="Departments with too few users",
        severity=SeverityLevel.WARNING,
    ),
    SQLCheck(
        f"""
        SELECT u.user_id, u.name, COUNT(o.order_id) as order_count
        FROM {USERS_TABLE} u
        LEFT JOIN {ORDERS_TABLE} o ON u.user_id = o.user_id
        GROUP BY u.user_id, u.name
        HAVING COUNT(o.order_id) = 0
    """,
        name="Users without any orders",
        severity=SeverityLevel.WARNING,
    ),
    # Statistical outlier detection
    SQLCheck(
        f"""
        WITH order_stats AS (
            SELECT AVG(amount) as avg_amount,
                   STDDEV(amount) as stddev_amount
            FROM {ORDERS_TABLE}
            WHERE amount IS NOT NULL
        )
        SELECT o.*,
               (o.amount - s.avg_amount) / s.stddev_amount as z_score
        FROM {ORDERS_TABLE} o
        CROSS JOIN order_stats s
        WHERE ABS((o.amount - s.avg_amount) / s.stddev_amount) > 3
    """,
        name="Statistical outliers in order amounts",
        severity=SeverityLevel.WARNING,
    ),
    # Time-based validations (if you have date columns)
    SQLCheck(
        f"""
        SELECT * FROM {ORDERS_TABLE}
        WHERE order_date IS NOT NULL
        AND TRY_CAST(order_date AS DATE) IS NULL
    """,
        name="Invalid date formats",
        severity=SeverityLevel.WARNING,
    ),
    # Intentional syntax error for testing error handling
    SQLCheck(
        "SELECT * FROMM invalid_table WHERE column IS NULL", name="Syntax error test", severity=SeverityLevel.WARNING
    ),
    # Complex aggregation with window functions
    SQLCheck(
        f"""
        WITH ranked_orders AS (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY amount DESC) as rn
            FROM {ORDERS_TABLE}
            WHERE user_id IS NOT NULL AND amount IS NOT NULL
        )
        SELECT * FROM ranked_orders WHERE rn = 1 AND amount > 1000
    """,
        name="Highest order per user over $1000",
        severity=SeverityLevel.WARNING,
    ),
]

# =============================================================================
# Run Athena Validation
# =============================================================================

print("\n" + "=" * 60)
print("RUNNING ATHENA VALIDATION")
print("=" * 60)

print("Note: This will execute queries against your Athena database.")
print("Ensure you have the necessary permissions and that the tables exist.")
print("Queries will incur Athena costs based on data scanned.")

try:
    print("\nExecuting validation checks...")
    results = validate(
        checks=comprehensive_checks,
        backend="athena",
        backend_options={"session": boto3_session, "database": ATHENA_DATABASE, "workgroup": ATHENA_WORKGROUP},
    )
    print("✓ Validation completed successfully")

except Exception as e:
    print(f"❌ Validation failed: {e}")
    print("This might be due to:")
    print("- Missing AWS credentials")
    print("- Non-existent database or tables")
    print("- Insufficient permissions")
    print("- Network connectivity issues")

    # Create a mock result for demonstration purposes
    print("\nCreating mock results for demonstration...")
    from datetime import datetime

    import polars as pl

    from dqdq.check_result import CheckResult, CheckResultStatus
    from dqdq.results import ValidationResult

    mock_results = []
    for i, check in enumerate(comprehensive_checks[:5]):  # Just first 5 for demo
        if i % 3 == 0:  # Some pass
            status = CheckResultStatus.PASSED
            df_result = pl.DataFrame()
            error_msg = None
        elif i % 3 == 1:  # Some fail
            status = CheckResultStatus.FAILED
            df_result = pl.DataFrame({"sample_column": ["sample_value"]})
            error_msg = None
        else:  # Some error
            status = CheckResultStatus.EXECUTION_ERROR
            df_result = None
            error_msg = "Mock error for demonstration"

        mock_results.append(
            CheckResult(
                check=check,
                ts_execution_start=datetime.now(),
                ts_execution_end=datetime.now(),
                df_result=df_result,
                error_message=error_msg,
                details=None,
            )
        )

    results = ValidationResult(mock_results)
    print("✓ Mock results created for demonstration")

# =============================================================================
# Comprehensive Reporting Examples
# =============================================================================

print("\n" + "=" * 60)
print("COMPREHENSIVE REPORTING EXAMPLES")
print("=" * 60)

# 1. Default string representation
print("\n1. Default Results String Representation:")
print(results)

# 2. All available report types
print("\n2. Summary Report:")
print(results.report("summary"))

print("\n3. Failures Only Report:")
print(results.report("failures"))

print("\n4. Full Detailed Report:")
print(results.report("full"))

print("\n5. Status Overview Report:")
print(results.report("statuses"))

print("\n6. Compact Report:")
print(results.report("compact"))

print("\n7. Report with Different Timezone:")
print(results.report("summary", tz="CET"))

# 3. Custom report configurations
print("\n8. Custom Report - Failures Only with Details:")
custom_config = ReportConfig(
    title="Critical Issues Report - Athena Backend",
    show_passed=False,
    show_details=True,
    show_execution_times=True,
    max_sample_rows=10,
    use_emojis=True,
)
print(results.custom_report(custom_config))

print("\n9. Quick Summary:")
print(results.quick_summary(title="Quick Validation Summary - Athena"))

print("\n10. Failures Only with Details:")
print(results.failures_only(title="Issues Found - Athena", show_details=True))

# 4. Rich console output examples
print("\n" + "=" * 60)
print("RICH CONSOLE OUTPUT EXAMPLES")
print("=" * 60)

print("\n11. Rich Default Report:")
results.print_report()

print("\n12. Rich Custom Report:")
results.print_custom_report(
    title="Comprehensive Validation Results - Athena Backend",
    show_details=True,
    show_execution_times=True,
    timezone="UTC",
)

print("\n13. Rich Quick Summary:")
results.print_quick_summary(title="Quick Overview - Athena")

print("\n14. Rich Failures Only:")
results.print_failures_only(title="Issues Requiring Attention - Athena")

# =============================================================================
# HTML Report Generation
# =============================================================================

print("\n" + "=" * 60)
print("HTML REPORT GENERATION")
print("=" * 60)

html_report = generate_html_report(results, max_rows=15, title="Comprehensive Athena Validation Report")

with open("dqdq_examples/athena_comprehensive.html", "w") as f:
    f.write(html_report)
print("Athena HTML report saved to: athena_comprehensive.html")

# =============================================================================
# AWS S3 Integration
# =============================================================================

print("\n" + "=" * 60)
print("AWS S3 INTEGRATION")
print("=" * 60)

# Write failed check results to S3 (if there are any failures)
if results.any_failed_or_errors():
    try:
        s3_prefix = f"s3://{S3_RESULTS_BUCKET}/dqdq-results/"
        print(f"Writing failed check results to S3: {s3_prefix}")

        write_failed_check_results_to_s3(results=results, s3_prefix=s3_prefix, session=boto3_session)
        print("✓ Failed check results written to S3 successfully")

    except Exception as e:
        print(f"❌ Failed to write to S3: {e}")
        print("This might be due to:")
        print("- Insufficient S3 permissions")
        print("- Non-existent S3 bucket")
        print("- Invalid S3 path")
else:
    print("No failed checks to write to S3")

# =============================================================================
# Athena-Specific Best Practices and Tips
# =============================================================================

print("\n" + "=" * 80)
print("ATHENA-SPECIFIC BEST PRACTICES AND TIPS")
print("=" * 80)

print("""
1. COST OPTIMIZATION:
   - Use LIMIT clauses in SQL checks when possible to reduce data scanned
   - Partition your tables to enable partition pruning
   - Use columnar formats (Parquet, ORC) for better compression and performance

2. PERFORMANCE OPTIMIZATION:
   - Use appropriate data types to minimize storage and improve query performance
   - Consider using CTAS (CREATE TABLE AS SELECT) for complex transformations
   - Use approximate functions (APPROX_COUNT_DISTINCT, APPROX_PERCENTILE) for large datasets

3. SECURITY CONSIDERATIONS:
   - Use IAM roles and policies to control access to Athena and S3
   - Enable CloudTrail logging for audit purposes
   - Consider using AWS Lake Formation for fine-grained access control

4. MONITORING AND ALERTING:
   - Set up CloudWatch alarms for query failures and costs
   - Use AWS Cost Explorer to monitor Athena spending
   - Consider integrating with AWS SNS for automated alerting

5. DATA QUALITY PATTERNS:
   - Implement data freshness checks using table metadata
   - Use statistical functions to detect anomalies
   - Validate referential integrity across tables
   - Check for data drift in ML pipelines
""")

# =============================================================================
# Advanced Athena Validation Patterns
# =============================================================================

print("\n" + "=" * 80)
print("ADVANCED ATHENA VALIDATION PATTERNS")
print("=" * 80)

# Example of advanced validation patterns you can implement
advanced_patterns = [
    {
        "name": "Data Freshness Check",
        "description": "Ensure data is updated within expected timeframes",
        "sql": f"""
            SELECT table_name,
                   last_updated,
                   CURRENT_TIMESTAMP - last_updated as hours_since_update
            FROM information_schema.tables
            WHERE table_schema = '{ATHENA_DATABASE}'
            AND CURRENT_TIMESTAMP - last_updated > INTERVAL '24' HOUR
        """,
    },
    {
        "name": "Schema Drift Detection",
        "description": "Detect unexpected changes in table schemas",
        "sql": f"""
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = '{ATHENA_DATABASE}'
            AND table_name IN ('{USERS_TABLE}', '{ORDERS_TABLE}', '{PRODUCTS_TABLE}')
            ORDER BY table_name, ordinal_position
        """,
    },
    {
        "name": "Data Volume Anomaly Detection",
        "description": "Detect unusual changes in data volume",
        "sql": f"""
            WITH daily_counts AS (
                SELECT DATE(order_date) as order_date,
                       COUNT(*) as daily_count
                FROM {ORDERS_TABLE}
                WHERE order_date >= CURRENT_DATE - INTERVAL '30' DAY
                GROUP BY DATE(order_date)
            ),
            stats AS (
                SELECT AVG(daily_count) as avg_count,
                       STDDEV(daily_count) as stddev_count
                FROM daily_counts
            )
            SELECT d.order_date, d.daily_count,
                   ABS(d.daily_count - s.avg_count) / s.stddev_count as z_score
            FROM daily_counts d
            CROSS JOIN stats s
            WHERE ABS(d.daily_count - s.avg_count) / s.stddev_count > 2
        """,
    },
]

print("Advanced validation patterns you can implement:")
for i, pattern in enumerate(advanced_patterns, 1):
    print(f"\n{i}. {pattern['name']}:")
    print(f"   Description: {pattern['description']}")
    print(f"   SQL Pattern: {pattern['sql'][:100]}...")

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


print_validation_stats(results, "Athena Validation Results")

print("\n" + "=" * 80)
print("ATHENA BACKEND COMPREHENSIVE EXAMPLE COMPLETED")
print("=" * 80)
print("\nGenerated files:")
print("- athena_comprehensive.html")
if results.any_failed_or_errors():
    print(f"- S3 results at: s3://{S3_RESULTS_BUCKET}/dqdq-results/")
print("\nThis example demonstrated:")
print("✓ Available check types for Athena (NotNull, SQLCheck)")
print("✓ Both severity levels (CRITICAL, WARNING)")
print("✓ SQL-based validation against Athena tables")
print("✓ All reporting formats and configurations")
print("✓ HTML report generation")
print("✓ Rich console output")
print("✓ Error handling and AWS integration")
print("✓ S3 integration for failed results")
print("✓ Advanced SQL patterns for data quality")
print("✓ Cost and performance optimization tips")
print("✓ Security and monitoring best practices")
print("\nNote: Athena backend is designed for validating existing tables,")
print("so it has different capabilities compared to DataFrame backends.")
