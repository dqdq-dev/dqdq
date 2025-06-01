from typing import Any, Optional, Union
from datetime import datetime, timezone
from enum import Enum
import pytz
from .check_result import CheckResult, CheckResultStatus, SeverityLevel

import polars as pl
from dataclasses import dataclass
from rich.console import Console
from rich.text import Text
from rich.panel import Panel
from rich.table import Table
from rich.columns import Columns
from rich import box
from rich.padding import Padding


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
    use_rich: bool = True  # New option to enable Rich styling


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
        return any(result.status == CheckResultStatus.FAILED and result.check.severity == SeverityLevel.WARNING for result in self.results)

    def any_critical(self) -> bool:
        return any(result.status == CheckResultStatus.FAILED and result.check.severity == SeverityLevel.CRITICAL for result in self.results)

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

    def print_report(self, detail_level: str = "summary", tz: str = "UTC", **kwargs) -> None:
        """Print a Rich-styled report to the console"""
        config = self._map_legacy_detail_level(detail_level, dict(tz=tz, **kwargs))
        config.use_rich = True
        self._print_rich_report(config)

    def report(self, detail_level: str = "summary", tz: str = "UTC", **kwargs) -> str:
        config = self._map_legacy_detail_level(detail_level, dict(tz=tz, **kwargs))
        if config.use_rich:
            # For string output, disable rich and return plain text
            config.use_rich = False
        return self._generate_report(config)

    def custom_report(self, config: Optional[ReportConfig] = None, **kwargs) -> str:
        if config is None:
            config = ReportConfig()
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        return self._generate_report(config)

    def print_custom_report(self, config: Optional[ReportConfig] = None, **kwargs) -> None:
        """Print a custom Rich-styled report to the console"""
        if config is None:
            config = ReportConfig()
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config.use_rich = True
        self._print_rich_report(config)

    def quick_summary(self, title: Optional[str] = None, tz: str = "UTC") -> str:
        config = ReportConfig(title=title, timezone=tz, show_checks=False, compact_mode=True)
        return self._generate_report(config)

    def print_quick_summary(self, title: Optional[str] = None, tz: str = "UTC") -> None:
        """Print a quick Rich-styled summary to the console"""
        config = ReportConfig(title=title, timezone=tz, show_checks=False, compact_mode=True, use_rich=True)
        self._print_rich_report(config)

    def failures_only(self, title: Optional[str] = None, tz: str = "UTC", show_details: bool = True) -> str:
        config = ReportConfig(title=title, timezone=tz, show_passed=False, show_details=show_details)
        return self._generate_report(config)

    def print_failures_only(self, title: Optional[str] = None, tz: str = "UTC", show_details: bool = True) -> None:
        """Print failures only with Rich styling to the console"""
        config = ReportConfig(title=title, timezone=tz, show_passed=False, show_details=show_details, use_rich=True)
        self._print_rich_report(config)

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

    def _print_rich_report(self, config: ReportConfig) -> None:
        """Generate and print a Rich-styled report"""
        if config.show_header and not config.compact_mode:
            self._print_rich_header(config)
        
        if config.show_summary:
            self._print_rich_summary(config)
        
        if config.show_checks:
            self._print_rich_checks(config)

    def _print_rich_header(self, config: ReportConfig) -> None:
        """Print Rich-styled header"""
        ts = self.created_timezone(config.timezone).strftime('%Y-%m-%d %H:%M:%S %Z')
        title = config.title or 'Validation Results'
        
        header_text = Text(f"{title}", style="bold white")
        timestamp_text = Text(f"Generated: {ts}", style="dim white")
        
        header_panel = Panel(
            Text.assemble(header_text, "\n", timestamp_text),
            border_style="blue",
            padding=(1, 2)
        )
        self.console.print(header_panel)
        self.console.print()

    def _print_rich_summary(self, config: ReportConfig) -> None:
        """Print Rich-styled summary"""
        # Main status
        if self.all_passed():
            status_text = Text("✅ ALL CHECKS PASSED", style="bold green")
            border_style = "green"
        else:
            status_text = Text("❌ CHECKS FAILED OR ERRORS OCCURRED", style="bold red")
            border_style = "red"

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

        # Create the summary panel
        summary_content = Text.assemble(status_text, "\n\n")
        summary_panel = Panel(
            Columns([summary_table], expand=True),
            title="Summary",
            border_style=border_style,
            padding=(1, 2)
        )
        
        self.console.print(status_text, justify="center")
        self.console.print()
        self.console.print(summary_panel)
        self.console.print()

    def _print_rich_checks(self, config: ReportConfig) -> None:
        """Print Rich-styled checks section"""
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
        
        if not filtered:
            return

        # Create checks table
        checks_table = Table(
            show_header=True,
            header_style="bold cyan",
            box=box.ROUNDED,
            expand=True
        )
        
        checks_table.add_column("Status", style="bold", width=8, justify="center")
        checks_table.add_column("Severity", width=10, justify="center")
        checks_table.add_column("Check Name", style="bold")
        checks_table.add_column("Result", justify="right")
        
        if config.show_execution_times:
            checks_table.add_column("Time", justify="right", style="dim")

        for result in filtered:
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
                count = len(result.df_result) if result.df_result is not None else 0
                result_cell = f"[red]{count} rows[/red]"
            else:  # PASSED
                result_cell = "[green]✓[/green]"

            # Add row to table
            row_data = [status_cell, severity_cell, check_name, result_cell]
            if config.show_execution_times:
                time_cell = f"{result.execution_time:.2f}s" if hasattr(result, 'execution_time') else "-"
                row_data.append(time_cell)
            
            checks_table.add_row(*row_data)

        # Print the checks table
        checks_panel = Panel(
            checks_table,
            title="Detailed Results",
            border_style="blue",
            padding=(1, 1)
        )
        self.console.print(checks_panel)

        # Print details if requested
        if config.show_details:
            self._print_rich_details(filtered, config)

    def _print_rich_details(self, results: list[CheckResult], config: ReportConfig) -> None:
        """Print Rich-styled details for failed checks"""
        details_shown = False
        
        for result in results:
            if result.status == CheckResultStatus.PASSED and not result.details:
                continue
                
            details_content = []
            
            if result.status == CheckResultStatus.EXECUTION_ERROR and result.details:
                details_content.append(f"[red]Error Details:[/red] {result.details}")
            elif result.status == CheckResultStatus.FAILED:
                if result.df_result is not None and len(result.df_result) > 0:
                    details_content.append(f"[yellow]Sample of failed rows:[/yellow]")
                    sample = result.df_result.head(config.max_sample_rows)
                    # Format the dataframe with syntax highlighting
                    df_str = str(sample)
                    details_content.append(f"[dim]{df_str}[/dim]")
                if result.details:
                    details_content.append(f"[yellow]Additional Details:[/yellow] {result.details}")
            elif result.status == CheckResultStatus.PASSED and result.details:
                details_content.append(f"[green]Details:[/green] {result.details}")
            
            if details_content:
                if not details_shown:
                    self.console.print()
                    details_shown = True
                
                detail_panel = Panel(
                    "\n".join(details_content),
                    title=f"Details: {result.check.computed_name}",
                    border_style="dim",
                    padding=(1, 2)
                )
                self.console.print(detail_panel)

    def _generate_report(self, config: ReportConfig) -> str:
        """Generate plain text report (original functionality)"""
        parts = []
        if config.show_header:
            parts.append(self._generate_header(config))
        if config.show_summary:
            parts.append(self._generate_summary(config))
        if config.show_checks:
            parts.extend(self._generate_checks_section(config))
        return "\n".join(filter(None, parts))

    def _generate_header(self, config: ReportConfig) -> str:
        if config.compact_mode:
            return ""
        ts = self.created_timezone(config.timezone).strftime('%Y-%m-%d %H:%M:%S %Z')
        return "\n".join([
            "=" * 50,
            f"{config.title or 'Validation Results'} ({ts})",
            "=" * 50
        ])

    def _generate_summary(self, config: ReportConfig) -> str:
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
            "-" * 40
        ]
        return "\n".join(summary_parts)

    def _generate_checks_section(self, config: ReportConfig) -> list[str]:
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
        if not filtered:
            return []

        parts = ["Checks:" if not config.compact_mode else ""]
        for r in filtered:
            parts.append(self._format_check_line(r, config))
            if config.show_details:
                parts.extend(self._format_check_details(r, config))
                if not config.compact_mode:
                    parts.append("")
        if not config.compact_mode and parts[-1] == "":
            parts.pop()
            parts.append("-" * 40)
        return parts

    def _sorted_results_by_status(self) -> list[CheckResult]:
        return sorted(self.results, key=lambda r: {
            CheckResultStatus.EXECUTION_ERROR: 0,
            CheckResultStatus.FAILED: 1,
            CheckResultStatus.PASSED: 2
        }[r.status])

    def _format_check_line(self, result: CheckResult, config: ReportConfig) -> str:
        icon = {
            CheckResultStatus.PASSED: "✅" if config.use_emojis else "[PASS]",
            CheckResultStatus.FAILED: {
                SeverityLevel.CRITICAL: "❌" if config.use_emojis else "[FAIL]",
                SeverityLevel.WARNING: "⚠️" if config.use_emojis else "[WARN]"
            }.get(result.check.severity, "❌"),
            CheckResultStatus.EXECUTION_ERROR: "💥" if config.use_emojis else "[ERROR]",
        }[result.status]

        prefix = "- " if not config.compact_mode else ""
        line = f"{prefix}{icon} [{result.status.value}] [{result.check.severity}] {result.check.computed_name}"

        if result.status == CheckResultStatus.EXECUTION_ERROR:
            line += f": {result.error_message or '(No error message)'}"
        elif result.status == CheckResultStatus.FAILED:
            count = len(result.df_result) if result.df_result is not None else 0
            line += f": Found {count} rows"
        elif result.status == CheckResultStatus.PASSED and config.show_execution_times:
            line += f" (in {result.execution_time:.2f}s)"

        return line

    def _format_check_details(self, result: CheckResult, config: ReportConfig) -> list[str]:
        indent = "  " if not config.compact_mode else ""
        lines = []
        if result.status == CheckResultStatus.EXECUTION_ERROR and result.details:
            lines.append(f"{indent}Details: {result.details}")
        elif result.status == CheckResultStatus.FAILED:
            if result.df_result is not None and len(result.df_result) > 0:
                lines.append(f"{indent}Sample of failed rows:")
                sample = result.df_result.head(config.max_sample_rows)
                for line in str(sample).split("\n"):
                    lines.append(f"{indent}  {line}")
            if result.details:
                lines.append(f"{indent}Details: {result.details}")
        elif result.status == CheckResultStatus.PASSED and result.details:
            lines.append(f"{indent}Details: {result.details}")
        return lines