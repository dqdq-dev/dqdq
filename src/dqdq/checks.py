from enum import Enum
from typing import List, Optional, Union


class SeverityLevel(Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class BaseCheck:
    def __init__(
        self, table: Optional[str] = None, name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL
    ):
        self.table = table
        self.name = name
        self.severity = severity

    def get_name(self) -> str:
        return self.name or self.__class__.__name__

    def get_table(self) -> str:
        return self.table


class UniquenessCheck(BaseCheck):
    def __init__(self, columns: Union[str, List[str]], table: Optional[str] = None, name: Optional[str] = None):
        super().__init__(table=table, name=name)
        if isinstance(columns, str):
            columns = [columns]
        self.columns = columns


class RangeCheck(BaseCheck):
    def __init__(
        self, column: str, min_val: float, max_val: float, table: Optional[str] = None, name: Optional[str] = None
    ):
        super().__init__(table=table, name=name)
        self.column = column
        self.min_val = min_val
        self.max_val = max_val


class SQLCheck(BaseCheck):
    def __init__(self, query: str, name: str):
        super().__init__(name=name)
        self.query = query

    def get_table(self) -> str:
        return None


class IsInCheck(BaseCheck):
    def __init__(
        self,
        column: str,
        reference_table: str,
        reference_column: str,
        table: Optional[str] = None,
        name: Optional[str] = None,
    ):
        super().__init__(table=table, name=name)
        self.column = column
        self.reference_table = reference_table
        self.reference_column = reference_column
