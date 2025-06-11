"""
All Checks Example

This script shows how to use each predefined check at least once,
in a single-dataset setting.

Like other guides this uses Polars for demonstration, but the checks
are defined the same way using all other backends.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
from dqdq.checks import (
    NotNull, Unique, UniqueAll, UniqueAllExcept,
    SQLCheck, NotNullAnd, NotNullOr,
    IsIn, IsBetween
)

# Sample DataFrame
df = pl.DataFrame({
    "id": [1, 2, 3],
    "name": ["Alice", "Bob", None],
    "age": [25, 30, 35],
    "status": ["active", "inactive", "archived"],
    "email": ["a@example.com", "b@example.com", "c@example.com"],
})

# DataFrame with some issues
df_with_issues = pl.DataFrame({
    "id": [1, 1, 3],  # duplicate id
    "name": ["Alice", None, None],  # nulls
    "age": [25, 12, 200],  # out of range
    "status": ["active", "unknown", "archived"],  # one invalid value
    "email": ["a@example.com", "a@example.com", "c@example.com"],  # duplicate
})

# Define checks
checks = [
    NotNull(column="name"),
    NotNullAnd(columns=["name", "email"]),
    NotNullOr(columns=["name", "email"]),
    Unique(column="id"),
    Unique(columns=["email", "id"]),
    UniqueAll(),
    UniqueAllExcept(exclude_columns=["name"]),
    IsIn(column="status", allowed_values=["active", "inactive", "archived"]),
    IsBetween(column="age", lower_bound=18, upper_bound=100),
    SQLCheck(query="SELECT * FROM df WHERE age > 150"),
]

# Run validation
results = validate(
    backend=PolarsBackend(),
    checks=checks,
    df=df_with_issues,
)

# Print reports
print(results)
results.print_report("full")
