import sqlparse
from typing import Optional, Union
from enum import Enum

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
    def __init__(self, table: str = "df_default", name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL):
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
    def __init__(self, column: str, table: str = "df_default", name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL):
        super().__init__(table, name, severity)
        self.column = column

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({self.column})"


class NotNullAnd(TemplatedCheck):
    def __init__(self, columns: list[str], table: str = "df_default", name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL):
        super().__init__(table, name, severity)
        self.columns = columns

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"


class NotNullOr(TemplatedCheck):
    def __init__(self, columns: list[str], table: str = "df_default", name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL):
        super().__init__(table, name, severity)
        self.columns = columns

    @property
    def computed_name(self) -> str:
        return self.name or f"{self.__class__.__name__} on {self.table}({', '.join(self.columns)})"
