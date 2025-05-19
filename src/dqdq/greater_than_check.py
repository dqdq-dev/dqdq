from .checks import SQLCheck


class GreaterThanCheck(SQLCheck):
    def __init__(self, table: str, column: str, threshold: float, name: str):
        super().__init__(query=f"SELECT * FROM {table} WHERE {column} <= {threshold}", name=name)
        self.column = column
        self.threshold = threshold
