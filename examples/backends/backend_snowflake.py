"""
Example usage of Snowflake backend for DQDQ data quality checks.

This example demonstrates how to use the Snowflake backend to run data quality checks
against tables in Snowflake.

Prerequisites:
- Install snowflake-connector-python: pip install snowflake-connector-python
- Have Snowflake account credentials
"""

from dqdq import validate
from dqdq.backends.base import get_backend_by_name
from dqdq.checks import NotNull, Unique, SQLCheck

# Example 1: Using password authentication
backend = get_backend_by_name(
    "snowflake",
    account="your-account.snowflakecomputing.com",
    user="your_username",
    password="your_password",
    database="YOUR_DATABASE",
    schema="YOUR_SCHEMA",
    warehouse="YOUR_WAREHOUSE",
    role="YOUR_ROLE"
)

# Example 2: Using key-pair authentication
# import os
# from cryptography.hazmat.primitives import serialization
# 
# with open("path/to/rsa_key.p8", "rb") as key:
#     p_key = serialization.load_pem_private_key(
#         key.read(),
#         password=os.environ['PRIVATE_KEY_PASSPHRASE'].encode(),
#     )
# 
# pkb = p_key.private_bytes(
#     encoding=serialization.Encoding.DER,
#     format=serialization.PrivateFormat.PKCS8,
#     encryption_algorithm=serialization.NoEncryption()
# )
# 
# backend = get_backend_by_name(
#     "snowflake",
#     account="your-account.snowflakecomputing.com",
#     user="your_username",
#     private_key=pkb,
#     database="YOUR_DATABASE",
#     schema="YOUR_SCHEMA",
#     warehouse="YOUR_WAREHOUSE",
#     role="YOUR_ROLE"
# )

# Example 3: Using SSO authentication
# backend = get_backend_by_name(
#     "snowflake",
#     account="your-account.snowflakecomputing.com",
#     user="your_username",
#     authenticator="externalbrowser",
#     database="YOUR_DATABASE",
#     schema="YOUR_SCHEMA",
#     warehouse="YOUR_WAREHOUSE",
#     role="YOUR_ROLE"
# )

# Define your data quality checks
checks = [
    # Check for null values in a specific column
    NotNull(table="YOUR_TABLE", column="ID"),
    
    # Check for unique values across multiple columns
    Unique(table="YOUR_TABLE", columns=["EMAIL"]),
    
    # Custom SQL check for email format validation
    SQLCheck(
        name="check_valid_email_format",
        query="""
        SELECT * FROM YOUR_TABLE 
        WHERE EMAIL IS NOT NULL 
        AND NOT REGEXP_LIKE(EMAIL, '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$')
        """
    ),
    
    # Check for data freshness (records from last 7 days)
    SQLCheck(
        name="check_data_freshness",
        query="""
        SELECT COUNT(*) as old_records_count
        FROM YOUR_TABLE 
        WHERE CREATED_DATE < DATEADD(day, -7, CURRENT_DATE())
        """
    ),
    
    # Check for valid status values
    SQLCheck(
        name="check_valid_status",
        query="""
        SELECT * FROM YOUR_TABLE 
        WHERE STATUS NOT IN ('ACTIVE', 'INACTIVE', 'PENDING')
        """
    )
]

# Run the validation
if __name__ == "__main__":
    try:
        results = validate(checks, backend)
        
        # Print results
        for result in results:
            print(f"Check: {result.check.computed_name}")
            print(f"Status: {'PASSED' if result.passed else 'FAILED'}")
            if not result.passed:
                print(f"Failed rows: {len(result.df_result)}")
                if len(result.df_result) > 0:
                    print(result.df_result.head())
            print("-" * 50)
            
    except Exception as e:
        print(f"Error running Snowflake validation: {e}")
