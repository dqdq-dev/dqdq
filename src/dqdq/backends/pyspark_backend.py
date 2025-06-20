import traceback
from datetime import datetime
from typing import Any, Optional

import polars as pl
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import col

from ..checks import (
    BaseCheck,
    NotNull,
    NotNullAnd,
    NotNullOr,
    SQLCheck,
    TemplatedCheck,
    Unique,
    UniqueAll,
    UniqueAllExcept,
)
from ..results import CheckResult, SpecificCheckResult
from .base import DataFrameBackend
from .base_dataframe_backend import SQLBackendMixin


class SparkSQLMixin(SQLBackendMixin):
    """Mixin class providing Spark SQL functionality."""

    def __init__(self, spark: SparkSession):
        if spark is None:
            raise ValueError("SparkSQLMixin requires a Spark session.")
        self.spark = spark

    def _execute_sql(self, query: str, dfs: dict[str, Any], details: Optional[str] = None) -> SpecificCheckResult:
        """Execute SQL query using Spark SQL with registered temp views."""
        df_result = None
        error_message = None
        try:
            # Register DataFrames as temporary views
            for df_name, df in dfs.items():
                if hasattr(df, "createOrReplaceTempView"):
                    df.createOrReplaceTempView(df_name)
                else:
                    raise ValueError(f"DataFrame {df_name} is not a Spark DataFrame")  # noqa: TRY301

            # Execute query and convert to Polars for consistency
            spark_result = self.spark.sql(query)
            pandas_df = spark_result.toPandas()
            df_result = pl.from_pandas(pandas_df)

        except Exception:
            error_message = traceback.format_exc()

        return SpecificCheckResult(df_result=df_result, error_message=error_message, details=details)

    def _run_unique_except(self, df: DataFrame, exclude_columns: list[str]) -> SpecificCheckResult:
        """Find duplicate rows excluding specified columns - Spark SQL version."""
        try:
            # Get all column names from the DataFrame
            all_columns = df.columns
            include_columns = [col for col in all_columns if col not in exclude_columns]

            if not include_columns:
                raise ValueError("All columns are excluded, cannot perform uniqueness check")  # noqa: TRY301

            cols_str = ", ".join(include_columns)
            query = f"""
                SELECT COUNT(*) AS count_occurrence, {cols_str}
                FROM df
                GROUP BY {cols_str}
                HAVING COUNT(*) > 1
                ORDER BY count_occurrence DESC
            """
            return self._execute_sql(query, dfs={"df": df}, details=query)
        except Exception:
            error_message = traceback.format_exc()
            return SpecificCheckResult(df_result=None, error_message=error_message, details=None)

    def _run_unique_all_columns(self, df: DataFrame) -> SpecificCheckResult:
        """Find duplicate rows across all columns - Spark SQL version."""
        try:
            # Get all column names for explicit GROUP BY
            all_columns = df.columns
            cols_str = ", ".join(all_columns)

            query = f"""
                SELECT COUNT(*) AS count_occurrence, {cols_str}
                FROM df
                GROUP BY {cols_str}
                HAVING COUNT(*) > 1
                ORDER BY count_occurrence DESC
            """
            return self._execute_sql(query, dfs={"df": df}, details=query)
        except Exception:
            error_message = traceback.format_exc()
            return SpecificCheckResult(df_result=None, error_message=error_message, details=None)


class PySparkBackend(DataFrameBackend, SparkSQLMixin):
    """PySpark backend using Spark SQL for operations."""

    REQUIRED_OPTIONS = ("spark",)

    def __init__(self, spark: SparkSession):
        SparkSQLMixin.__init__(self, spark)
        if spark is None:
            raise ValueError("PySparkBackend requires a Spark session. Pass it via `backend_options={'spark': spark}`.")

    def validate(self, checks: list[Any], dfs: dict[str, DataFrame] | None = None) -> list[Any]:
        if dfs is None:
            raise ValueError("PySparkBackend requires 'dfs' with Spark DataFrames")

        # Register all DataFrames as temporary views upfront
        for table_name, df in dfs.items():
            df.createOrReplaceTempView(table_name)

        return [self._run_check(check, dfs) for check in checks]

    def _run_check(self, check: BaseCheck, dfs: dict[str, DataFrame]) -> CheckResult:  # noqa: C901
        """Execute a single check and return the result with timing information."""
        start = datetime.now()
        table = None
        if isinstance(check, TemplatedCheck):
            table = check.table

        if isinstance(check, SQLCheck):
            result = self._execute_sql(check.query, dfs, details=check.query)
        elif isinstance(check, NotNull):
            if table is None:
                raise ValueError("NotNull check requires a table name")
            result = self._run_not_null(dfs[table], check.column)
        elif isinstance(check, NotNullAnd):
            if table is None:
                raise ValueError("NotNullAnd check requires a table name")
            result = self._run_not_null_and(dfs[table], check.columns)
        elif isinstance(check, NotNullOr):
            if table is None:
                raise ValueError("NotNullOr check requires a table name")
            result = self._run_not_null_or(dfs[table], check.columns)
        elif isinstance(check, Unique):
            if table is None:
                raise ValueError("Unique check requires a table name")
            result = self._run_unique(df=dfs[table], columns=check.columns)
        elif isinstance(check, UniqueAll):
            if table is None:
                raise ValueError("UniqueAll check requires a table name")
            result = self._run_unique_all_columns(dfs[table])
        elif isinstance(check, UniqueAllExcept):
            if table is None:
                raise ValueError("UniqueAllExcept check requires a table name")
            result = self._run_unique_except(dfs[table], check.exclude_columns)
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

    def _run_not_null(self, df: DataFrame, column: str) -> SpecificCheckResult:
        """Use Spark native operations for null checks, convert result to Polars."""
        df_result = None
        error_message = None
        try:
            # Filter for null values using Spark
            spark_result = df.filter(col(column).isNull())  # ty: ignore[missing-argument]

            # Convert to Polars for consistent return type
            pandas_df = spark_result.toPandas()
            df_result = pl.from_pandas(pandas_df)
        except Exception:
            error_message = traceback.format_exc()

        return SpecificCheckResult(df_result=df_result, error_message=error_message, details=None)

    def _check_dataframe_types(self, dfs: dict[str, Any]) -> None:
        for name, df in dfs.items():
            if not isinstance(df, DataFrame):
                raise TypeError(f"DataFrame for '{name}' is not a PySpark DataFrame (got {type(df).__name__})")
