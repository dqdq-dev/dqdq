from typing import Any, Optional, Sequence
from datetime import datetime
import boto3
import awswrangler as wr
import polars as pl
import uuid
import traceback

from ..results import CheckResult, SpecificCheckResult
from ..checks import SQLCheck, NotNull
from ..check_result import CheckResultStatus
from .base import Backend


class AthenaBackend(Backend):
    def __init__(self, session: boto3.Session, database: str, workgroup: str = "primary"):
        if not session:
            raise ValueError("AthenaBackend requires a boto3 session.")
        if not database:
            raise ValueError("AthenaBackend requires a database name.")
        self.session = session
        self.database = database
        self.workgroup = workgroup
        self.storing = True

    def validate(self, checks: list[Any], dfs: dict[str, Any] | None = None) -> list[CheckResult]:
        return [self._run_check(check) for check in checks]

    def _run_check(self, check: Any) -> CheckResult:
        start = datetime.now()

        if isinstance(check, SQLCheck):
            result = _run_athena_sql_check(check, self.database, self.session)
        elif isinstance(check, NotNull):
            query = f"SELECT * FROM {check.table} WHERE {check.column} IS NULL"
            sql_check = SQLCheck(query=query, name=f"NotNull: {check.table}.{check.column}")
            result = _run_athena_sql_check(sql_check, self.database, self.session)
        else:
            raise NotImplementedError(f"Unsupported check type: {type(check)}")

        end = datetime.now()
        return CheckResult(
            check=check,
            ts_execution_start=start,
            ts_execution_end=end,
            df_result=result.df_result,
            error_message=result.error_message,
            details=result.details
        )

def _run_athena_sql_check(check: SQLCheck, database: str, session: boto3.Session) -> SpecificCheckResult:
    try:
        df = wr.athena.read_sql_query(
            sql=check.query,
            database=database,
            boto3_session=session,
            ctas_approach=True,
        )
        df_result = pl.from_pandas(df)
        error_message = None
    except Exception as e:
        df_result = pl.DataFrame()
        error_message = str(e)

    return SpecificCheckResult(
        df_result=df_result,
        error_message=error_message,
        details=check.query
    )

# Optional helper if needed elsewhere
def store_failed_results_to_s3(
    results: list[CheckResult],
    s3_prefix: str,
    session: boto3.Session,
) -> None:
    for result in results:
        if result.status != CheckResultStatus.FAILED:
            continue
        if result.df_result is None or len(result.df_result) == 0:
            continue

        cleaned_check_name = _clean_check_name(result.check.name)
        path = _generate_s3_path(s3_prefix, cleaned_check_name)
        wr.s3.to_parquet(
            df=result.df_result.to_pandas(),
            path=path,
            boto3_session=session,
        )

def _clean_check_name(check_name: str) -> str:
    return check_name.replace(" ", "_").replace(":", "").replace(".", "_")

def _generate_s3_path(s3_prefix: str, check_name: str) -> str:
    file_id = uuid.uuid4().hex
    return f"{s3_prefix.rstrip('/')}/{check_name}_{file_id}.parquet"
