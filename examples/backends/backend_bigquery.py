"""
Example usage of BigQuery backend for DQDQ data quality checks.

This example demonstrates how to use the BigQuery backend to run data quality checks
against tables in Google BigQuery.

Prerequisites:
- Install google-cloud-bigquery: pip install google-cloud-bigquery
- Set up Google Cloud credentials (GOOGLE_APPLICATION_CREDENTIALS environment variable)
- Or provide credentials explicitly when creating the backend
"""

from dqdq import validate
from dqdq.backends.base import get_backend_by_name
from dqdq.checks import NotNull, Unique, SQLCheck

# Example 1: Using default credentials (from environment)
bq_backend = get_backend_by_name(
    "bigquery",
    project_id="your-gcp-project-id",
    dataset_id="your_dataset"  # Optional: default dataset
)

# Example 2: Using explicit credentials
# from google.oauth2 import service_account
# credentials = service_account.Credentials.from_service_account_file("path/to/service-account.json")
# backend = get_backend_by_name(
#     "bigquery",
#     project_id="your-gcp-project-id",
#     dataset_id="your_dataset",
#     credentials=credentials
# )

# Define your data quality checks
checks = [
    # Check for null values in a specific column
    NotNull(table="your_table", column="id"),

    # Check for unique values across multiple columns
    Unique(table="your_table", columns=["email"]),

    # Custom SQL check
    SQLCheck(
        name="check_valid_email_format",
        query="""
        SELECT * FROM your_table
        WHERE email IS NOT NULL
        AND NOT REGEXP_CONTAINS(email, r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        """
    ),

    # Check for data freshness (records from last 7 days)
    SQLCheck(
        name="check_data_freshness",
        query="""
        SELECT COUNT(*) as old_records_count
        FROM your_table
        WHERE created_date < DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
        """
    )
]

results = validate(checks=checks,
                   backend=bq_backend)

# Check reporting.py for nicer looking reports
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("full"))
