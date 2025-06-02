import pandas as pd
from dqdq.functional.checks import (
    NotNull, SQLCheck, Unique, UniqueAll, UniqueAllExcept, NotNullAnd, NotNullOr
)
from dqdq.functional.validate import validate
from dqdq.functional.reporting import generate_html_report

# Sample DataFrames
df_users = pd.DataFrame({
    "id": [1, None, 3],
    "name": ["Alice", "Bob", None],
})

df_orders = pd.DataFrame({
    "amount": [100, 200, 300, 300],
    "id": [1, None, 3, 3],
})

# Multi-table validation
dfs = {
    "users": df_users,
    "orders": df_orders,
}

checks = [
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check2", severity="warning"),
    SQLCheck("SELECTdgdfg * FROM users WHERE id IS NULL", name="some syntax error check", severity="warning"),
    NotNull(column="amount", table="orders"),
    NotNull(table="orders", column="amount"),
    Unique(table="orders", columns=["amount", "id"]),
    UniqueAll(table="orders"),
    UniqueAllExcept(table="orders", exclude_columns=["amount"]),
    NotNullAnd(table="orders", columns=["amount", "id"]),
    NotNullOr(table="orders", columns=["amount", "id"]),
]

results = validate(checks=checks, backend="pandas", dfs=dfs)
print("pandas multi DF result:")
print(results)
results.print_custom_report()

report = generate_html_report(results)
with open("pandas_report_multi.html", "w") as f:
    f.write(report)

# Single dataframe validation
checks = [
    NotNull(column="amount"),
    NotNull(column="amount"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check2", severity="warning"),
    SQLCheck("SELECTdgdfg * FROM users WHERE id IS NULL", name="some syntax error check", severity="warning"),
    NotNull(column="amount"),
    NotNull(column="amount"),
    Unique(columns=["amount", "id"]),
    UniqueAll(),
    UniqueAllExcept(exclude_columns=["amount"]),
    NotNullAnd(columns=["amount", "id"]),
    NotNullOr(columns=["amount", "id"]),
]

results = validate(checks=checks, backend="pandas", df=df_orders)
print("pandas single DF result:")
print(results)
results.print_custom_report()

report = generate_html_report(results)
with open("pandas_report_single.html", "w") as f:
    f.write(report)
