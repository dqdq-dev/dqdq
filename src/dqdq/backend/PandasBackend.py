from ..backends import DataFrameBackend, QueryResult
from ..checks import BaseCheck, CheckResult, NotNull, NotNullAnd, NotNullOr, SQLBasedCheck, Unique

from datetime import datetime
import polars as pl
import duckdb
from typing import Any

class PandasBackend(DataFrameBackend):
    def _validate_dataframe_types(self) -> None:
        """Validate that all DataFrames are Pandas DataFrames."""
        try:
            import pandas as pd
        except ImportError as e:
            raise ImportError("pandas is required for PandasBackend") from e

        for name, df in self.dfs.items():
            if not isinstance(df, pd.DataFrame):
                raise TypeError(f"DataFrame '{name}' must be a pandas.DataFrame, got {type(df)}")

    def run_check(self, check: BaseCheck) -> CheckResult:
        print(f"validating Check: {check.computed_name}")
        ts_execution_start = datetime.now()

        # TODO: Mapping mit Class Types und Default
        query_result = QueryResult(df=None, error_message=None)
        details = None

        if isinstance(check, NotNull):
            query_result = self._validate_not_null(check.table, check.columns, self.dfs)
        if isinstance(check, SQLBasedCheck):
            details = check.formatted_query
            query_result = self._validate_raw_sql(check=check, dfs=self.dfs)
        if isinstance(check, NotNullAnd):
            query_result = self._validate_not_null_and(check.table, check.columns, self.dfs)
        if isinstance(check, NotNullOr):
            query_result = self._validate_not_null_or(check.table, check.columns, self.dfs)
        if isinstance(check, Unique):
            query_result = self._validate_unique(check.table, check.columns, self.dfs)

        ts_execution_end = datetime.now()

        check_result = CheckResult(
            check=check,
            ts_execution_start=ts_execution_start,
            ts_execution_end=ts_execution_end,
            df_result=query_result.df,
            error_message=query_result.error_message,
            details=details,
        )

        return check_result

    def _validate_not_null(self, table: str, columns: list[str], dfs: dict[str, Any]) -> QueryResult:
        if len(columns) == 1:
            where_clause = f"{columns[0]} IS NULL"
        else:
            where_clause = " AND ".join(f"{col} IS NULL" for col in columns)

        query = f"SELECT * FROM {table} WHERE {where_clause}"
        query_result = self._execute_duckdb_query(dfs=dfs, query=query)
        return query_result

    def _validate_not_null_and(self, table: str, columns: list[str], dfs: dict[str, Any]) -> QueryResult:
        where_clause = " AND ".join(f"{col} IS NULL" for col in columns)
        query = f"SELECT * FROM {table} WHERE {where_clause}"
        query_result = self._execute_duckdb_query(dfs=dfs, query=query)
        return query_result
    
    def _validate_not_null_or(self, table: str, columns: list[str], dfs: dict[str, Any]) -> QueryResult:
        where_clause = " OR ".join(f"{col} IS NULL" for col in columns)
        query = f"SELECT * FROM {table} WHERE {where_clause}"
        query_result = self._execute_duckdb_query(dfs=dfs, query=query)
        return query_result
    
    def _validate_unique(self, table: str, columns: list[str], dfs: dict[str, Any]) -> QueryResult:
        cols = ", ".join(columns)

        query = f"""
            SELECT {cols}, COUNT(*) AS count
            FROM {table}
            GROUP BY {cols}
            HAVING COUNT(*) > 1
        """
        return self._execute_duckdb_query(dfs=dfs, query=query)
    

    # TODO: evtl. QueryResult umbenennen
    def _execute_duckdb_query(self, query: str, dfs: dict[str, Any]) -> QueryResult:
        conn = duckdb.connect()
        try:
            for df_name, df in dfs.items():
                conn.register(df_name, df)
            df_duckdb_result = conn.execute(query).pl()
            error_message = None
        except Exception as e:
            df_duckdb_result = pl.DataFrame()
            error_message = str(e)
        finally:
            conn.close()

        return QueryResult(
            df=df_duckdb_result,
            error_message=error_message,
        )

    # TODO: evtl. QueryResult umbenennen
    def _validate_raw_sql(self, check: SQLBasedCheck, dfs: dict[str, Any]) -> QueryResult:
        result = self._execute_duckdb_query(query=check.compiled_query, dfs=dfs)
        return result
