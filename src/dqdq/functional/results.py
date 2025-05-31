from typing import Any, Optional
from datetime import datetime, timezone
import pytz
from .check_result import CheckResult, CheckResultStatus

import polars as pl
from dataclasses import dataclass

@dataclass
class SpecificCheckResult:
    df_result: Optional[pl.DataFrame]
    error_message: Optional[str]
    details: Optional[str]


class ValidationResult:
    def __init__(self, check_results: list[CheckResult]):
        self.results = check_results
        self._created_utc = datetime.now(timezone.utc)

    @property
    def created_utc(self) -> datetime:
        return self._created_utc

    def created_in_timezone(self, tz: str) -> datetime:
        """Return the creation timestamp converted to the specified timezone."""
        return self._created_utc.astimezone(pytz.timezone(tz))

    def to_html_report(self, max_rows: int = 100) -> str:
        return "<html><body><h1>Validation Report</h1></body></html>"

    def all_passed(self) -> bool:
        return all(result.status == CheckResultStatus.PASSED for result in self.results)

    def __str__(self) -> str:
        return "\n".join(str(result) for result in self.results)
