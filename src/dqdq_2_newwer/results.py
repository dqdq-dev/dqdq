import os
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

import polars as pl
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .checks import BaseCheck, SeverityLevel


class CheckResultStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    EXECUTION_ERROR = "EXECUTION_ERROR"


@dataclass
class QueryResult:
    result: pl.DataFrame
    error_message: Optional[str]
    ts_execution_start: datetime
    ts_execution_end: datetime


@dataclass
class CheckResult:
    check: BaseCheck
    status: CheckResultStatus
    failed_rows: Optional[pl.DataFrame]
    error_message: Optional[str]
    ts_execution_start: datetime
    ts_execution_end: datetime
    query: Optional[str] = None

    @property
    def execution_time(self) -> float:
        return (self.ts_execution_end - self.ts_execution_start).total_seconds()

    def __str__(self) -> str:
        details = (
            f"Found {len(self.failed_rows)} rows"
            if self.failed_rows is not None and len(self.failed_rows) > 0
            else "No rows found"
        )
        return f"{self.check.name}: {self.status.value} - {details} with these rows: {self.failed_rows}"

    def to_dict(self) -> dict:
        return {
            "check_name": self.check.name,
            "status": self.status,
            "severity": self.check.severity.value,
            "error_message": self.error_message,
            "ts_execution_start": self.ts_execution_start,
            "ts_execution_end": self.ts_execution_end,
            "query": self.query,
        }


@dataclass
class ValidationRunResult:
    results: list[CheckResult]
    _timestamp: datetime = field(default_factory=datetime.now)

    def __str__(self) -> str:
        return "\n".join(str(result) for result in self.results)

    def passed(self) -> bool:
        return all(result.status == CheckResultStatus.PASSED for result in self.results)

    def to_html_report(self, max_rows: int = 10) -> str:
        """Render the validation result as an HTML report."""
        env = self._get_jinja_env()
        sorted_results = self._sort_results()
        context = {
            "validation_results": self,
            "sorted_results": sorted_results,
            "critical_failures": [
                r
                for r in self.results
                if r.status == CheckResultStatus.FAILED and r.check.severity == SeverityLevel.CRITICAL
            ],
            "warning_failures": [
                r
                for r in self.results
                if r.status == CheckResultStatus.FAILED and r.check.severity == SeverityLevel.WARNING
            ],
            "execution_errors": [r for r in self.results if r.status == CheckResultStatus.EXECUTION_ERROR],
            "passed_checks": [r for r in self.results if r.status == CheckResultStatus.PASSED],
            "max_rows": max_rows,
            "timestamp": self._timestamp,  # pass datetime, not string
        }
        template = env.get_template("validation_report.html")
        return template.render(**context)

    def _get_jinja_env(self) -> Environment:
        template_dir = os.path.join(os.path.dirname(__file__), "templates")
        env = Environment(loader=FileSystemLoader(template_dir), autoescape=select_autoescape(["html", "xml"]))
        env.filters["get_status_class"] = self._get_status_class
        env.filters["format_status_text"] = self._format_status_text
        env.filters["format_failures_table"] = self._format_failures_table
        return env

    def _get_status_class(self, result: CheckResult) -> str:
        status = result.status
        severity = result.check.severity
        if status == CheckResultStatus.FAILED:
            return "error" if severity == SeverityLevel.CRITICAL else "warning"
        elif status == CheckResultStatus.PASSED:
            return "pass"
        elif status == CheckResultStatus.EXECUTION_ERROR:
            return "execution-error"
        else:
            return "default"

    def _format_status_text(self, result: CheckResult) -> str:
        if result.status == CheckResultStatus.FAILED:
            return f"{result.status.value} ({result.check.severity.value.lower()})"
        return f"{result.status.value}"

    def _format_failures_table(self, failed_rows: pl.DataFrame, max_rows: int) -> Markup:
        if failed_rows is not None and not failed_rows.is_empty():
            return Markup(failed_rows.head(max_rows).to_pandas().to_html(index=False))
        return Markup("")

    def _sort_results(self) -> list[CheckResult]:
        status_order = {
            CheckResultStatus.EXECUTION_ERROR: 1,
            CheckResultStatus.FAILED: 2,
            CheckResultStatus.PASSED: 3,
        }
        severity_order = {
            SeverityLevel.CRITICAL: 1,
            SeverityLevel.WARNING: 2,
        }

        def sort_key(r: CheckResult) -> tuple[int, int]:
            return (
                status_order.get(r.status, 999),
                severity_order.get(r.check.severity, 999),
            )

        return sorted(self.results, key=sort_key)
