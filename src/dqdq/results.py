from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

import polars as pl
import pytz
from rich import box
from rich.columns import Columns
from rich.console import Console, ConsoleRenderable, RichCast
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .check_result import CheckResult, CheckResultStatus, SeverityLevel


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


@dataclass
class ReportConfig:
    title: Optional[str] = None
    timezone: str = "UTC"
    show_header: bool = True
    show_summary: bool = True
    show_checks: bool = True
    show_details: bool = False
    show_passed: bool = True
    show_failed: bool = True
    show_errors: bool = True
    show_execution_times: bool = False
    max_sample_rows: int = 3
    compact_mode: bool = False
    use_emojis: bool = True
    use_rich: bool = True


class ReportContent:
    """Container for generated report content that can be printed or returned"""

    def __init__(
        self,
        header: Optional[str] = None,
        summary: Optional[str] = None,
        checks: Optional[str] = None,
        rich_renderables: Optional[list[ConsoleRenderable | RichCast | str]] = None,
    ):
        self.header = header
        self.summary = summary
        self.checks = checks
        self.rich_renderables = rich_renderables

    def to_plain_text(self) -> str:
        """Convert to plain text string"""
        parts = [self.header, self.summary, self.checks]
        return "\n".join(filter(None, parts))

    def has_rich_content(self) -> bool:
        """Check if Rich renderables are available"""
        return self.rich_renderables is not None and len(self.rich_renderables) > 0


class ValidationResult:
    def __init__(self, check_results: list[CheckResult]):
        self.results = check_results
        self._created_utc = datetime.now(timezone.utc)
        self.console = Console()

    @property
    def created_utc(self) -> datetime:
        return self._created_utc

    def created_timezone(self, tz: str) -> datetime:
        return self._created_utc.astimezone(pytz.timezone(tz))

    def all_passed(self) -> bool:
        return all(result.status == CheckResultStatus.PASSED for result in self.results)

    def any_failed(self) -> bool:
        return any(result.status == CheckResultStatus.FAILED for result in self.results)

    def any_errors(self) -> bool:
        return any(result.status == CheckResultStatus.EXECUTION_ERROR for result in self.results)

    def any_failed_or_errors(self) -> bool:
        return self.any_failed() or self.any_errors()

    def any_passed(self) -> bool:
        return any(result.status == CheckResultStatus.PASSED for result in self.results)

    def any_warnings(self) -> bool:
        return any(
            result.status == CheckResultStatus.FAILED and result.check.severity == SeverityLevel.WARNING
            for result in self.results
        )

    def any_critical(self) -> bool:
        return any(
            result.status == CheckResultStatus.FAILED and result.check.severity == SeverityLevel.CRITICAL
            for result in self.results
        )

    @property
    def total_checks(self) -> list[CheckResult]:
        return self.results

    @property
    def passed_checks(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == CheckResultStatus.PASSED]

    @property
    def failed_checks(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == CheckResultStatus.FAILED]

    @property
    def execution_errors(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == CheckResultStatus.EXECUTION_ERROR]

    @property
    def critical_failures(self) -> list[CheckResult]:
        return [r for r in self.failed_checks if r.check.severity == SeverityLevel.CRITICAL]

    @property
    def warning_failures(self) -> list[CheckResult]:
        return [r for r in self.failed_checks if r.check.severity == SeverityLevel.WARNING]

    @property
    def total_checks_count(self) -> int:
        return len(self.results)

    @property
    def passed_checks_count(self) -> int:
        return len(self.passed_checks)

    @property
    def failed_checks_count(self) -> int:
        return len(self.failed_checks)

    @property
    def execution_errors_count(self) -> int:
        return len(self.execution_errors)

    @property
    def critical_failures_count(self) -> int:
        return len(self.critical_failures)

    @property
    def warning_failures_count(self) -> int:
        return len(self.warning_failures)

    def __str__(self) -> str:
        return f"ValidationResult(total={self.total_checks_count}, passed={self.passed_checks_count}, failed={self.failed_checks_count}, errors={self.execution_errors_count})"

    # Public API methods - these now build content first, then print
    def print_report(self, detail_level: str = "summary", tz: str = "UTC", **kwargs: Any) -> None:
        """Print a Rich-styled report to the console"""
        config = self._map_legacy_detail_level(detail_level, dict(tz=tz, **kwargs))
        config.use_rich = True
        content = self._build_report_content(config)
        self._print_content(content)

    def report(self, detail_level: str = "summary", tz: str = "UTC", **kwargs: Any) -> str:
        config = self._map_legacy_detail_level(detail_level, dict(tz=tz, **kwargs))
        config.use_rich = False
        content = self._build_report_content(config)
        return content.to_plain_text()

    def custom_report(self, config: Optional[ReportConfig] = None, **kwargs: Any) -> str:
        if config is None:
            config = ReportConfig()
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config.use_rich = False
        content = self._build_report_content(config)
        return content.to_plain_text()

    def print_custom_report(self, config: Optional[ReportConfig] = None, **kwargs: Any) -> None:
        """Print a custom Rich-styled report to the console"""
        if config is None:
            config = ReportConfig()
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config.use_rich = True
        content = self._build_report_content(config)
        self._print_content(content)

    def quick_summary(self, title: Optional[str] = None, tz: str = "UTC") -> str:
        config = ReportConfig(title=title, timezone=tz, show_checks=False, compact_mode=True, use_rich=False)
        content = self._build_report_content(config)
        return content.to_plain_text()

    def print_quick_summary(self, title: Optional[str] = None, tz: str = "UTC") -> None:
        """Print a quick Rich-styled summary to the console"""
        config = ReportConfig(title=title, timezone=tz, show_checks=False, compact_mode=True, use_rich=True)
        content = self._build_report_content(config)
        self._print_content(content)

    def failures_only(self, title: Optional[str] = None, tz: str = "UTC", show_details: bool = True) -> str:
        config = ReportConfig(title=title, timezone=tz, show_passed=False, show_details=show_details, use_rich=False)
        content = self._build_report_content(config)
        return content.to_plain_text()

    def print_failures_only(self, title: Optional[str] = None, tz: str = "UTC", show_details: bool = True) -> None:
        """Print failures only with Rich styling to the console"""
        config = ReportConfig(title=title, timezone=tz, show_passed=False, show_details=show_details, use_rich=True)
        content = self._build_report_content(config)
        self._print_content(content)

    # Core content building method - this is where the magic happens
    def _build_report_content(self, config: ReportConfig) -> ReportContent:
        """Build all report content incrementally before printing/returning"""
        content = ReportContent()

        if config.use_rich:
            content.rich_renderables = self._build_rich_renderables(config)
        else:
            if config.show_header:
                content.header = self._build_header_text(config)
            if config.show_summary:
                content.summary = self._build_summary_text(config)
            if config.show_checks:
                content.checks = self._build_checks_text(config)

        return content

    def _print_content(self, content: ReportContent) -> None:
        """Print the built content to console"""
        if content.has_rich_content():
            for renderable in content.rich_renderables or []:
                self.console.print(renderable)
        else:
            self.console.print(content.to_plain_text())

    # Rich content builders
    def _build_rich_renderables(self, config: ReportConfig) -> list[ConsoleRenderable | RichCast | str]:
        """Build list of Rich renderables"""
        renderables: list[ConsoleRenderable | RichCast | str] = []

        if config.show_header and not config.compact_mode:
            renderables.append(self._build_rich_header(config))
            renderables.append("")  # Empty line

        if config.show_summary:
            # Add status text centered
            status_text = self._get_status_text()
            renderables.append(Text(status_text, justify="center"))
            renderables.append("")

            # Add summary panel
            renderables.append(self._build_rich_summary_panel(config))
            renderables.append("")

        if config.show_checks:
            checks_panel = self._build_rich_checks_panel(config)
            if checks_panel:
                renderables.append(checks_panel)

                # Add details if requested
                details_panels = self._build_rich_details_panels(config)
                if details_panels:
                    renderables.append("")
                    renderables.extend(details_panels)

        return renderables

    def _build_rich_header(self, config: ReportConfig) -> Panel:
        """Build Rich header panel"""
        ts = self.created_timezone(config.timezone).strftime("%Y-%m-%d %H:%M:%S %Z")
        title = config.title or "Validation Results"

        header_text = Text(f"{title}", style="bold white")
        timestamp_text = Text(f"Generated: {ts}", style="dim white")

        return Panel(Text.assemble(header_text, "\n", timestamp_text), border_style="blue", padding=(1, 2))

    def _get_status_text(self) -> str:
        """Get the main status text with emoji"""
        if self.all_passed():
            return "✅ ALL CHECKS PASSED"
        else:
            return "❌ CHECKS FAILED OR ERRORS OCCURRED"

    def _build_rich_summary_panel(self, config: ReportConfig) -> Panel:
        """Build Rich summary panel"""
        border_style = "green" if self.all_passed() else "red"

        # Create summary table
        summary_table = Table(show_header=False, box=None, padding=(0, 1))
        summary_table.add_column(style="cyan", justify="left")
        summary_table.add_column(style="white", justify="right")

        summary_table.add_row("Total checks:", str(self.total_checks_count))
        summary_table.add_row("Passed:", f"[green]{self.passed_checks_count}[/green]")

        if self.critical_failures_count > 0:
            summary_table.add_row("Failed (Critical):", f"[red]{self.critical_failures_count}[/red]")
        else:
            summary_table.add_row("Failed (Critical):", f"[dim]{self.critical_failures_count}[/dim]")

        if self.warning_failures_count > 0:
            summary_table.add_row("Failed (Warning):", f"[yellow]{self.warning_failures_count}[/yellow]")
        else:
            summary_table.add_row("Failed (Warning):", f"[dim]{self.warning_failures_count}[/dim]")

        if self.execution_errors_count > 0:
            summary_table.add_row("Execution errors:", f"[magenta]{self.execution_errors_count}[/magenta]")
        else:
            summary_table.add_row("Execution errors:", f"[dim]{self.execution_errors_count}[/dim]")

        return Panel(Columns([summary_table], expand=True), title="Summary", border_style=border_style, padding=(1, 2))

    def _build_rich_checks_panel(self, config: ReportConfig) -> Optional[Panel]:
        """Build Rich checks panel"""
        filtered_results = self._get_filtered_results(config)
        if not filtered_results:
            return None

        # Create checks table
        checks_table = Table(show_header=True, header_style="bold cyan", box=box.ROUNDED, expand=True)
        checks_table.add_column("Status", style="bold", width=8, justify="center")
        checks_table.add_column("Severity", width=10, justify="center")
        checks_table.add_column("Check Name", style="bold")
        checks_table.add_column("Result", justify="right")

        if config.show_execution_times:
            checks_table.add_column("Time", justify="right", style="dim")

        for result in filtered_results:
            row_data = self._build_rich_check_row(result, config)
            checks_table.add_row(*row_data)

        return Panel(checks_table, title="Detailed Results", border_style="blue", padding=(1, 1))

    def _build_rich_check_row(self, result: CheckResult, config: ReportConfig) -> list[str]:
        """Build a single Rich check row"""
        # Status icon and color
        if result.status == CheckResultStatus.PASSED:
            status_cell = "[green]✅ PASS[/green]"
        elif result.status == CheckResultStatus.FAILED:
            if result.check.severity == SeverityLevel.CRITICAL:
                status_cell = "[red]❌ FAIL[/red]"
            else:
                status_cell = "[yellow]⚠️  WARN[/yellow]"
        else:  # EXECUTION_ERROR
            status_cell = "[magenta]💥 ERROR[/magenta]"

        # Severity
        if result.check.severity == SeverityLevel.CRITICAL:
            severity_cell = "[red]CRITICAL[/red]"
        else:
            severity_cell = "[yellow]WARNING[/yellow]"

        # Check name
        check_name = result.check.computed_name

        # Result details
        if result.status == CheckResultStatus.EXECUTION_ERROR:
            result_cell = f"[red]{result.error_message or '(No error message)'}[/red]"
        elif result.status == CheckResultStatus.FAILED:
            count = result.df_result.height if result.df_result is not None else 0
            result_cell = f"[red]{count} rows[/red]"
        else:  # PASSED
            result_cell = "[green]✓[/green]"

        row_data = [status_cell, severity_cell, check_name, result_cell]

        if config.show_execution_times:
            time_cell = f"{result.execution_time:.2f}s" if hasattr(result, "execution_time") else "-"
            row_data.append(time_cell)

        return row_data

    def _build_rich_details_panels(self, config: ReportConfig) -> list[Panel]:
        """Build Rich details panels"""
        if not config.show_details:
            return []

        panels = []
        filtered_results = self._get_filtered_results(config)

        for result in filtered_results:
            details_content = self._build_result_details_content(result, config)
            if details_content:
                panel = Panel(
                    "\n".join(details_content),
                    title=f"Details: {result.check.computed_name}",
                    border_style="dim",
                    padding=(1, 2),
                )
                panels.append(panel)

        return panels

    def _build_result_details_content(self, result: CheckResult, config: ReportConfig) -> list[str]:
        """Build details content for a single result"""
        details_content = []

        if result.status == CheckResultStatus.EXECUTION_ERROR and result.details:
            details_content.append(f"[red]Error Details:[/red] {result.details}")
        elif result.status == CheckResultStatus.FAILED:
            if result.df_result is not None and result.df_result.height > 0:
                details_content.append("[yellow]Sample of failed rows:[/yellow]")
                sample = result.df_result.head(config.max_sample_rows)
                df_str = str(sample)
                details_content.append(f"[dim]{df_str}[/dim]")
            if result.details:
                details_content.append(f"[yellow]Additional Details:[/yellow] {result.details}")
        elif result.status == CheckResultStatus.PASSED and result.details:
            details_content.append(f"[green]Details:[/green] {result.details}")

        return details_content

    # Plain text content builders
    def _build_header_text(self, config: ReportConfig) -> str:
        """Build plain text header"""
        if config.compact_mode:
            return ""
        ts = self.created_timezone(config.timezone).strftime("%Y-%m-%d %H:%M:%S %Z")
        return "\n".join(["=" * 50, f"{config.title or 'Validation Results'} ({ts})", "=" * 50])

    def _build_summary_text(self, config: ReportConfig) -> str:
        """Build plain text summary"""
        status_text = "ALL CHECKS PASSED" if self.all_passed() else "CHECKS FAILED OR ERRORS OCCURRED"
        if config.use_emojis:
            status_line = f"{'✅' if self.all_passed() else '❌'} {status_text}"
        else:
            status_line = f"[{'PASS' if self.all_passed() else 'FAIL'}] {status_text}"

        summary_parts = [
            status_line,
            "-" * 40,
            f"Total checks: {self.total_checks_count}",
            f"Passed: {self.passed_checks_count}",
            f"Failed (Critical): {self.critical_failures_count}",
            f"Failed (Warning): {self.warning_failures_count}",
            f"Execution errors: {self.execution_errors_count}",
            "-" * 40,
        ]
        return "\n".join(summary_parts)

    def _build_checks_text(self, config: ReportConfig) -> str:
        """Build plain text checks section"""
        filtered_results = self._get_filtered_results(config)
        if not filtered_results:
            return ""

        parts = ["Checks:" if not config.compact_mode else ""]
        for result in filtered_results:
            parts.append(self._build_check_line_text(result, config))
            if config.show_details:
                parts.extend(self._build_check_details_text(result, config))
                if not config.compact_mode:
                    parts.append("")

        if not config.compact_mode and parts and parts[-1] == "":
            parts.pop()
            parts.append("-" * 40)

        return "\n".join(parts)

    def _build_check_line_text(self, result: CheckResult, config: ReportConfig) -> str:
        """Build a single check line for plain text"""
        fail_icons = {
            "CRITICAL": "❌" if config.use_emojis else "[FAIL]",
            "WARNING": "⚠️" if config.use_emojis else "[WARN]",
        }

        icon = {
            CheckResultStatus.PASSED: "✅" if config.use_emojis else "[PASS]",
            CheckResultStatus.FAILED: fail_icons.get(result.check.severity.value, "❌"),
            CheckResultStatus.EXECUTION_ERROR: "💥" if config.use_emojis else "[ERROR]",
        }[result.status]

        prefix = "- " if not config.compact_mode else ""
        line = f"{prefix}{icon} [{result.status.value}] [{result.check.severity}] {result.check.computed_name}"

        if result.status == CheckResultStatus.EXECUTION_ERROR:
            line += f": {result.error_message or '(No error message)'}"
        elif result.status == CheckResultStatus.FAILED:
            count = result.df_result.height if result.df_result is not None else 0
            line += f": Found {count} rows"
        elif result.status == CheckResultStatus.PASSED and config.show_execution_times:
            line += f" (in {result.execution_time:.2f}s)"

        return line

    def _build_check_details_text(self, result: CheckResult, config: ReportConfig) -> list[str]:
        """Build check details for plain text"""
        indent = "  " if not config.compact_mode else ""
        lines = []

        if result.status == CheckResultStatus.EXECUTION_ERROR and result.details:
            lines.append(f"{indent}Details: {result.details}")
        elif result.status == CheckResultStatus.FAILED:
            if result.df_result is not None and result.df_result.height > 0:
                lines.append(f"{indent}Sample of failed rows:")
                sample = result.df_result.head(config.max_sample_rows)
                for line in str(sample).split("\n"):
                    lines.append(f"{indent}  {line}")
            if result.details:
                lines.append(f"{indent}Details: {result.details}")
        elif result.status == CheckResultStatus.PASSED and result.details:
            lines.append(f"{indent}Details: {result.details}")

        return lines

    # Helper methods
    def _get_filtered_results(self, config: ReportConfig) -> list[CheckResult]:
        """Get filtered results based on config"""
        results = self._sorted_results_by_status()
        filtered = []

        for r in results:
            if r.status == CheckResultStatus.PASSED and not config.show_passed:
                continue
            if r.status == CheckResultStatus.FAILED and not config.show_failed:
                continue
            if r.status == CheckResultStatus.EXECUTION_ERROR and not config.show_errors:
                continue
            filtered.append(r)

        return filtered

    def _map_legacy_detail_level(self, level: str, params: dict) -> ReportConfig:
        config = ReportConfig()
        config.timezone = params.get("tz", "UTC")
        for k in ReportConfig.__annotations__:
            if k in params:
                setattr(config, k, params[k])
        match level:
            case "summary":
                config.show_checks = False
            case "failures":
                config.show_passed = False
            case "full":
                config.show_details = True
                config.show_execution_times = True
            case "statuses":
                config.show_details = False
            case "compact":
                config.compact_mode = True
                config.show_header = False
        return config

    def _sorted_results_by_status(self) -> list[CheckResult]:
        return sorted(
            self.results,
            key=lambda r: {
                CheckResultStatus.EXECUTION_ERROR: 0,
                CheckResultStatus.FAILED: 1,
                CheckResultStatus.PASSED: 2,
            }[r.status],
        )
