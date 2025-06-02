import traceback
from datetime import datetime
from typing import Any

import awswrangler as wr
import boto3
import polars as pl

from ..checks import NotNull, SQLCheck, BaseCheck
from ..results import CheckResult, SpecificCheckResult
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

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        return [self._run_check(check) for check in checks]

    def _run_check(self, check: BaseCheck) -> CheckResult:
        import logging
        logging.info(f"Running: {check.computed_name}")
        start = datetime.now()

        if isinstance(check, SQLCheck):
            result = _run_sql_check(check.query, self.database, self.session)
        elif isinstance(check, NotNull):
            compiled_query = _compile_not_null_check_query(check=check)
            result = _run_sql_check(compiled_query, self.database, self.session)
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


def _run_sql_check(query: str, database: str, session: boto3.Session) -> SpecificCheckResult:
    """Execute a SQL query against Athena and return results."""
    df_result = pl.DataFrame()
    error_message = None
    details = query

    try:
        df = wr.athena.read_sql_query(
            sql=query,
            database=database,
            boto3_session=session,
            ctas_approach=True,
        )
        df_result = pl.from_pandas(df)
    except Exception:
        error_message = traceback.format_exc()

    return SpecificCheckResult(df_result=df_result, error_message=error_message, details=details)


def _compile_not_null_check_query(check: NotNull) -> str:
    return f"SELECT * FROM {check.table} WHERE {check.column} IS NULL"
