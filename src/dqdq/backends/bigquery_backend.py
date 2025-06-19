import traceback
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

import polars as pl

if TYPE_CHECKING:
    from google.cloud import bigquery
else:
    try:
        from google.cloud import bigquery
    except ImportError:
        bigquery = None

from ..checks import BaseCheck, NotNull, NotNullAnd, NotNullOr, SQLCheck, Unique, UniqueAll, UniqueAllExcept
from ..results import CheckResult, SpecificCheckResult
from .base import Backend


class BigQueryBackend(Backend):
    REQUIRED_OPTIONS = ["project_id"]
    
    def __init__(self, project_id: str, dataset_id: str = "", credentials: Optional[Any] = None):
        if not project_id:
            raise ValueError("BigQueryBackend requires a project_id.")

        try:
            if credentials:
                self.client = bigquery.Client(project=project_id, credentials=credentials)
            else:
                self.client = bigquery.Client(project=project_id)
            
            # Test connection
            self.client.query("SELECT 1").result()
        except Exception as e:
            raise RuntimeError(
                "Failed to create a valid BigQuery client. Either provide valid credentials explicitly via `credentials=` or ensure "
                "that default credentials are configured correctly (e.g., via GOOGLE_APPLICATION_CREDENTIALS environment variable)."
            ) from e

        self.project_id = project_id
        self.dataset_id = dataset_id

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        return [self._run_check(check) for check in checks]

    def _get_table_columns(self, table_name: str) -> list[str]:
        """Get all column names for a table."""
        # Handle table name with dataset prefix
        if "." in table_name:
            full_table_name = table_name
        elif self.dataset_id:
            full_table_name = f"{self.dataset_id}.{table_name}"
        else:
            full_table_name = table_name

        try:
            table_ref = self.client.get_table(full_table_name)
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
    if check.table is None:
        raise ValueError("UniqueAll check requires a table name")
    all_columns = backend._get_table_columns(check.table)

    # Quote column names to handle special characters and reserved words
    quoted_columns = [f'`{col}`' for col in all_columns]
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
    if check.table is None:
        raise ValueError("UniqueAllExcept check requires a table name")
    all_columns = backend._get_table_columns(check.table)

    # Filter out the excluded columns
    include_columns = [col for col in all_columns if col not in check.exclude_columns]

    if not include_columns:
        raise ValueError(f"No columns left to group by after excluding {check.exclude_columns}")

    # Quote column names to handle special characters and reserved words
    quoted_columns = [f'`{col}`' for col in include_columns]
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
