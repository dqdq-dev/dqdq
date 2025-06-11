import traceback
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Union

import duckdb

from ..checks import NotNull, NotNullAnd, NotNullOr, SQLCheck, Unique, UniqueAll, UniqueAllExcept, BaseCheck, TemplatedCheck, IsIn, IsBetween
from ..results import CheckResult, SpecificCheckResult
from .base import DataFrameBackend


class SQLBackendMixin(ABC):
    """Abstract mixin for backends that use SQL engines."""
    
    @abstractmethod
    def _execute_sql(self, query: str, dfs: dict[str, Any], details: str = None) -> SpecificCheckResult:
        """Execute SQL query using the backend's SQL engine."""
        pass

    def _run_not_null_and(self, df: Any, columns: list[str]) -> SpecificCheckResult:
        """Check that ALL specified columns are null (AND condition)."""
        where_clause = " AND ".join(f"{col} IS NULL" for col in columns)
        query = f"SELECT * FROM df WHERE {where_clause}"
        return self._execute_sql(query, dfs={"df": df}, details=query)

    def _run_not_null_or(self, df: Any, columns: list[str]) -> SpecificCheckResult:
        """Check that ANY of the specified columns are null (OR condition)."""
        where_clause = " OR ".join(f"{col} IS NULL" for col in columns)
        query = f"SELECT * FROM df WHERE {where_clause}"
        return self._execute_sql(query, dfs={"df": df}, details=query)

    def _run_unique(self, df: Any, columns: list[str]) -> SpecificCheckResult:
        """Find duplicate values across specified columns."""
        cols = ", ".join(columns)
        query = f"""
            WITH counts AS (
                SELECT COUNT(*) AS count_occurence, {cols}
                FROM df
                GROUP BY {cols}
                HAVING COUNT(*) > 1
            )
            SELECT * FROM counts
            ORDER BY count_occurence DESC, {cols}
        """
        return self._execute_sql(query, dfs={"df": df}, details=query)

    def _run_unique_all_columns(self, df: Any) -> SpecificCheckResult:
        """Find duplicate rows across all columns."""
        query = """
            SELECT COUNT(*) AS count_occurence, *
            FROM df
            GROUP BY *
            HAVING COUNT(*) > 1
            ORDER BY count_occurence DESC
        """
        return self._execute_sql(query, dfs={"df": df}, details=query)

    def _run_unique_except(self, df: Any, exclude_columns: list[str]) -> SpecificCheckResult:
        """Find duplicate rows excluding specified columns."""
        include_columns = [col for col in df.columns if col not in exclude_columns]
        if not include_columns:
            raise ValueError("No columns left to group by after exclusions.")

        cols_str = ", ".join(f'"{col}"' for col in include_columns)  # Quote to handle special chars

        query = f"""
            SELECT COUNT(*) AS count_occurrence, {cols_str}
            FROM df
            GROUP BY {cols_str}
            HAVING COUNT(*) > 1
            ORDER BY count_occurrence DESC
        """
        return self._execute_sql(query, dfs={"df": df}, details=query)

class DuckDBMixin(SQLBackendMixin):
    """Mixin class providing common DuckDB functionality for backends."""
    
    @staticmethod
    def _execute_sql(query: str, dfs: dict[str, Any], details: str = None) -> SpecificCheckResult:
        """Execute SQL query using DuckDB with registered DataFrames."""
        conn = duckdb.connect()
        df_result = None
        error_message = None
        try:
            for df_name, df in dfs.items():
                conn.register(df_name, df)
            df_result = conn.execute(query).pl()
        except Exception:
            error_message = traceback.format_exc()
        finally:
            conn.close()

        return SpecificCheckResult(df_result=df_result, error_message=error_message, details=details)

    @classmethod
    def _run_not_null_and(cls, df: Any, columns: list[str]) -> SpecificCheckResult:
        """Check that ALL specified columns are null (AND condition)."""
        where_clause = " AND ".join(f"{col} IS NULL" for col in columns)
        query = f"SELECT * FROM df WHERE {where_clause}"
        return cls._execute_sql(query, dfs={"df": df}, details=query)

    @classmethod
    def _run_not_null_or(cls, df: Any, columns: list[str]) -> SpecificCheckResult:
        """Check that ANY of the specified columns are null (OR condition)."""
        where_clause = " OR ".join(f"{col} IS NULL" for col in columns)
        query = f"SELECT * FROM df WHERE {where_clause}"
        return cls._execute_sql(query, dfs={"df": df}, details=query)

    @classmethod
    def _run_unique(cls, df: Any, columns: list[str]) -> SpecificCheckResult:
        """Find duplicate values across specified columns."""
        cols = ", ".join(columns)
        query = f"""
            WITH counts AS (
                SELECT COUNT(*) AS count_occurence, {cols}
                FROM df
                GROUP BY {cols}
                HAVING COUNT(*) > 1
            )
            SELECT * FROM counts
            ORDER BY count_occurence DESC, {cols}
        """
        return cls._execute_sql(query, dfs={"df": df}, details=query)

    @classmethod
    def _run_unique_all_columns(cls, df: Any) -> SpecificCheckResult:
        """Find duplicate rows across all columns."""
        query = """
            SELECT COUNT(*) AS count_occurence, *
            FROM df
            GROUP BY ALL
            HAVING COUNT(*) > 1
            ORDER BY count_occurence DESC
        """
        return cls._execute_sql(query, dfs={"df": df}, details=query)

    @classmethod
    def _run_unique_except(cls, df: Any, exclude_columns: list[str]) -> SpecificCheckResult:
        """Find duplicate rows excluding specified columns."""
        exclude_list = ", ".join(exclude_columns)
        query = f"""
            SELECT * EXCLUDE ({exclude_list}), COUNT(*) AS count_occurence
            FROM df
            GROUP BY ALL
            HAVING COUNT(*) > 1
            ORDER BY count_occurence DESC
        """
        return cls._execute_sql(query, dfs={"df": df}, details=query)
    
    @classmethod
    def _run_is_in(cls, df: Any, column: str, allowed_values: list[Any]) -> SpecificCheckResult:
        """Find values in `column` that are NOT in `allowed_values`."""
        # Escape values appropriately (assumes primitives, otherwise extend)
        value_list = ", ".join(repr(v) for v in allowed_values)
        query = f"""
            SELECT DISTINCT "{column}"
            FROM df
            WHERE "{column}" NOT IN ({value_list})
        """
        return cls._execute_sql(query, dfs={"df": df}, details=query)

    @classmethod
    def _run_is_between(cls, df: Any, column: str, lower: Union[int, float], upper: Union[int, float]) -> SpecificCheckResult:
        """Find values in `column` outside the [lower, upper] range."""
        # Use repr for basic types, adapt if you expect datetime/strings
        query = f"""
            SELECT *
            FROM df
            WHERE "{column}" < {(lower)} OR "{column}" > {repr(upper)}
        """
        return cls._execute_sql(query, dfs={"df": df}, details=query)


class BaseDataFrameBackend(DataFrameBackend, DuckDBMixin, ABC):
    """Base class for DataFrame backends that use DuckDB for SQL operations."""
    
    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[Any]:
        if dfs is None:
            raise ValueError(f"{self.__class__.__name__} requires 'dfs' with DataFrames")
        return [self._run_check(check, dfs) for check in checks]

    def _run_check(self, check: BaseCheck, dfs: dict[str, Any]) -> CheckResult:
        """Execute a single check and return the result with timing information."""
        start = datetime.now()
        if isinstance(check, TemplatedCheck):
            table = check.table

        if isinstance(check, SQLCheck):
            result = self._execute_sql(check.query, dfs, details=check.query)
        elif isinstance(check, NotNull):
            result = self._run_not_null(dfs[table], check.column)
        elif isinstance(check, NotNullAnd):
            result = self._run_not_null_and(dfs[table], check.columns)
        elif isinstance(check, NotNullOr):
            result = self._run_not_null_or(dfs[table], check.columns)
        elif isinstance(check, Unique):
            result = self._run_unique(df=dfs[table], columns=check.columns)
        elif isinstance(check, UniqueAll):
            result = self._run_unique_all_columns(dfs[table])
        elif isinstance(check, UniqueAllExcept):
            result = self._run_unique_except(dfs[table], check.exclude_columns)
        elif isinstance(check, IsIn):
            result = self._run_is_in(dfs[table], column=check.column, allowed_values=check.allowed_values)
        elif isinstance(check, IsBetween):
            result = self._run_is_between(dfs[table], column=check.column, lower=check.lower_bound, upper=check.upper_bound)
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

    @abstractmethod
    def _run_not_null(self, df: Any, column: str) -> SpecificCheckResult:
        """Framework-specific implementation for null checks."""
        pass