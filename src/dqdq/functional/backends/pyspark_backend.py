
from dqdq.functional.backends.base import Backend
from dqdq.functional.checks import SQLCheck, NotNull
from typing import Any

from pyspark.sql import SparkSession
from dqdq.functional.backends.base import Backend
from dqdq.functional.checks import SQLCheck, NotNull

class PySparkBackend(Backend):
    REQUIRED_OPTIONS = ["spark"]
    
    def __init__(self, spark: SparkSession):
        if spark is None:
            raise ValueError("PySparkBackend requires a Spark session. Pass it via `backend_options={'spark': spark}`.")
        self.spark = spark

    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[Any]:
        if dfs:
            for table_name, df in dfs.items():
                df.createOrReplaceTempView(table_name)

        results = []
        for check in checks:
            table = getattr(check, "table", "default")
            if isinstance(check, SQLCheck):
                results.append(self._run_sql(check))
            elif isinstance(check, NotNull):
                results.append(self._run_not_null(check, dfs[table], table, check.column))
        return results

    def _run_sql(self, check: SQLCheck):
        df = self.spark.sql(check.query)
        print(df.count())
        return {"check": check.name or check.query, "passed": df.count() == 0}

    def _run_not_null(self, check: NotNull, df: Any, table: str, column: str):
        from pyspark.sql.functions import col
        null_count = df.filter(col(column).isNull()).count()
        print(null_count)
        return {"check": f"NotNull: {table}.{column}", "passed": null_count == 0}
