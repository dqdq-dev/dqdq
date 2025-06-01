from typing import Any, Optional, Union
from datetime import datetime, timezone
from enum import Enum
import pytz
from .check_result import CheckResult, CheckResultStatus

import polars as pl
from dataclasses import dataclass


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
    """Configuration class for customizing validation reports"""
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


class ValidationResult:
    def __init__(self, check_results: list[CheckResult]):
        self.results = check_results
        self._created_utc = datetime.now(timezone.utc)

    @property
    def created_utc(self) -> datetime:
        return self._created_utc

    def created_timezone(self, tz: str) -> datetime:
        """Return the creation timestamp converted to the specified timezone."""
        return self._created_utc.astimezone(pytz.timezone(tz))

    def all_passed(self) -> bool:
        return all(result.status == CheckResultStatus.PASSED for result in self.results)

    @property
    def total_checks(self) -> list[CheckResult]:
        return self.results

    @property
    def passed_checks(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == CheckResultStatus.PASSED]

    @property
    def failed_checks(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == CheckResultStatus.FAILED]
    
    @property
    def execution_errors(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == CheckResultStatus.EXECUTION_ERROR]
    
    @property
    def total_checks_count(self) -> int:
        return len(self.total_checks)
    
    @property
    def passed_checks_count(self) -> int:
        return len(self.passed_checks)
    
    @property
    def failed_checks_count(self) -> int:
        return len(self.failed_checks)

    @property
    def execution_errors_count(self) -> int:
        return len(self.execution_errors)
    

    def __str__(self) -> str:
        report_summary = f"ValidationResult("
        report_summary += f"total={self.total_checks_count}, "
        report_summary += f"passed={self.passed_checks_count}, "
        report_summary += f"failed={self.failed_checks_count}, "
        report_summary += f"errors={self.execution_errors_count})"
        return report_summary

    def report(self, 
               detail_level: str = "summary", 
               tz: str = "UTC",
               title: Optional[str] = None,
               show_header: bool = True,
               show_summary: bool = True,
               show_checks: bool = True,
               show_details: bool = False,
               show_passed: bool = True,
               show_failed: bool = True,
               show_errors: bool = True,
               show_execution_times: bool = False,
               max_sample_rows: int = 3,
               compact_mode: bool = False,
               use_emojis: bool = True) -> str:
        """
        Generate a customizable validation report.
        
        Args:
            detail_level: Legacy parameter for backward compatibility ("summary", "failures", "full", "statuses", "compact")
            tz: Timezone for timestamp display
            title: Custom title for the report
            show_header: Whether to show the header section
            show_summary: Whether to show the summary statistics
            show_checks: Whether to show individual check results
            show_details: Whether to show detailed information for each check
            show_passed: Whether to include passed checks in the output
            show_failed: Whether to include failed checks in the output
            show_errors: Whether to include error checks in the output
            show_execution_times: Whether to show execution times for passed checks
            max_sample_rows: Maximum number of sample rows to show for failed checks
            compact_mode: Use compact formatting with less whitespace
            use_emojis: Whether to use emoji icons in the output
        """
        # Handle legacy detail_level parameter by mapping to new parameters
        config = self._map_legacy_detail_level(detail_level, locals())
        
        return self._generate_report(config)

    def custom_report(self, config: Optional[ReportConfig] = None, **kwargs) -> str:
        """
        Generate a report using a ReportConfig object or keyword arguments.
        
        Args:
            config: ReportConfig object with all settings
            **kwargs: Individual configuration parameters (override config if both provided)
        """
        if config is None:
            config = ReportConfig()
        
        # Override config with any provided kwargs
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        
        return self._generate_report(config)

    def quick_summary(self, title: Optional[str] = None, tz: str = "UTC") -> str:
        """Generate a quick summary report with just the essentials."""
        config = ReportConfig(
            title=title,
            timezone=tz,
            show_checks=False,
            compact_mode=True
        )
        return self._generate_report(config)

    def failures_only(self, title: Optional[str] = None, tz: str = "UTC", show_details: bool = True) -> str:
        """Generate a report showing only failed and error checks."""
        config = ReportConfig(
            title=title,
            timezone=tz,
            show_passed=False,
            show_details=show_details
        )
        return self._generate_report(config)

    def _map_legacy_detail_level(self, detail_level: str, params: dict) -> ReportConfig:
        """Map legacy detail_level parameter to new ReportConfig for backward compatibility."""
        allowed_levels = {"summary", "failures", "full", "statuses", "compact"}
        if detail_level not in allowed_levels:
            raise ValueError(f"Invalid detail_level '{detail_level}'. Must be one of {allowed_levels}")

        # Start with defaults and override based on detail_level
        config = ReportConfig()
        
        # Apply explicit parameters from function call
        config.timezone = params.get('tz', 'UTC')
        config.title = params.get('title')
        config.show_header = params.get('show_header', True)
        config.show_summary = params.get('show_summary', True)
        config.show_checks = params.get('show_checks', True)
        config.show_details = params.get('show_details', False)
        config.show_passed = params.get('show_passed', True)
        config.show_failed = params.get('show_failed', True)
        config.show_errors = params.get('show_errors', True)
        config.show_execution_times = params.get('show_execution_times', False)
        config.max_sample_rows = params.get('max_sample_rows', 3)
        config.compact_mode = params.get('compact_mode', False)
        config.use_emojis = params.get('use_emojis', True)

        # Override based on legacy detail_level
        match detail_level:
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

    def _generate_report(self, config: ReportConfig) -> str:
        """Generate the actual report based on configuration."""
        parts = []
        
        # Header section
        if config.show_header:
            parts.append(self._generate_header(config))
        
        # Summary section
        if config.show_summary:
            parts.append(self._generate_summary(config))
        
        # Checks section
        if config.show_checks:
            checks_section = self._generate_checks_section(config)
            if checks_section:
                parts.extend(checks_section)
        
        # Join parts with appropriate spacing
        separator = "\n" if config.compact_mode else "\n"
        return separator.join(filter(None, parts))

    def _generate_header(self, config: ReportConfig) -> str:
        """Generate the header section."""
        if config.compact_mode:
            return ""
        
        report_time = self.created_timezone(config.timezone).strftime('%Y-%m-%d %H:%M:%S %Z')
        title = config.title or "Validation Results"
        
        header_parts = [
            "=" * 50,
            f"{title} ({report_time})",
            "=" * 50
        ]
        
        return "\n".join(header_parts)

    def _generate_summary(self, config: ReportConfig) -> str:
        """Generate the summary section."""
        status_text = "ALL CHECKS PASSED" if self.all_passed() else "CHECKS FAILED OR ERRORS OCCURRED"
        
        if config.use_emojis:
            status_emoji = "✅" if self.all_passed() else "❌"
            status_line = f"{status_emoji} {status_text}"
        else:
            status_line = f"[{'PASS' if self.all_passed() else 'FAIL'}] {status_text}"
        
        if config.compact_mode:
            return f"{status_line} (Total: {self.total_checks_count}, Passed: {self.passed_checks_count}, Failed: {self.failed_checks_count}, Errors: {self.execution_errors_count})"
        
        summary_parts = [
            status_line,
            "-" * 40,
            "Summary:",
            f"Total checks: {self.total_checks_count}",
            f"Passed checks: {self.passed_checks_count}",
            f"Failed checks: {self.failed_checks_count}",
            f"Execution errors: {self.execution_errors_count}",
            "-" * 40
        ]
        
        return "\n".join(summary_parts)

    def _generate_checks_section(self, config: ReportConfig) -> list[str]:
        """Generate the checks section."""
        # Filter results based on configuration
        filtered_results = []
        for result in self._sorted_results_by_status():
            if result.status == CheckResultStatus.PASSED and not config.show_passed:
                continue
            if result.status == CheckResultStatus.FAILED and not config.show_failed:
                continue
            if result.status == CheckResultStatus.EXECUTION_ERROR and not config.show_errors:
                continue
            filtered_results.append(result)
        
        if not filtered_results:
            return []
        
        checks_parts = ["Checks:" if not config.compact_mode else ""]
        
        for result in filtered_results:
            check_line = self._format_check_line(result, config)
            checks_parts.append(check_line)
            
            # Add details if requested
            if config.show_details:
                details = self._format_check_details(result, config)
                if details:
                    checks_parts.extend(details)
                    if not config.compact_mode:
                        checks_parts.append("")  # Blank line between checks
        
        if not config.compact_mode:
            # Remove last empty line and add separator
            if checks_parts and checks_parts[-1] == "":
                checks_parts.pop()
            checks_parts.append("-" * 40)
        
        return checks_parts

    def _sorted_results_by_status(self) -> list[CheckResult]:
        """Sort results by status: errors first, then failures, then passed"""
        return sorted(self.results, key=lambda r: {
            CheckResultStatus.EXECUTION_ERROR: 0,
            CheckResultStatus.FAILED: 1,
            CheckResultStatus.PASSED: 2
        }[r.status])

    def _format_check_line(self, result: CheckResult, config: ReportConfig) -> str:
        """Format a check result line consistently"""
        if config.use_emojis:
            icon = {
                CheckResultStatus.PASSED: "✅",
                CheckResultStatus.FAILED: "❌",
                CheckResultStatus.EXECUTION_ERROR: "💥",
            }[result.status]
        else:
            icon = {
                CheckResultStatus.PASSED: "[PASS]",
                CheckResultStatus.FAILED: "[FAIL]",
                CheckResultStatus.EXECUTION_ERROR: "[ERROR]",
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
        """Format detailed information for a check result"""
        details = []
        indent = "  " if not config.compact_mode else ""
        
        if result.status == CheckResultStatus.EXECUTION_ERROR:
            if result.details:
                details.append(f"{indent}Details: {result.details}")
        elif result.status == CheckResultStatus.FAILED:
            if result.df_result is not None and len(result.df_result) > 0:
                details.append(f"{indent}Sample of failed rows:")
                # Show first few rows of the failed data
                sample_df = result.df_result.head(config.max_sample_rows)
                df_str = str(sample_df)
                # Indent each line of the dataframe output
                for line in df_str.split("\n"):
                    details.append(f"{indent}  {line}")
            if result.details:
                details.append(f"{indent}Details: {result.details}")
        elif result.status == CheckResultStatus.PASSED:
            if result.details:
                details.append(f"{indent}Details: {result.details}")
        
        return details