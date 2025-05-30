from typing import Any, Optional

import numpy as np
import polars as pl

from src.dqdq import PolarsBackend, SeverityLevel, SQLCheck, UniquenessCheck, Validator


def my_unique_check(
    column: str, table: str = "df", name: Optional[str] = None, severity: SeverityLevel = SeverityLevel.CRITICAL
) -> SQLCheck:
    query = f"""
    SELECT {column}, COUNT(*) AS cnt
    FROM {table}
    GROUP BY {column}
    HAVING COUNT(*) > 1
    """

    if not name:
        name = "checking uniqueness"

    return SQLCheck(query=query, name=name, severity=severity)


# def uniqueness_check(table: str, column: str, name: str = None, severity: Severity = Severity.HIGH) -> SqlCheck:
#     sql = f"""
#     SELECT {column}, COUNT(*) AS cnt
#     FROM {table}
#     GROUP BY {column}
#     HAVING COUNT(*) > 1
#     """
#     return SqlCheck(sql=sql, name=name or f"uniqueness_{column}", severity=severity)


class GreaterThanCheck(SQLCheck):
    def __init__(self, column: str, threshold: float, **kwargs: Any) -> None:
        table = kwargs.get("table", "df")
        query = f"SELECT * FROM {table} WHERE {column} <= {threshold}"
        super().__init__(query=query, **kwargs)
        self.column = column
        self.threshold = threshold

    def _format_name(self) -> str:
        return f"{self.__class__.__name__} on {self.table}({self.column} > {self.threshold})"


def test_simple() -> None:
    df_users = pl.DataFrame({"id": [1, 2, 2], "amount": [100, 200, -50]})
    # df_orders = pl.DataFrame({"order_id": [1, 2, 4], "amount": [100, 200, -50]})

    np.random.seed(42)

    # 10 rows of random data for 200 columns
    random_data = {f"col_{i}": np.random.randn(100) for i in range(200)}

    # Add original id and amount columns (explicit values)
    random_data["id"] = np.array([1, 2, 2, 3, 4, 5, 6, 7, 8, 9] * 10, dtype=np.float64)
    random_data["amount"] = np.array([100, 200, -50, 0, 42, 130, 70, 5, 300, -20] * 10, dtype=np.float64)

    df_users = pl.DataFrame(random_data)

    checks = [
        UniquenessCheck(columns="id", table="df"),
        GreaterThanCheck(column="amount", threshold=150, severity=SeverityLevel.WARNING),
        SQLCheck(query="select id, amount from df where amount > 1000", name="amount zu hoch"),
        GreaterThanCheck(column="amount", threshold=150),
        my_unique_check(column="id", table="df"),
    ]

    validator = Validator(backend=PolarsBackend(), checks=checks, df=df_users)
    result = validator.run()
    print("Result is:")
    print(result)

    report = result.to_html_report(max_rows=100)
    with open("polars_unique.html", "w") as f:
        f.write(report)
