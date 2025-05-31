import duckdb
from typing import Any
import pandas as pd
from dqdq.functional.backends.base import Backend, DataFrameBackend
from dqdq.functional.checks import SQLCheck, NotNull

class PandasBackend(Backend):

    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[Any]:
        if dfs is None:
            raise ValueError("PandasBackend requires 'dfs' with pandas DataFrames")
        results = []
        for check in checks:
            table = getattr(check, "table", "default_df")
            if isinstance(check, SQLCheck):
                print("running sql check")
                results.append(self._run_sql(check, dfs))
            elif isinstance(check, NotNull):
                print("running not null check")
                results.append(self._run_not_null(check, dfs[table], table, check.column))
        return results

    def _run_sql(self, check: SQLCheck, dfs: dict[str, Any]):
        con = duckdb.connect()
        for name, df in dfs.items():
            print(f"registering df as {name}")
            con.register(name, df)
        try:
            print("now running query:")
            print(check.query)
            result = con.execute(check.query).fetchdf()
            return {"check": check.name, "passed": result.empty}
        finally:
            con.close()

    def _run_not_null(self, check: NotNull, df: Any, table: str, column: str):
        has_nulls = df[column].isnull().any()
        return {"check": f"NotNull: {table}.{column}", "passed": not has_nulls}
