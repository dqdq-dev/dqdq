from dataclasses import dataclass
from typing import List, Optional
from enum import Enum
import polars as pl
from datetime import datetime, timezone

from .checks import BaseCheck

class CheckResultStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    EXECUTION_ERROR = "EXECUTION_ERROR"

@dataclass
class CheckResult():
    check: BaseCheck
    status: CheckResultStatus
    details: str
    failed_rows: Optional[pl.DataFrame]
    error_message: Optional[str]
    ts_execution_start: datetime
    ts_execution_end: datetime

    def __str__(self) -> str:
        return f"{self.check.get_name()}: {self.status} - {self.details} with these rows: {self.failed_rows}"
    
    def to_dict(self) -> dict:
        return {
            "check_name": self.check.name,
            "status": self.status,
            "severity": self.check.severity.value,
            "error_message": self.error_message,
            "ts_execution_start": self.ts_execution_start,
            "ts_execution_end": self.ts_execution_end,
        }

@dataclass
class ValidationResults:
    results: List[CheckResult]

    def __str__(self) -> str:
        return "\n".join(str(result) for result in self.results)

    def passed(self) -> bool:
        return all(result.passed for result in self.results)