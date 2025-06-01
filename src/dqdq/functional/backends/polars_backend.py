import duckdb
import polars as pl
from typing import Any
from .base import DataFrameBackend
from ..checks import SQLCheck, NotNull, NotNullAnd, NotNullOr, Unique, UniqueAll, UniqueAllExcept
from ..results import CheckResult, SpecificCheckResult
import traceback
from datetime import datetime

class PolarsBackend(DataFrameBackend):
    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[Any]:
        if dfs is None:
            raise ValueError("PolarsBackend requires 'dfs' with polars DataFrames")
        return [self._run_check(check, dfs) for check in checks]

    def _run_check(self, check: Any, dfs: dict[str, Any]) -> CheckResult:
        start = datetime.now()
        table = getattr(check, "table", "df_default")

        if isinstance(check, SQLCheck):
            result = _run_sql(check.query, dfs, details=check.query)
        elif isinstance(check, NotNull):
            result = _run_not_null(dfs[table], check.column)
        elif isinstance(check, NotNullAnd):
            result = _run_not_null_and(dfs[table], check.columns)
        elif isinstance(check, NotNullOr):
            result = _run_not_null_or(dfs[table], check.columns)
        elif isinstance(check, Unique):
            result = _run_unique(df=dfs[table], columns=check.columns)
        elif isinstance(check, UniqueAll):
            result = _run_unique_all_columns(dfs[table])
        elif isinstance(check, UniqueAllExcept):
            result = _run_unique_except(dfs[table], check.exclude_columns)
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

def _run_sql(query: str, dfs: dict[str, Any], details: str = None) -> SpecificCheckResult:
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

    return SpecificCheckResult(
        df_result=df_result,
        error_message=error_message,
        details=details
    )

def _run_not_null(df: pl.DataFrame, column: str) -> SpecificCheckResult:
    df_result = None
    error_message = None
    details = None
    try:
        df_result = df.filter(pl.col(column).is_null())
    except Exception:
        error_message = traceback.format_exc()
    
    return SpecificCheckResult(
        df_result=df_result,
        error_message=error_message,
        details=details
    )

def _run_not_null_and(df: pl.DataFrame, columns: list[str]) -> SpecificCheckResult:
    where_clause = " AND ".join(f"{col} IS NULL" for col in columns)
    query = f"SELECT * FROM df WHERE {where_clause}"
    return _run_sql(query, dfs={"df": df}, details=query)

def _run_not_null_or(df: pl.DataFrame, columns: list[str]) -> SpecificCheckResult:
    where_clause = " OR ".join(f"{col} IS NULL" for col in columns)
    query = f"SELECT * FROM df WHERE {where_clause}"
    return _run_sql(query, dfs={"df": df}, details=query)

def _run_unique(df: pl.DataFrame, columns: list[str]) -> SpecificCheckResult:
    cols = ", ".join(columns)
    query = f"""
        WITH counts AS (
            SELECT {cols}, COUNT(*) AS count
            FROM df
            GROUP BY {cols}
            HAVING COUNT(*) > 1
        )
        SELECT * FROM counts
        ORDER BY count DESC, {cols}
    """
    return _run_sql(query, dfs={"df": df}, details=query)

def _run_unique_all_columns(df: pl.DataFrame) -> SpecificCheckResult:
    query = f"""
        SELECT *, COUNT(*) AS count
        FROM df
        GROUP BY ALL
        HAVING COUNT(*) > 1
        ORDER BY count DESC
    """
    return _run_sql(query, dfs={"df": df}, details=query)

def _run_unique_except(df: pl.DataFrame, exclude_columns: list[str]) -> SpecificCheckResult:
    exclude_list = ", ".join(exclude_columns)
    query = f"""
        SELECT * EXCLUDE ({exclude_list}), COUNT(*) AS count
        FROM df
        GROUP BY ALL
        HAVING COUNT(*) > 1
        ORDER BY count DESC
    """
    return _run_sql(query, dfs={"df": df}, details=query)
