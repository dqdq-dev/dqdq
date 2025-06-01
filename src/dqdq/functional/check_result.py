from datetime import datetime
from ..checks import BaseCheck
from typing import Optional
from enum import Enum
import polars as pl
from dataclasses import dataclass

class SeverityLevel(str, Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class CheckResultStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    EXECUTION_ERROR = "EXECUTION_ERROR"


@dataclass()
class CheckResult:
    check: BaseCheck
    ts_execution_start: datetime
    ts_execution_end: datetime
    df_result: Optional[pl.DataFrame] = None
    error_message: Optional[str] = None
    details: Optional[str] = None

    @property
    def status(self) -> CheckResultStatus:
        if self.error_message is not None:
            return CheckResultStatus.EXECUTION_ERROR

        if (self.df_result is not None) and (len(self.df_result) > 0):
            return CheckResultStatus.FAILED

        return CheckResultStatus.PASSED

    @property
    def execution_time(self) -> float:
        return (self.ts_execution_end - self.ts_execution_start).total_seconds()

    def __str__(self) -> str:
        if self.status == CheckResultStatus.FAILED:
            rows_info = f"Found {len(self.df_result)} rows (showing first 10)\n{self.df_result.head(10)}\n"
        elif self.status == CheckResultStatus.EXECUTION_ERROR:
            rows_info = f"{self.error_message}\n" or "(No error message)\n"
        else:
            rows_info = ""

        report_check_result = f"{self.status.value}: {self.check.computed_name}\n"
        report_check_result += rows_info
        return report_check_result
    
    @property
    def failed_rows(self) -> pl.DataFrame | None:
        return self.df_result  # or whatever the real attr is

