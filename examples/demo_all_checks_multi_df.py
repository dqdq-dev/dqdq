"""
All Checks Example

This script shows how to use each predefined check at least once.

Like other guides this uses Polars for demonstration, but the checks
are defined the same way using all other backends.
"""

from dqdq.checks import NotNull, NotNullAnd, NotNullOr, Unique, UniqueAll, UniqueAllExcept, SQLCheck
from dqdq.validate import validate
from dqdq.backends.polars_backend import PolarsBackend
import polars as pl

df = pl.DataFrame({
    'id': [1, 2, 3],
    'name': ['Alice', 'Bob', None],
    'age': [25, 30, 35],
})

checks = [
    NotNull(column="id"),
    NotNullAnd(columns=["id", "name"]),
    NotNullOr(columns=["id", "name"]),
    Unique(columns=["id", "name"]),
    UniqueAll(),
    UniqueAllExcept(exclude_columns=["age"]),
    SQLCheck("SELECT * FROM df WHERE age < 18",
             name="Age too low",
             severity="warning"),
]

results = validate(df=df,
                   checks=checks,
                   backend=PolarsBackend())

# For formatting results see:
# - reporting_html_report.py
# - reporting_terminal.py
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("full"))
