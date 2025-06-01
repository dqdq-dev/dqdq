import uuid
import boto3
from typing import Union
import awswrangler as wr
from ..check_result import CheckResult, CheckResultStatus
from ..results import ValidationResult

# Optional helper if needed elsewhere
def write_failed_check_results_to_s3(
    results: Union[ValidationResult,list[CheckResult]],
    s3_prefix: str,
    session: boto3.Session,
) -> None:
    
    if isinstance(results,ValidationResult):
        results = results.results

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
