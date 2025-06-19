import traceback
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

import awswrangler as wr
import polars as pl

if TYPE_CHECKING:
    import boto3
else:
    try:
        import boto3
    except ImportError:
        boto3 = None

from ..checks import BaseCheck, NotNull, NotNullAnd, NotNullOr, SQLCheck, Unique, UniqueAll, UniqueAllExcept
from ..results import CheckResult, SpecificCheckResult
from .base import Backend


class AthenaBackend(Backend):
    def __init__(self, session: Optional[Any] = None, database: str = "", workgroup: str = "primary"):
        if not database:
            raise ValueError("AthenaBackend requires a database name.")

        try:
            self.session = session or boto3.Session()
            # Sanity check to ensure session is valid
            sts = self.session.client("sts")
            sts.get_caller_identity()
        except Exception as e:
            raise RuntimeError(
                "Failed to create a valid boto3 session. Either provide a valid session explicitly via `session=` or ensure "
                "that either a [default] AWS profile or environment variables are configured correctly."
            ) from e

        self.database = database
        self.workgroup = workgroup

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        return [self._run_check(check) for check in checks]

    def _get_table_columns(self, table_name: str) -> list[str]:
        """Get all column names for a table."""
        query = f"""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = '{self.database}'
            AND table_name = '{table_name}'
            ORDER BY ordinal_position
        """
        try:
            df = wr.athena.read_sql_query(
                sql=query,
                database=self.database,
                boto3_session=self.session,
                ctas_approach=False,
            )
            return df["column_name"].tolist()
        except Exception:
            describe_query = f"DESCRIBE {table_name}"
            try:
                df = wr.athena.read_sql_query(
                    sql=describe_query,
                    database=self.database,
                    boto3_session=self.session,
                    ctas_approach=False,
                )
                return df["col_name"].tolist()
            except Exception as err2:
                raise RuntimeError(f"Could not get column information for table {table_name}") from err2

    def _run_check(self, check: BaseCheck) -> CheckResult:
        import logging

        logging.info(f"Running: {check.computed_name}")
        start = datetime.now()

        if isinstance(check, SQLCheck):
            formatted_query = self.format_sql(check.query)
            result = _run_sql_check(formatted_query, self.database, self.session)
        elif isinstance(check, NotNull):
            compiled_query = _compile_not_null_check_query(check=check)
            formatted_query = self.format_sql(compiled_query)
            result = _run_sql_check(compiled_query, self.database, self.session)
        elif isinstance(check, NotNullAnd):
            compiled_query = _compile_not_null_and_check_query(check=check)
            result = _run_sql_check(compiled_query, self.database, self.session)
        elif isinstance(check, NotNullOr):
            compiled_query = _compile_not_null_or_check_query(check=check)
            result = _run_sql_check(compiled_query, self.database, self.session)
        elif isinstance(check, Unique):
            compiled_query = _compile_unique_check_query(check=check)
            result = _run_sql_check(compiled_query, self.database, self.session)
        elif isinstance(check, UniqueAll):
            compiled_query = _compile_unique_all_check_query(check=check, backend=self)
            result = _run_sql_check(compiled_query, self.database, self.session)
        elif isinstance(check, UniqueAllExcept):
            compiled_query = _compile_unique_except_check_query(check=check, backend=self)
            result = _run_sql_check(compiled_query, self.database, self.session)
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


def _run_sql_check(query: str, database: str, session: Any) -> SpecificCheckResult:
    """Execute a SQL query against Athena and return results."""
    df_result = pl.DataFrame()
    error_message = None

    try:
        df = wr.athena.read_sql_query(
            sql=query,
            database=database,
            boto3_session=session,
            ctas_approach=True,
        )
        df_result = pl.from_pandas(df)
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


def _compile_unique_all_check_query(check: UniqueAll, backend: "AthenaBackend") -> str:
    """Find duplicate rows across all columns."""
    # Get all columns from the table
    if check.table is None:
        raise ValueError("UniqueAll check requires a table name")
    all_columns = backend._get_table_columns(check.table)

    # Quote column names to handle special characters and reserved words
    quoted_columns = [f'"{col}"' for col in all_columns]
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


def _compile_unique_except_check_query(check: UniqueAllExcept, backend: "AthenaBackend") -> str:
    """Find duplicate rows excluding specified columns."""
    if check.table is None:
        raise ValueError("UniqueAllExcept check requires a table name")
    all_columns = backend._get_table_columns(check.table)

    # Filter out the excluded columns
    include_columns = [col for col in all_columns if col not in check.exclude_columns]

    if not include_columns:
        raise ValueError(f"No columns left to group by after excluding {check.exclude_columns}")

    # Quote column names to handle special characters and reserved words
    quoted_columns = [f'"{col}"' for col in include_columns]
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
