import os
from typing import Optional

import polars as pl
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .check_result import CheckResult, CheckResultStatus
from .checks import SeverityLevel
from .results import ValidationResult


def generate_html_report(
    validation_result: ValidationResult, max_rows: int = 10, title: Optional[str] = "Validation Report"
) -> str:
    """Generate an HTML report from a ValidationRunResult."""
    env = _get_jinja_env()
    sorted_results = _sort_results(validation_result.results)
    context = {
        "title": title,
        "validation_results": validation_result,
        "sorted_results": sorted_results,
        "critical_failures": [
            r
            for r in validation_result.results
            if r.status == CheckResultStatus.FAILED and r.check.severity == SeverityLevel.CRITICAL
        ],
        "warning_failures": [
            r
            for r in validation_result.results
            if r.status == CheckResultStatus.FAILED and r.check.severity == SeverityLevel.WARNING
        ],
        "execution_errors": [r for r in validation_result.results if r.status == CheckResultStatus.EXECUTION_ERROR],
        "passed_checks": [r for r in validation_result.results if r.status == CheckResultStatus.PASSED],
        "max_rows": max_rows,
        "timestamp": validation_result.created_utc,
    }
    template = env.get_template("validation_report.html")
    return template.render(**context)


def _get_jinja_env() -> Environment:
    """Create and configure Jinja2 environment with custom filters."""
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=select_autoescape(["html", "xml"]))
    env.filters["get_status_class"] = _get_status_class
    env.filters["format_status_text"] = _format_status_text
    env.filters["format_failures_table"] = _format_failures_table
    return env


def _get_status_class(result: CheckResult) -> str:
    """Get CSS class for result status."""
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


def _format_status_text(result: CheckResult) -> str:
    """Format status text for display."""
    if result.status == CheckResultStatus.FAILED:
        return f"{result.status.value} ({result.check.severity.value.lower()})"
    return f"{result.status.value}"


def _format_failures_table(failed_rows: pl.DataFrame, max_rows: int) -> Markup:
    """Format failed rows as HTML table."""
    if failed_rows is not None and not failed_rows.is_empty():
        return Markup(failed_rows.head(max_rows).to_pandas().to_html(index=False))
    return Markup("")


def _sort_results(results: list[CheckResult]) -> list[CheckResult]:
    """Sort results by status and severity."""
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

    return sorted(results, key=sort_key)
