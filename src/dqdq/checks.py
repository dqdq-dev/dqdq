from enum import Enum
from typing import Optional, Any, List, Union
from dataclasses import dataclass, field
import polars as pl


class SeverityLevel(str, Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

class CheckResultStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    EXECUTION_ERROR = "EXECUTION_ERROR"

# TODO: da gehört viel mehr rein, siehe alte implementierung
@dataclass()
class CheckResult:
    failed_rows: pl.DataFrame

@dataclass()
class BaseCheck:
    name: Optional[str] = None
    severity: SeverityLevel = SeverityLevel.CRITICAL

    @property
    def computed_name(self) -> str:
        return self.name or self.__class__.__name__
    
@dataclass(kw_only=True)
class SQLCheck(BaseCheck):
    query: str

@dataclass(kw_only=True)
class TemplatedCheck(BaseCheck):
    table: Optional[str] = None

@dataclass(kw_only=True)
class TemplatedMultiCheck(BaseCheck):
    tables: str



# def duplicates_sql_check(columns: list[str]) -> SQLCheck:

#     custom_query = 
#     return SQLCheck(query=custom_query)

# class SQLCheck(BaseCheck):
#     def __init__(self, *args, query: str, **kwargs):
#         super().__init__(*args, **kwargs)
#         self.query = query

@dataclass(kw_only=True)
class NotNull(TemplatedCheck):
    source: Union[str, Any]
    columns: List[str]

    @property
    def computed_name(self) -> str:
        source_name = self.source if isinstance(self.source, str) else "DataFrame"
        return self.name or f"{self.__class__.__name__} on {source_name}({', '.join(self.columns)})"

def check_sql(query: str, name: Optional[str]):
    return SQLCheck(query=query, name=name)

def check_not_null(
    *,
    table: Optional[str] = None,
    df: Optional[Any] = None,
    columns: Union[str, List[str]],
    name: Optional[str] = None,
    severity: SeverityLevel = SeverityLevel.CRITICAL,
) -> NotNull:
    if (table is None and df is None) or (table and df):
        raise ValueError("Exactly one of 'table' or 'df' must be provided.")

    source = table or df
    if isinstance(columns, str):
        columns = [columns]

    return NotNull(source=source, columns=columns, name=name, severity=severity)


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
