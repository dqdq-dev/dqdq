from typing import Optional

from .checks import SQLCheck


class GreaterThanCheck(SQLCheck):
    def __init__(self, table: str, column: str, threshold: float, name: Optional[str] = None):
        super().__init__(query=f"SELECT * FROM {table} WHERE {column} <= {threshold}", name=name)
        self.column = column
        self.threshold = threshold

    @property
    def name(self) -> str:
        return f"GreaterThanCheck on {self.table}({self.column}) >= {self.threshold}"
