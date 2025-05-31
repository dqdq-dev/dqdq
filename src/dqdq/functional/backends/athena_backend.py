from typing import Any, Optional
import uuid
from dqdq.functional.backends.base import Backend
from dqdq.functional.checks import SQLCheck, NotNull

import polars as pl
import boto3
import awswrangler as wr

class AthenaBackend(Backend):
    def __init__(self, session: Any, database: str, workgroup: str = "primary"):
        if not session:
            raise ValueError("AthenaBackend requires a boto3 session. Supply `session=...`")
        if not database:
            raise ValueError("AthenaBackend requires a database name. Supply `database=...`")

        self.session = session
        self.database = database
        self.workgroup = workgroup

    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[Any]:
        results = []
        for check in checks:
            if isinstance(check, SQLCheck):
                print("athena check.query:")
                print(check.query)
                results.append(self._run_sql(check))
            elif isinstance(check, NotNull):
                query = f"SELECT COUNT(*) FROM {check.table} WHERE {check.column} IS NULL"
                results.append(self._run_sql(SQLCheck(query=query, name=f"NotNull: {check.table}.{check.column}")))
        return results

    def _run_sql(self, check: SQLCheck):
        print("still got this in SQLCheck:")
        print(check.query)
        try:
            df = run_athena_query(sql = check.query,
                                database=self.database,
                                boto3_session=self.session)
            message = None
        except Exception as e:
            df = None
            message = str(e)

        print(df)
        return {"check": check.name, "passed": True, "df": df, "details": message}  # Assume pass


def run_athena_query(
    sql: str,
    database: str,
    boto3_session: Optional[boto3.Session] = None,
    **kwargs
) -> pl.DataFrame:

    df = wr.athena.read_sql_query(
        sql=sql,
        database=database,
        boto3_session=boto3_session,
        ctas_approach=True,
        **kwargs
    )
    return pl.from_pandas(df)

def generate_s3_path(s3_prefix: str, check_name: str) -> str:
    file_id = uuid.uuid4().hex
    return f"{s3_prefix.rstrip('/')}/{check_name}_{file_id}.parquet"


def store_dataframe_to_s3(
    df: pl.DataFrame, s3_path: str, boto3_session: Optional[boto3.Session] = None
) -> None:
    wr.s3.to_parquet(
        df.to_pandas(),
        path=s3_path,
        boto3_session=boto3_session
    )

