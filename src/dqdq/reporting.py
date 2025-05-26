import os
from typing import Optional

import polars as pl
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .checks import SeverityLevel
from .results import CheckResult, ValidationRunResult, CheckResultStatus


class ReportGenerator:
    """Generates an HTML report for validation results using Jinja2 templates."""

    def __init__(self, template_dir: Optional[str] = None):
        """Initialize with template directory location."""
        # Default to a templates directory in the same folder as this module
        if not template_dir:
            template_dir = os.path.join(os.path.dirname(__file__), "templates")

        self.env = Environment(loader=FileSystemLoader(template_dir), autoescape=select_autoescape(["html", "xml"]))

        # Register custom template filters
        self.env.filters["get_status_class"] = self._get_status_class
        self.env.filters["format_status_text"] = self._format_status_text
        self.env.filters["format_failures_table"] = self._format_failures_table

    @staticmethod
    def _get_status_class(result: CheckResult) -> str:
        """Maps status and severity to CSS class names."""
        status = result.status
        severity = result.check.severity

        if status == CheckResultStatus.FAILED:
            return "error" if severity == SeverityLevel.CRITICAL else "warning"
        elif status == CheckResultStatus.PASSED:
            return "pass"
        elif status == CheckResultStatus.EXECUTION_ERROR:
            return "execution-error"
        else:
            return "default"  # Fallback for any unexpected status

    @staticmethod
    def _format_status_text(result: CheckResult) -> str:
        """Format the status text with severity information when applicable."""
        status = result.status
        severity = result.check.severity

        if status == CheckResultStatus.FAILED:
            return f"{status.value} ({severity.value.lower()})"
        return f"{status.value}"

    @staticmethod
    def _format_failures_table(failures: pl.DataFrame, max_rows: int) -> Markup:
        """Format failures as HTML table with limited rows.
        Returns a Markup object to prevent double-escaping in templates."""
        if failures is not None and not failures.is_empty():
            html_table = failures.head(max_rows).to_pandas().to_html(index=False)
            # Use Markup to mark the HTML as safe (already escaped by pandas)
            return Markup(html_table)
        return Markup("")

    @staticmethod
    def _sort_results(validation_results: ValidationRunResult) -> list[CheckResult]:
        """Sort the validation results by status and severity."""
        # Define sorting priorities
        status_order = {
            CheckResultStatus.EXECUTION_ERROR: 1,
            CheckResultStatus.FAILED: 2,
            CheckResultStatus.PASSED: 3,
        }

        severity_order = {
            SeverityLevel.CRITICAL: 1,
            SeverityLevel.WARNING: 2,
        }

        # Sort results
        def get_sort_key(result: CheckResult) -> tuple:
            status_value = status_order.get(result.status, 999)
            severity_value = severity_order.get(result.check.severity, 999)
            return (status_value, severity_value)

        return sorted(validation_results, key=get_sort_key)

    def generate_report(self, validation_results: ValidationRunResult, max_rows: int = 10) -> str:
        """Generate an HTML validation report using Jinja2 templates."""
        # Sort results first
        sorted_results = self._sort_results(validation_results)

        # Prepare template context
        context = {
            "validation_results": validation_results,
            "sorted_results": sorted_results,
            "critical_failures": validation_results.critical_failure_checks(),
            "warning_failures": validation_results.warning_failure_checks(),
            "execution_errors": validation_results.errored_checks(),
            "passed_checks": validation_results.passed_checks(),
            "max_rows": max_rows,
            "timestamp": validation_results.timestamp,
        }

        # Render the template
        template = self.env.get_template("validation_report.html")
        return template.render(**context)


def generate_report(validation_results: ValidationRunResult, max_rows: int = 10) -> str:
    """Generate an HTML report for the given validation results."""
    report_generator = ReportGenerator()
    return report_generator.generate_report(validation_results, max_rows=max_rows)


import os
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
import polars as pl

from .results import ValidationRunResult, CheckResult, CheckResultStatus
from .checks import SeverityLevel

def _get_status_class(result: CheckResult) -> str:
    if result.status == CheckResultStatus.FAILED:
        return "error" if result.check.severity == SeverityLevel.CRITICAL else "warning"
    if result.status == CheckResultStatus.PASSED:
        return "pass"
    if result.status == CheckResultStatus.EXECUTION_ERROR:
        return "execution-error"
    return "default"

def _format_status_text(result: CheckResult) -> str:
    if result.status == CheckResultStatus.FAILED:
        return f"{result.status.value} ({result.check.severity.value.lower()})"
    return result.status.value

def _format_failures_table(failures: pl.DataFrame, max_rows: int) -> Markup:
    if failures is not None and not failures.is_empty():
        html_table = failures.head(max_rows).to_pandas().to_html(index=False)
        return Markup(html_table)
    return Markup("")

def _sort_results(results: list[CheckResult]) -> list[CheckResult]:
    status_order = {
        CheckResultStatus.EXECUTION_ERROR: 1,
        CheckResultStatus.FAILED: 2,
        CheckResultStatus.PASSED: 3,
    }
    severity_order = {
        SeverityLevel.CRITICAL: 1,
        SeverityLevel.WARNING: 2,
    }

    return sorted(
        results,
        key=lambda r: (
            status_order.get(r.status, 999),
            severity_order.get(r.check.severity, 999)
        )
    )


def generate_html_report(result: ValidationRunResult, max_rows: int = 10) -> str:
    env = Environment(
        loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "templates")),
        autoescape=select_autoescape(["html", "xml"])
    )

    env.filters["get_status_class"] = _get_status_class
    env.filters["format_status_text"] = _format_status_text
    env.filters["format_failures_table"] = lambda f: _format_failures_table(f, max_rows)

    template = env.get_template("validation_report.html")

    context = {
        "results": _sort_results(result.results),
        "timestamp": result.timestamp,
        "max_rows": max_rows,
    }

    return template.render(**context)
