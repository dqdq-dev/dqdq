from enum import Enum
from typing import Any, Callable, Optional, Union

import sqlparse


class SeverityLevel(str, Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

    def __str__(self) -> str:
        return self.value


class BaseCheck:
    def __init__(self, name: Optional[str] = None, severity: Union[SeverityLevel, str] = SeverityLevel.CRITICAL):
        if isinstance(severity, str):
            severity = SeverityLevel[severity.upper()]
        self.name = name
        self.severity = severity

    @property
    def computed_name(self) -> str:
        return self.name or self.__class__.__name__


class TemplatedCheck(BaseCheck):
    def __init__(
        self, table: Optional[str] = None, name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL
    ):
        super().__init__(name, severity)
        self.table = table

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}"


class SQLCheck(BaseCheck):
    def __init__(self, query: str, name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL):
        super().__init__(name, severity)
        self.query = query

    @property
    def formatted_query(self) -> str:
        return str(sqlparse.format(self.query, reindent=True, keyword_case="upper"))

    @property
    def computed_name(self) -> str:
        return self.name or self.__class__.__name__


class NotNull(TemplatedCheck):
    def __init__(
        self,
        column: str,
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)
        self.column = column

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({self.column})"


class NotNullAnd(TemplatedCheck):
    def __init__(
        self,
        columns: list[str],
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)
        self.columns = columns

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


class NotNullOr(TemplatedCheck):
    def __init__(
        self,
        columns: list[str],
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)
        self.columns = columns

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


class Unique(TemplatedCheck):
    def __init__(
        self,
        column: Optional[str] = None,
        columns: Optional[list[str]] = None,
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)

        if (column is None) == (columns is None):
            raise ValueError("Exactly one of 'column' or 'columns' must be provided, not both or neither.")

        self.columns: list[str] = [column] if column else (columns or [])

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


class UniqueAll(TemplatedCheck):
    def __init__(
        self,
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}(all columns)"


class UniqueAllExcept(TemplatedCheck):
    def __init__(
        self,
        exclude_columns: list[str],
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)
        self.exclude_columns = exclude_columns

    @property
    def computed_name(self) -> str:
        excluded = ", ".join(self.exclude_columns)
        return self.name or f"{self.__class__.__name__} on {self.table}(excluding: {excluded})"


class IsIn(TemplatedCheck):
    def __init__(
        self,
        column: str,
        allowed_values: list,
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)

        if not allowed_values:
            raise ValueError("allowed_values must not be empty")

        self.column = column
        self.allowed_values = allowed_values

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}.{self.column} in {self.allowed_values}"


class IsBetween(TemplatedCheck):
    def __init__(
        self,
        column: str,
        lower_bound: float,
        upper_bound: float,
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
    ):
        super().__init__(table, name, severity)

        if lower_bound is None or upper_bound is None:
            raise ValueError("Both lower_bound and upper_bound must be specified")

        self.column = column
        self.lower_bound = lower_bound
        self.upper_bound = upper_bound

    @property
    def computed_name(self) -> str:
        return (
            self.name
            or f"{self.__class__.__name__} on {self.table}.{self.column} between {self.lower_bound} and {self.upper_bound}"
        )


class PythonCheck(BaseCheck):
    """
    A flexible check that allows users to execute arbitrary Python logic on dataframes.

    The check function should accept a dataframe and return either:
    - A dataframe containing rows that failed the check (empty dataframe = all passed)
    - A boolean (True = passed, False = failed)
    - A tuple of (result_dataframe, details_string) for additional context

    Examples:
        # Simple validation function
        def validate_age_range(df):
            return df.filter(pl.col("age") < 0)  # Return invalid ages

        # Function with custom details
        def validate_email_format(df):
            invalid_emails = df.filter(~pl.col("email").str.contains("@"))
            details = f"Found {len(invalid_emails)} invalid email formats"
            return invalid_emails, details

        # Boolean return
        def validate_row_count(df):
            return len(df) > 0  # True if dataframe has rows
    """

    def __init__(
        self,
        check_function: Callable[[Any], Union[Any, bool, tuple[Any, str]]],
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: SeverityLevel = SeverityLevel.CRITICAL,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name, severity)
        self.check_function = check_function
        self.table = table
        self.description = description

        if not callable(check_function):
            raise TypeError("check_function must be callable")

    @property
    def computed_name(self) -> str:
        if self.name:
            return self.name
        elif self.description:
            return f"PythonCheck: {self.description}"
        elif hasattr(self.check_function, "__name__"):
            func_name = self.check_function.__name__
            if self.table:
                return f"PythonCheck({func_name}) on {self.table}"
            else:
                return f"PythonCheck({func_name})"
        else:
            return f"PythonCheck on {self.table}" if self.table else "PythonCheck"
