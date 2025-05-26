from enum import Enum
from typing import List, Optional, Union


class SeverityLevel(Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

class BaseCheck:
    def __init__(
        self, table: Optional[str] = None, name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL
    ):
        self._table = table
        self._name = name
        self.severity = severity

    @property
    def table(self) -> str:
        return self._table or "df"

    @property
    def name(self) -> str:
        if self._name:
            return self._name
        if self.table:
            return f"{self.__class__.__name__} on {self.table}"
        return self.__class__.__name__

class NotNull(BaseCheck):
    def __init__(self,
                 columns: list[str],
                 table: Optional[str] = None,
                 name: Optional[str] = None,
                 severity: Optional[SeverityLevel] = SeverityLevel.CRITICAL):
        super().__init__(table, name, severity)
        if isinstance(columns, str):
            columns = [columns]
        self.columns = columns

    @property
    def name(self) -> str:
        return self._name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


class UniquenessCheck(BaseCheck):
    def __init__(self, columns: Union[str, List[str]], table: Optional[str] = None, name: Optional[str] = None, 
                 severity: Optional[SeverityLevel] = SeverityLevel.CRITICAL):
        super().__init__(table=table, name=name, severity=severity)
        if isinstance(columns, str):
            columns = [columns]
        self.columns = columns

    @property
    def name(self) -> str:
        return self._name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"

class RangeCheck(BaseCheck):
    def __init__(
        self, column: str, min_val: float, max_val: float, table: Optional[str] = None, name: Optional[str] = None,
                 severity: Optional[SeverityLevel] = SeverityLevel.CRITICAL
    ):
        super().__init__(table=table, name=name, severity=severity)
        self.column = column
        self.min_val = min_val
        self.max_val = max_val

    @property
    def name(self) -> str:
        return self._name or f"RangeCheck on {self.table}({self.column} between {self.min_val} and {self.max_val})"


class SQLCheck(BaseCheck):
    def __init__(self, query: str, name: Optional[str] = None, severity: Optional[SeverityLevel] = SeverityLevel.CRITICAL):
        super().__init__(name=name, severity=severity)
        self.query = query


class IsInCheck(BaseCheck):
    def __init__(
        self,
        column: str,
        reference_table: str,
        reference_column: str,
        table: Optional[str] = None,
        name: Optional[str] = None,
        severity: Optional[SeverityLevel] = SeverityLevel.CRITICAL
    ):
        super().__init__(table=table, name=name, severity=severity)
        self.column = column
        self.reference_table = reference_table
        self.reference_column = reference_column
