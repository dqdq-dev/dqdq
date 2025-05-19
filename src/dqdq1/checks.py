from typing import Protocol


class BaseCheck(Protocol):
    def __init__(self, name: str, query: str) -> None:
        self.name = name
        self.query = query


class ConvertedSQLCheck(BaseCheck):
    def __init__(self, name: str, query: str) -> None:
        self.name = name
        self.query = query


class SQLCheck(BaseCheck):
    def __init__(self, name: str, query: str):
        self.name = name
        self.query = query

    def handle_polars(self, dataframes: dict[str, object]):
        import duckdb

        con = duckdb.connect()
        for name, df in dataframes.items():
            con.register(name, df)
        return con.execute(self.query).fetchall()

    def handle_pyspark(self, dataframes: dict[str, object]):
        from pyspark.sql import SparkSession

        spark = SparkSession.builder.getOrCreate()
        for name, df in dataframes.items():
            df.createOrReplaceTempView(name)
        return spark.sql(self.query).collect()

    def handle_athena(self, _: dict[str, object]):
        # Athena handles SQL natively, no in-memory tables.
        return None  # Actual execution will be in AthenaBackend


class SeverityLevel:
    def __init__(self) -> None:
        pass


class CheckStatus:
    def __init__(self) -> None:
        pass
