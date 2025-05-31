from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Union

import polars as pl
import sqlparse


class SeverityLevel(str, Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class CheckResultStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    EXECUTION_ERROR = "EXECUTION_ERROR"


@dataclass()
class BaseCheck:
    name: Optional[str] = None
    severity: SeverityLevel = SeverityLevel.CRITICAL

    @property
    def computed_name(self) -> str:
        return self.name or self.__class__.__name__

@dataclass(kw_only=True)
class SQLBasedCheck(BaseCheck):

    @property
    def compiled_query(self) -> str:
        pass

    @property
    def formatted_query(self) -> str:
        return sqlparse.format(self.compiled_query, reindent=True, keyword_case='upper')


@dataclass(kw_only=True)
class SQLCheck(SQLBasedCheck):
    query: str

    @property
    def compiled_query(self) -> str:
        return self.query
    
@dataclass(kw_only=True)
class TemplatedCheck(BaseCheck):
    table: Optional[str] = None

    @property
    def computed_name(self) -> str:
        if self.name:
            return self.name
        elif self.table:
            return f"{self.__class__.__name__} on {self.table}"
        else:
            return self.__class__.__name__

# CAUTION: Das ist nur zur Demo wie Nutzer Checks erweitern können
# für interne Implementierung werden je Backend je Check separate Funtionen geschrieben
@dataclass(kw_only=True)
class BetweenCheck(SQLBasedCheck, TemplatedCheck):
    lower_bound: int
    upper_bound: int
    column: str
    table: str

    @property
    def compiled_query(self) -> str:
        query = f"""SELECT * 
        FROM {self.table}
        WHERE {self.column} BETWEEN {self.lower_bound} AND {self.upper_bound}"""
        return query
    
    @property
    def computed_name(self) -> str:
        return f"{self.__class__.__name__} on {self.table}({self.column}) between {self.lower_bound} AND {self.upper_bound}"

# CAUTION: Das ist nur zur Demo wie Nutzer Checks erweitern können
# für interne Implementierung werden je Backend je Check separate Funtionen geschrieben
@dataclass(kw_only=True)
class Uniqueness(SQLBasedCheck, TemplatedCheck):
    columns: Union[str, list[str]]

    @property
    def compiled_query(self) -> str:
        cols = [self.columns] if isinstance(self.columns, str) else self.columns
        cols_sql = ', '.join(cols)
        null_checks = ' OR '.join([f"{col} IS NULL" for col in cols])
        group_by = ', '.join(cols)

        query = f"""
        SELECT {cols_sql}, COUNT(*) as duplicate_count
        FROM {self.table}
        GROUP BY {group_by}
        HAVING COUNT(*) > 1
        """

        if null_checks:
            query = f"""
            SELECT *
            FROM ({query}) AS duplicates
            WHERE NOT ({null_checks})
            """
        return query.strip()

    @property
    def computed_name(self) -> str:
        cols = [self.columns] if isinstance(self.columns, str) else self.columns
        col_str = ', '.join(cols)
        return f"{self.__class__.__name__} on {self.table}({col_str})"



@dataclass(kw_only=True)
class TemplatedMultiCheck(BaseCheck):
    tables: str


@dataclass()
class CheckResult:
    check: BaseCheck
    ts_execution_start: datetime
    ts_execution_end: datetime
    df_result: Optional[pl.DataFrame] = None
    error_message: Optional[str] = None
    details: Optional[str] = None

    @property
    def status(self) -> CheckResultStatus:
        if self.error_message is not None:
            return CheckResultStatus.EXECUTION_ERROR

        if (self.df_result is not None) and (len(self.df_result) > 0):
            return CheckResultStatus.FAILED

        return CheckResultStatus.PASSED

    @property
    def execution_time(self) -> float:
        return (self.ts_execution_end - self.ts_execution_start).total_seconds()

    def __str__(self) -> str:
        details = (
            f"Found {len(self.df_result)} rows"
            if self.df_result is not None and len(self.df_result) > 0
            else "No rows found"
        )
        return f"{self.check.name}: {self.status.value} - {details} with these rows: {self.df_result}"

    @property
    def failed_rows(self) -> pl.DataFrame | None:
        return self.df_result  # or whatever the real attr is


@dataclass
class CheckResultReporting:
    check: BaseCheck
    check_result: CheckResult
    ts_execution_start: datetime
    ts_execution_end: datetime


# def duplicates_sql_check(columns: list[str]) -> SQLCheck:

#     custom_query =
#     return SQLCheck(query=custom_query)

# class SQLCheck(BaseCheck):
#     def __init__(self, *args, query: str, **kwargs):
#         super().__init__(*args, **kwargs)
#         self.query = query


@dataclass(kw_only=True)
class NotNull(TemplatedCheck):
    table: Union[str, Any]
    columns: list[str]

    @property
    def computed_name(self) -> str:
        source_name = self.table if isinstance(self.table, str) else "DataFrame"
        return self.name or f"{self.__class__.__name__} on {source_name}({', '.join(self.columns)})"


def check_sql(query: str, name: Optional[str]) -> SQLCheck:
    return SQLCheck(query=query, name=name)


def check_not_null(
    *,
    table: Optional[str] = None,
    df: Optional[Any] = None,
    columns: Union[str, list[str]],
    name: Optional[str] = None,
    severity: SeverityLevel = SeverityLevel.CRITICAL,
) -> NotNull:
    if (table is None and df is None) or (table and df):
        raise ValueError("Exactly one of 'table' or 'df' must be provided.")

    source = table or df
    if isinstance(columns, str):
        columns = [columns]

    return NotNull(table=source, columns=columns, name=name, severity=severity)


# class BaseCheck:
#     def __init__(
#         self, table: Optional[str] = None, name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL
#     ):
#         self._table = table
#         self._name = name
#         self.severity = severity

#     @property
#     def table(self) -> str:
#         return self._table or "df"

#     @property
#     def name(self) -> str:
#         if self._name:
#             return self._name
#         if self.table:
#             return f"{self.__class__.__name__} on {self.table}"
#         return self.__class__.__name__


# class SQLCheck(BaseCheck):
#     def __init__(self, query: str, name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL):
#         super().__init__(name=name, severity=severity)
#         self.query = query


# class NotNull(BaseCheck):
#     def __init__(
#         self,
#         columns: list[str],
#         table: Optional[str] = None,
#         name: Optional[str] = None,
#         severity: SeverityLevel = SeverityLevel.CRITICAL,
#     ):
#         super().__init__(table, name, severity)
#         if isinstance(columns, str):
#             columns = [columns]
#         self.columns = columns

#     @property
#     def name(self) -> str:
#         return self._name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


# class UniquenessCheck(BaseCheck):
#     def __init__(
#         self,
#         columns: Union[str, list[str]],
#         table: Optional[str] = None,
#         name: Optional[str] = None,
#         severity: SeverityLevel = SeverityLevel.CRITICAL,
#     ):
#         super().__init__(table=table, name=name, severity=severity)
#         if isinstance(columns, str):
#             columns = [columns]
#         self.columns = columns

#     @property
#     def name(self) -> str:
#         return self._name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


# class RangeCheck(BaseCheck):
#     def __init__(
#         self,
#         column: str,
#         min_val: float,
#         max_val: float,
#         table: Optional[str] = None,
#         name: Optional[str] = None,
#         severity: SeverityLevel = SeverityLevel.CRITICAL,
#     ):
#         super().__init__(table=table, name=name, severity=severity)
#         self.column = column
#         self.min_val = min_val
#         self.max_val = max_val

#     @property
#     def name(self) -> str:
#         return self._name or f"RangeCheck on {self.table}({self.column} between {self.min_val} and {self.max_val})"


# class IsInCheck(BaseCheck):
#     def __init__(
#         self,
#         column: str,
#         reference_table: str,
#         reference_column: str,
#         table: Optional[str] = None,
#         name: Optional[str] = None,
#         severity: SeverityLevel = SeverityLevel.CRITICAL,
#     ):
#         super().__init__(table=table, name=name, severity=severity)
#         self.column = column
#         self.reference_table = reference_table
#         self.reference_column = reference_column
