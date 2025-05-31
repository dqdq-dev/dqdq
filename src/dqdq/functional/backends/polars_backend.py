import duckdb
import polars as pl
from typing import Any
from dqdq.functional.backends.base import DataFrameBackend
from dqdq.functional.checks import SQLCheck, NotNull
from dqdq.functional.results import CheckResult, SpecificCheckResult
import traceback
from datetime import datetime
import sqlparse

class PolarsBackend(DataFrameBackend):
    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[Any]:
        if dfs is None:
            raise ValueError("PolarsBackend requires 'dfs' with polars DataFrames")
        return [self._run_check(check, dfs) for check in checks]


    def _run_check(self, check: Any, dfs: dict[str, Any]) -> CheckResult:
        start = datetime.now()
        table = getattr(check, "table", "default_df")

        if isinstance(check, SQLCheck):
            result = _run_sql_check(check, dfs)
        elif isinstance(check, NotNull):
            result = _run_not_null(check, dfs[table], table, check.column)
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

def _run_sql(check: SQLCheck, dfs: dict[str, Any]) -> SpecificCheckResult:
    query_to_run = check.formatted_query
    conn = duckdb.connect()
    df_result = pl.DataFrame()
    error_message = None
    try:
        for df_name, df in dfs.items():
            conn.register(df_name, df)
        df_result = conn.execute(query_to_run).pl()
        error_message = None
    except Exception as e:
        df_result = pl.DataFrame()
        error_message = str(e)
    finally:
        conn.close()

    return SpecificCheckResult(
        df_result=df_result,
        error_message=error_message,
        details=query_to_run
    )


def _run_sql_check(check: SQLCheck, dfs: dict[str, Any]) -> SpecificCheckResult:
    return _run_sql(check, dfs)

def _run_not_null(check: NotNull, df: pl.DataFrame, table: str, column: str) -> SpecificCheckResult:
    df_result = pl.DataFrame()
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
