import traceback
from datetime import datetime
from typing import TYPE_CHECKING, Any

import polars as pl

if TYPE_CHECKING:
    from google.cloud import bigquery

from ..checks import BaseCheck, NotNull, NotNullAnd, NotNullOr, SQLCheck, Unique, UniqueAll, UniqueAllExcept
from ..results import CheckResult, SpecificCheckResult
from .base import Backend


class BigQueryBackend(Backend):
    """BigQuery backend that accepts a pre-configured BigQuery client.

    Users are responsible for creating and configuring their own BigQuery client
    with appropriate credentials and settings.
    """

    REQUIRED_OPTIONS = ("client",)

    def __init__(self, client: bigquery.Client):
        """Initialize BigQuery backend with a user-provided client.

        Args:
            client: A configured google.cloud.bigquery.Client instance

        Raises:
            ValueError: If client is None or invalid
            RuntimeError: If client connection test fails
        """
        if client is None:
            raise ValueError("BigQueryBackend requires a valid BigQuery client instance.")

        # Validate that it's actually a BigQuery client
        if not isinstance(client, bigquery.Client):
            raise TypeError("Provided client must be a google.cloud.bigquery.Client instance.")

        # Test the connection
        try:
            # Simple query to verify connection works
            client.query("SELECT 1 as test").result()
        except Exception as e:
            raise RuntimeError(
                "Failed to execute test query with provided BigQuery client. "
                "Please ensure the client is properly configured with valid credentials and permissions."
            ) from e

        self.client = client
        self.project_id = client.project

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        """Execute validation checks against BigQuery."""
        return [self._run_check(check) for check in checks]

    def _get_table_columns(self, table_name: str) -> list[str]:
        """Get all column names for a table."""
        try:
            table_ref = self.client.get_table(table_name)
            return [field.name for field in table_ref.schema]
        except Exception as err:
            raise RuntimeError(f"Could not get column information for table {table_name}") from err

    def _run_check(self, check: BaseCheck) -> CheckResult:
        import logging

        logging.info(f"Running: {check.computed_name}")
        start = datetime.now()

        if isinstance(check, SQLCheck):
            formatted_query = self.format_sql(check.query)
            result = _run_sql_check(formatted_query, self.client)
        elif isinstance(check, NotNull):
            compiled_query = _compile_not_null_check_query(check=check)
            formatted_query = self.format_sql(compiled_query)
            result = _run_sql_check(compiled_query, self.client)
        elif isinstance(check, NotNullAnd):
            compiled_query = _compile_not_null_and_check_query(check=check)
            result = _run_sql_check(compiled_query, self.client)
        elif isinstance(check, NotNullOr):
            compiled_query = _compile_not_null_or_check_query(check=check)
            result = _run_sql_check(compiled_query, self.client)
        elif isinstance(check, Unique):
            compiled_query = _compile_unique_check_query(check=check)
            result = _run_sql_check(compiled_query, self.client)
        elif isinstance(check, UniqueAll):
            compiled_query = _compile_unique_all_check_query(check=check, backend=self)
            result = _run_sql_check(compiled_query, self.client)
        elif isinstance(check, UniqueAllExcept):
            compiled_query = _compile_unique_except_check_query(check=check, backend=self)
            result = _run_sql_check(compiled_query, self.client)
        else:
            raise NotImplementedError(f"Unsupported check type: {type(check)}")

        end = datetime.now()
        return CheckResult(
            check=check,
            ts_execution_start=start,
            ts_execution_end=end,
            df_result=result.df_result,
            error_message=result.error_message,
            details=result.details,
        )


def _run_sql_check(query: str, client: Any) -> SpecificCheckResult:
    """Execute a SQL query against BigQuery and return results."""
    df_result = pl.DataFrame()
    error_message = None

    try:
        query_job = client.query(query)
        df_pandas = query_job.to_dataframe()
        df_result = pl.from_pandas(df_pandas)
    except Exception:
        error_message = traceback.format_exc()

    return SpecificCheckResult(df_result=df_result, error_message=error_message, details=query)


def _compile_not_null_check_query(check: NotNull) -> str:
    return f"SELECT * FROM {check.table} WHERE {check.column} IS NULL"


def _compile_not_null_and_check_query(check: NotNullAnd) -> str:
    """Check that ALL specified columns are null (AND condition)."""
    where_clause = " AND ".join(f"{col} IS NULL" for col in check.columns)
    return f"SELECT * FROM {check.table} WHERE {where_clause}"


def _compile_not_null_or_check_query(check: NotNullOr) -> str:
    """Check that ANY of the specified columns are null (OR condition)."""
    where_clause = " OR ".join(f"{col} IS NULL" for col in check.columns)
    return f"SELECT * FROM {check.table} WHERE {where_clause}"


def _compile_unique_check_query(check: Unique) -> str:
    """Find duplicate values across specified columns."""
    cols = ", ".join(check.columns)
    return f"""
        WITH counts AS (
            SELECT COUNT(*) AS count_occurrence, {cols}
            FROM {check.table}
            GROUP BY {cols}
            HAVING COUNT(*) > 1
        )
        SELECT * FROM counts
        ORDER BY count_occurrence DESC, {cols}
    """


def _compile_unique_all_check_query(check: UniqueAll, backend: "BigQueryBackend") -> str:
    """Find duplicate rows across all columns."""
    # Get all columns from the table
    table = check.table
    if table is None:
        raise ValueError("UniqueAll check requires a table name")

    all_columns = backend._get_table_columns(table)

    # Quote column names to handle special characters and reserved words
    quoted_columns = [f"`{col}`" for col in all_columns]
    cols_str = ", ".join(quoted_columns)

    return f"""
        WITH duplicate_check AS (
            SELECT
                COUNT(*) AS count_occurrence,
                {cols_str}
            FROM {check.table}
            GROUP BY {cols_str}
            HAVING COUNT(*) > 1
        )
        SELECT * FROM duplicate_check
        ORDER BY count_occurrence DESC
    """


def _compile_unique_except_check_query(check: UniqueAllExcept, backend: "BigQueryBackend") -> str:
    """Find duplicate rows excluding specified columns."""
    table = check.table
    if table is None:
        raise ValueError("UniqueAllExcept check requires a table name")

    all_columns = backend._get_table_columns(table)

    # Filter out the excluded columns
    include_columns = [col for col in all_columns if col not in check.exclude_columns]

    if not include_columns:
        raise ValueError(f"No columns left to group by after excluding {check.exclude_columns}")

    # Quote column names to handle special characters and reserved words
    quoted_columns = [f"`{col}`" for col in include_columns]
    cols_str = ", ".join(quoted_columns)

    return f"""
        WITH duplicate_check AS (
            SELECT
                COUNT(*) AS count_occurrence,
                {cols_str}
            FROM {check.table}
            GROUP BY {cols_str}
            HAVING COUNT(*) > 1
        )
        SELECT * FROM duplicate_check
        ORDER BY count_occurrence DESC
    """


# Example usage documentation
"""
Usage Examples:

1. Basic usage with default credentials:
```python
from google.cloud import bigquery
from your_library import validate, BigQueryBackend

# User creates their own client
client = bigquery.Client(project="my-project")
bq_backend = BigQueryBackend(client=client)

results = validate(checks=checks, backend=bq_backend)
```

2. Usage with explicit credentials:
```python
from google.cloud import bigquery
from google.oauth2 import service_account

# User handles their own authentication
credentials = service_account.Credentials.from_service_account_file(
    "path/to/service-account-key.json"
)
client = bigquery.Client(project="my-project", credentials=credentials)
bq_backend = BigQueryBackend(client=client)

results = validate(checks=checks, backend=bq_backend)
```

3. Usage with user authentication:
```python
from google.cloud import bigquery
from google.auth import default

# User handles authentication method
credentials, project = default()
client = bigquery.Client(project=project, credentials=credentials)
bq_backend = BigQueryBackend(client=client)

results = validate(checks=checks, backend=bq_backend)
```
"""
