from typing import Any, Optional
from datetime import datetime, timezone
from enum import Enum
import pytz
from .check_result import CheckResult, CheckResultStatus

import polars as pl
from dataclasses import dataclass


class CheckResultStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    EXECUTION_ERROR = "EXECUTION_ERROR"

@dataclass
class SpecificCheckResult:
    df_result: Optional[pl.DataFrame]
    error_message: Optional[str]
    details: Optional[str]


    @property
    def status(self) -> CheckResultStatus:
        if self.error_message is not None:
            return CheckResultStatus.EXECUTION_ERROR

        if (self.df_result is not None) and (len(self.df_result) > 0):
            return CheckResultStatus.FAILED

        return CheckResultStatus.PASSED

class ValidationResult:
    def __init__(self, check_results: list[CheckResult]):
        self.results = check_results
        self._created_utc = datetime.now(timezone.utc)

    @property
    def created_utc(self) -> datetime:
        return self._created_utc

    def created_timezone(self, tz: str) -> datetime:
        """Return the creation timestamp converted to the specified timezone."""
        return self._created_utc.astimezone(pytz.timezone(tz))

    def all_passed(self) -> bool:
        return all(result.status == CheckResultStatus.PASSED for result in self.results)

    def __str__(self) -> str:
        return "\n".join(str(result) for result in self.results)
