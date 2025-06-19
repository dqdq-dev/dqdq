"""
Example usage of Trino backend for DQDQ data quality checks.

This example demonstrates how to use the Trino backend to run data quality checks
against tables in Trino.

Prerequisites:
- Install trino: pip install trino
- Have access to a Trino cluster
"""

from dqdq import validate
from dqdq.backends.base import get_backend_by_name
from dqdq.checks import NotNull, Unique, SQLCheck

# Example 1: Basic connection without authentication
backend = get_backend_by_name(
    "trino",
    host="your-trino-host",
    port=8080,
    user="your-username",
    catalog="hive",  # or whatever catalog you're using
    schema="default"
)

# Example 2: Using basic authentication
# from trino.auth import BasicAuthentication
# backend = get_backend_by_name(
#     "trino",
#     host="your-trino-host",
#     port=8080,
#     user="your-username",
#     catalog="hive",
#     schema="default",
#     auth=BasicAuthentication("username", "password")
# )

# Example 3: Using JWT authentication
# from trino.auth import JWTAuthentication
# backend = get_backend_by_name(
#     "trino",
#     host="your-trino-host",
#     port=8080,
#     user="your-username",
#     catalog="hive",
#     schema="default",
#     auth=JWTAuthentication("your-jwt-token")
# )

# Example 4: Using Kerberos authentication
# from trino.auth import KerberosAuthentication
# backend = get_backend_by_name(
#     "trino",
#     host="your-trino-host",
#     port=8080,
#     user="your-username",
#     catalog="hive",
#     schema="default",
#     auth=KerberosAuthentication()
# )

# Define your data quality checks
checks = [
    # Check for null values in a specific column
    NotNull(table="your_table", column="id"),

    # Check for unique values across multiple columns
    Unique(table="your_table", columns=["email"]),

    # Custom SQL check for email format validation
    SQLCheck(
        name="check_valid_email_format",
        query="""
        SELECT * FROM your_table
        WHERE email IS NOT NULL
        AND NOT regexp_like(email, '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        """
    ),

    # Check for data freshness (records from last 7 days)
    SQLCheck(
        name="check_data_freshness",
        query="""
        SELECT COUNT(*) as old_records_count
        FROM your_table
        WHERE created_date < current_date - interval '7' day
        """
    ),

    # Check for valid status values
    SQLCheck(
        name="check_valid_status",
        query="""
        SELECT * FROM your_table
        WHERE status NOT IN ('active', 'inactive', 'pending')
        """
    ),

    # Check for data distribution across partitions
    SQLCheck(
        name="check_partition_distribution",
        query="""
        SELECT partition_date, COUNT(*) as record_count
        FROM your_table
        GROUP BY partition_date
        HAVING COUNT(*) < 100  -- Flag partitions with too few records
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
        print(f"Error running Trino validation: {e}")
