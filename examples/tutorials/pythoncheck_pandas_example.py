"""
Demo: PythonCheck with Pandas Backend

This example demonstrates that PythonCheck works seamlessly with different backends,
including the Pandas backend.
"""

import pandas as pd
from dqdq.backends.pandas_backend import PandasBackend
from dqdq.validate import validate
from dqdq.checks import PythonCheck, SeverityLevel

# Sample data using pandas
df_users = pd.DataFrame({
    'user_id': [1, 2, 3, 4, 5],
    'name': ['Alice', 'Bob', 'Charlie', '', 'Eve'],
    'email': ['alice@example.com', 'bob@invalid', 'charlie@example.com', 'david@example.com', 'eve@example.com'],
    'age': [25, -5, 30, 35, 150],  # Invalid ages: -5 and 150
    'salary': [50000, 60000, 70000, 80000, 90000]
})

print("=== PythonCheck with Pandas Backend ===\n")
print("Sample data:")
print(df_users)
print()

# Example 1: Simple validation using pandas operations
def validate_age_range_pandas(df):
    """Return rows where age is outside valid range using pandas"""
    return df[(df['age'] < 0) | (df['age'] > 120)]

# Example 2: Salary validation with details
def validate_salary_range(df):
    """Check salary ranges and provide statistics"""
    invalid_salaries = df[(df['salary'] < 30000) | (df['salary'] > 200000)]
    mean_salary = df['salary'].mean()
    details = f"Mean salary: ${mean_salary:,.2f}, Found {len(invalid_salaries)} out-of-range salaries"
    return invalid_salaries, details

# Example 3: Boolean check for data completeness
def validate_data_completeness(df):
    """Check if we have complete data (no missing values in critical columns)"""
    critical_columns = ['user_id', 'name', 'email']
    missing_data = df[critical_columns].isnull().any().any()
    return not missing_data  # Return True if no missing data

# Example 4: Complex validation combining multiple conditions
def validate_user_profile_quality(df):
    """Comprehensive user profile quality check"""
    issues = []
    
    # Check for empty names
    empty_names = df[df['name'].str.strip() == '']
    if len(empty_names) > 0:
        issues.extend(empty_names.to_dict('records'))
    
    # Check for invalid email formats (simple check)
    invalid_emails = df[~df['email'].str.contains('@', na=False)]
    if len(invalid_emails) > 0:
        issues.extend(invalid_emails.to_dict('records'))
    
    if issues:
        # Convert back to DataFrame for consistent return type
        issues_df = pd.DataFrame(issues).drop_duplicates()
        details = f"Found {len(issues_df)} users with profile quality issues"
        return issues_df, details
    
    return pd.DataFrame(), "All user profiles meet quality standards"

# Create the checks
checks = [
    PythonCheck(
        check_function=validate_age_range_pandas,
        table="df",
        name="Age Range Validation (Pandas)",
        description="Validate ages are between 0 and 120 using pandas operations",
        severity=SeverityLevel.CRITICAL
    ),
    
    PythonCheck(
        check_function=validate_salary_range,
        table="df",
        name="Salary Range Check",
        description="Check salary ranges with statistics",
        severity=SeverityLevel.WARNING
    ),
    
    PythonCheck(
        check_function=validate_data_completeness,
        table="df",
        name="Data Completeness Check",
        description="Ensure no missing values in critical columns"
    ),
    
    PythonCheck(
        check_function=validate_user_profile_quality,
        table="df",
        name="User Profile Quality Check",
        description="Comprehensive profile quality validation"
    )
]

# Run the validation with Pandas backend
print("Running PythonCheck validations with Pandas backend...\n")

results = validate(
    backend=PandasBackend(),
    checks=checks,
    df=df_users,
)

# Print results
print(results.report("full"))

print("\n=== Backend Compatibility Notes ===")
print("""
PythonCheck is designed to work with any backend by:

1. **Automatic DataFrame Conversion**: The backend automatically converts 
   your function's return values to Polars DataFrames for consistent reporting.

2. **Flexible Input**: Your validation functions receive the native DataFrame 
   type (pandas.DataFrame with PandasBackend, polars.DataFrame with PolarsBackend).

3. **Error Handling**: Exceptions in your functions are caught and reported 
   regardless of the backend used.

4. **Consistent Interface**: The same PythonCheck code works across all backends
   without modification.

This means you can:
- Write validation functions using the DataFrame library you're most comfortable with
- Switch backends without changing your validation logic
- Mix PythonCheck with built-in checks seamlessly
""")
