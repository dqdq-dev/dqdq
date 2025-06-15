"""
Demo: Using PythonCheck for arbitrary Python logic validation

PythonCheck allows you to execute arbitrary Python logic on dataframes,
giving you maximum flexibility for custom validation scenarios.

This example demonstrates various ways to use PythonCheck:
1. Simple dataframe filtering (return failed rows)
2. Boolean validation (return True/False)
3. Complex validation with custom details
4. Multi-dataframe validation
5. API validation example
"""

import polars as pl
import requests
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
from dqdq.checks import PythonCheck, SeverityLevel

# Sample data for demonstration
df_users = pl.DataFrame({
    'user_id': [1, 2, 3, 4, 5],
    'name': ['Alice', 'Bob', 'Charlie', '', 'Eve'],
    'email': ['alice@example.com', 'bob@invalid', 'charlie@example.com', 'david@example.com', 'eve@example.com'],
    'age': [25, -5, 30, 35, 150],  # Invalid ages: -5 and 150
    'registration_date': ['2023-01-01', '2023-02-01', '2023-03-01', '2023-04-01', '2023-05-01']
})

df_orders = pl.DataFrame({
    'order_id': [101, 102, 103, 104],
    'user_id': [1, 2, 3, 999],  # user_id 999 doesn't exist in users table
    'amount': [100.0, 250.0, 75.0, 300.0],
    'order_date': ['2023-06-01', '2023-06-02', '2023-06-03', '2023-06-04']
})

print("=== PythonCheck Examples ===\n")

# Example 1: Simple validation - return failed rows
def validate_age_range(df):
    """Return rows where age is outside valid range (0-120)"""
    return df.filter((pl.col("age") < 0) | (pl.col("age") > 120))

# Example 2: Email format validation with details
def validate_email_format(df):
    """Validate email format and return details"""
    invalid_emails = df.filter(~pl.col("email").str.contains("@"))
    details = f"Found {len(invalid_emails)} invalid email formats"
    return invalid_emails, details

# Example 3: Boolean validation - check if dataframe has minimum rows
def validate_minimum_records(df):
    """Check if dataframe has at least 3 records"""
    return len(df) >= 3

# Example 4: Complex business logic validation
def validate_name_not_empty(df):
    """Check for empty names and provide context"""
    empty_names = df.filter(pl.col("name") == "")
    if len(empty_names) > 0:
        details = f"Found {len(empty_names)} users with empty names. User IDs: {empty_names['user_id'].to_list()}"
        return empty_names, details
    return empty_names

# Example 5: Multi-dataframe referential integrity check
def validate_user_references(dfs):
    """Check if all order user_ids exist in users table"""
    if isinstance(dfs, dict):
        users_df = dfs.get('users')
        orders_df = dfs.get('orders')
        
        if users_df is None or orders_df is None:
            return pl.DataFrame({"error": ["Missing required dataframes"]}), "Users or Orders dataframe not found"
        
        # Find orders with user_ids that don't exist in users table
        valid_user_ids = users_df['user_id'].to_list()
        invalid_orders = orders_df.filter(~pl.col("user_id").is_in(valid_user_ids))
        
        details = f"Found {len(invalid_orders)} orders with invalid user references"
        return invalid_orders, details
    else:
        # Single dataframe passed
        return pl.DataFrame({"error": ["Expected multiple dataframes"]}), "Single dataframe validation not supported"

# Example 6: API validation (simulated)
def validate_email_against_api(df):
    """
    Simulate validating emails against an external API
    In real scenarios, you might call an actual API service
    """
    # Simulate API call (in real use, you'd call requests.post() or similar)
    def mock_api_check(email):
        # Mock logic: emails with 'invalid' are considered bad
        return 'invalid' not in email
    
    # Check each email
    invalid_emails = []
    for row in df.iter_rows(named=True):
        if not mock_api_check(row['email']):
            invalid_emails.append(row)
    
    if invalid_emails:
        invalid_df = pl.DataFrame(invalid_emails)
        details = f"API validation failed for {len(invalid_emails)} emails"
        return invalid_df, details
    
    return pl.DataFrame(), "All emails passed API validation"

# Example 7: Statistical validation
def validate_age_distribution(df):
    """Check if age distribution is reasonable"""
    mean_age = df['age'].mean()
    std_age = df['age'].std()
    
    # Check for outliers (more than 3 standard deviations from mean)
    outliers = df.filter(
        (pl.col("age") > mean_age + 3 * std_age) | 
        (pl.col("age") < mean_age - 3 * std_age)
    )
    
    details = f"Mean age: {mean_age:.1f}, Std: {std_age:.1f}, Found {len(outliers)} outliers"
    return outliers, details

# Create the checks
checks = [
    PythonCheck(
        check_function=validate_age_range,
        table="users",
        name="Age Range Validation",
        description="Validate ages are between 0 and 120",
        severity=SeverityLevel.CRITICAL
    ),
    
    PythonCheck(
        check_function=validate_email_format,
        table="users", 
        name="Email Format Validation",
        severity=SeverityLevel.WARNING
    ),
    
    PythonCheck(
        check_function=validate_minimum_records,
        table="users",
        name="Minimum Records Check",
        description="Ensure users table has at least 3 records"
    ),
    
    PythonCheck(
        check_function=validate_name_not_empty,
        table="users",
        name="Name Not Empty Check"
    ),
    
    PythonCheck(
        check_function=validate_user_references,
        name="Referential Integrity Check",
        description="Validate order user_ids exist in users table"
        # Note: no table specified, so all dataframes will be passed
    ),
    
    PythonCheck(
        check_function=validate_email_against_api,
        table="users",
        name="Email API Validation",
        description="Validate emails against external API",
        severity=SeverityLevel.WARNING
    ),
    
    PythonCheck(
        check_function=validate_age_distribution,
        table="users",
        name="Age Distribution Check",
        description="Check for age outliers using statistical analysis"
    )
]

# Run the validation
print("Running PythonCheck validations...\n")

results = validate(
    backend=PolarsBackend(),
    checks=checks,
    dfs={"users": df_users, "orders": df_orders}
)

# Print results
print(results.report("full"))

print("\n=== Individual Check Results ===")
for result in results.results:
    print(f"\n{result.check.computed_name}: {result.status.value}")
    if result.details:
        print(f"  Details: {result.details}")
    if result.status.value == "FAILED" and result.df_result is not None and len(result.df_result) > 0:
        print(f"  Failed rows: {len(result.df_result)}")
        print(f"  Sample: {result.df_result.head(3)}")

print("\n=== Advanced Usage Tips ===")
print("""
1. Return Types:
   - DataFrame: Rows that failed the check (empty = all passed)
   - Boolean: True = passed, False = failed
   - Tuple: (result, details_string) for additional context

2. Function Signatures:
   - Single table: def check_func(df) -> result
   - Multiple tables: def check_func(dfs_dict) -> result

3. Error Handling:
   - Exceptions in your function are caught and reported as execution errors
   - Always handle edge cases in your validation logic

4. Performance:
   - Use vectorized operations when possible
   - Consider lazy evaluation for large datasets
   - Cache expensive computations if running multiple checks

5. Integration:
   - Combine with existing checks (NotNull, Unique, etc.)
   - Use different severity levels (WARNING vs CRITICAL)
   - Leverage the reporting system for comprehensive validation reports
""")
