import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import polars as pl
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .backends import Backend, DataFrameBackend, RemoteBackend
from .checks import BaseCheck, CheckResult, CheckResultStatus, SeverityLevel, TemplatedCheck, TemplatedMultiCheck


@dataclass
class ValidationRunResult:
    results: list[CheckResult]
    _timestamp: datetime = field(default_factory=datetime.now)

    def __str__(self) -> str:
        return "\n".join(str(result) for result in self.results)

    def passed(self) -> bool:
        return all(result.status == CheckResultStatus.PASSED for result in self.results)

    def to_html_report(self, max_rows: int = 10, title: Optional[str] = "Validation Report") -> str:
        """Render the validation result as an HTML report."""
        return generate_html_report(self, max_rows, title)


def validate_checks(checks: list[BaseCheck], backend: Backend) -> ValidationRunResult:
    """
    Validate checks with backend-specific logic.

    Args:
        checks: List of checks to validate.
        backend: Backend instance to use.

    Raises:
        TypeError: If backend is not a Backend instance.
        ValueError: If table names in checks don't exist in DataFrame backend.
    """
    if not isinstance(backend, Backend):
        raise TypeError(f"Expected a Backend instance, got {type(backend).__name__}")

    # For DataFrame backends, validate that all table names in checks exist
    if isinstance(backend, DataFrameBackend):
        _modify_checks_for_single_df_support(checks, backend)
        _validate_specification_multi_df(checks, backend)
        _validate_table_names_for_dataframe_backend(checks, backend)
        results = backend.validate(checks)

    # Setup backend (connection for remote, already done in init for dataframe)
    if isinstance(backend, RemoteBackend):
        backend.setup()

        try:
            backend.validate(checks)
        finally:
            backend.close()

    return ValidationRunResult(results=results, _timestamp=datetime.now())


def _modify_checks_for_single_df_support(checks: list[BaseCheck], backend: DataFrameBackend) -> None:
    if len(backend.dfs) >= 2:
        pass
    else:
        for check in checks:
            if isinstance(check, TemplatedCheck) and check.table is None:
                check.table = "df"


def _validate_table_names_for_dataframe_backend(checks: list[BaseCheck], backend: DataFrameBackend) -> None:
    """
    Validate that all table names referenced in checks exist in the DataFrame backend.

    Args:
        checks: List of checks to validate.
        backend: DataFrame backend instance.

    Raises:
        ValueError: If any table name is not found in the backend's DataFrames.
    """
    available_tables = set(backend.get_available_tables())

    # Extract table names from checks
    required_tables = set()
    for check in checks:
        # Assuming BaseCheck has a method to get table names it references
        # You'll need to implement this based on your BaseCheck structure
        if hasattr(check, "get_table_names"):
            required_tables.update(check.get_table_names())
        elif hasattr(check, "table_name"):
            required_tables.add(check.table_name)
        elif hasattr(check, "table_names"):
            required_tables.update(check.table_names)
        elif hasattr(check, "table"):
            required_tables.add(check.table)
        # Add more patterns as needed based on your BaseCheck implementation

    # Check for missing tables
    missing_tables = required_tables - available_tables
    if missing_tables:
        raise ValueError(
            f"The following tables referenced in checks are not available in the DataFrame backend: "
            f"{sorted(missing_tables)}. Available tables: {sorted(available_tables)}"
        )


def _validate_specification_multi_df(checks: list[BaseCheck], backend: DataFrameBackend) -> None:
    if len(backend.dfs) < 2:
        pass
    else:
        for check in checks:
            if isinstance(check, TemplatedCheck):
                print("dat isn TemplatedCheck")
                if check.table is None:
                    raise ValueError(
                        f"Pre-Validation failed for Check `{check.computed_name}`. You need to supply `table=...` to specify which df to validate when validating multiple dfs"
                    )
            if isinstance(check, TemplatedMultiCheck):
                if check.tables is None:
                    raise ValueError(
                        f"Pre-Validation failed for Check `{check.computed_name}`. You need to set `tables={{...}}` to specify which df to validate when validating multiple dfs"
                    )


def generate_html_report(
    validation_result: ValidationRunResult, max_rows: int = 10, title: Optional[str] = "Validation Report"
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
        "timestamp": validation_result._timestamp,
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
