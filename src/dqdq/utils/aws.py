from typing import TYPE_CHECKING, Any, Optional, Union

import awswrangler as wr

if TYPE_CHECKING:
    import boto3
else:
    try:
        import boto3
    except ImportError:
        boto3 = None

from ..check_result import CheckResult, CheckResultStatus
from ..results import ValidationResult


def write_failed_check_results_to_s3(
    results: Union[ValidationResult, list[CheckResult]],
    session: Any,
    bucket_name: str,
    bucket_key_prefix: Optional[str] = None,
) -> None:
    if isinstance(results, ValidationResult):
        results = results.results

    for result in results:
        if result.status != CheckResultStatus.FAILED:
            continue
        if result.df_result is None or len(result.df_result) == 0:
            continue

        path = _generate_s3_path(result.check.computed_name, bucket_name, bucket_key_prefix)
        wr.s3.to_parquet(
            df=result.df_result.to_pandas(),
            path=path,
            boto3_session=session,
        )


def _clean_check_name(check_name: str) -> str:
    return check_name.replace(" ", "_").replace(":", "").replace(".", "_")


def _generate_s3_path(
    check_name: str,
    bucket_name: str,
    bucket_key_prefix: Optional[str] = None,
) -> str:
    cleaned__check_name = _clean_check_name(check_name)

    if bucket_key_prefix is not None:
        path = f"s3://{bucket_name}/{bucket_key_prefix}/{cleaned__check_name}.parquet"
    else:
        path = f"s3://{bucket_name}/{cleaned__check_name}.parquet"

    return path
