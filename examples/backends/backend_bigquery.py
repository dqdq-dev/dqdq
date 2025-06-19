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
backend = get_backend_by_name(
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
        print(f"Error running BigQuery validation: {e}")
