import os

import polars as pl
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .checks import SeverityLevel
from .results import CheckResult, CheckResultStatus, ValidationRunResult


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
    return str(result.status.value)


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

    return sorted(results, key=lambda r: (status_order.get(r.status, 999), severity_order.get(r.check.severity, 999)))


def generate_html_report(result: ValidationRunResult, max_rows: int = 10) -> str:
    env = Environment(
        loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "templates")),
        autoescape=select_autoescape(["html", "xml"]),
    )

    env.filters["get_status_class"] = _get_status_class
    env.filters["format_status_text"] = _format_status_text
    env.filters["format_failures_table"] = lambda f: _format_failures_table(f, max_rows)

    template = env.get_template("validation_report.html")

    context = {
        "results": _sort_results(result.results),
        "timestamp": result._timestamp,
        "max_rows": max_rows,
    }

    return template.render(**context)
