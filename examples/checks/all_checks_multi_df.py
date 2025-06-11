"""
All Checks Example

This script shows how to use each predefined check at least once,
in a multi-dataset setting.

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

# Clean DataFrame
df_users = pl.DataFrame({
    "id": [1, 2, 3],
    "name": ["Alice", "Bob", "Charlie"],
    "age": [25, 30, 35],
    "status": ["active", "inactive", "archived"],
    "email": ["a@example.com", "b@example.com", "c@example.com"],
})

# DataFrame with issues
df_issues = pl.DataFrame({
    "id": [1, 1, 3],  # duplicate id
    "name": ["Alice", None, None],  # nulls
    "age": [25, 12, 200],  # out of range
    "status": ["active", "unknown", "archived"],  # invalid value
    "email": ["a@example.com", "a@example.com", "c@example.com"],  # duplicate email
})

# DataFrame for cross-table example (e.g. SQLCheck across multiple tables)
df_login_counts = pl.DataFrame({
    "user_id": [1, 2, 3],
    "login_count": [10, 5, 2],
})

# Checks tied to specific tables
checks = [
    NotNull(column="name", table="issue"),
    NotNullAnd(columns=["name", "email"], table="issue"),
    NotNullOr(columns=["name", "email"], table="issue"),
    Unique(column="id", table="issue"),
    Unique(columns=["email", "id"], table="issue"),
    UniqueAll(table="issue"),
    UniqueAllExcept(exclude_columns=["name"], table="issue"),
    IsIn(column="status", allowed_values=["active", "inactive", "archived"], table="issue"),
    IsBetween(column="age", lower_bound=18, upper_bound=100, table="issue"),
    SQLCheck(query="SELECT * FROM issue WHERE age > 150", name="High age in issue"),
    SQLCheck(query="""SELECT DISTINCT issue.id
                    FROM issue
                    WHERE id NOT IN (SELECT user_id FROM login_count)""",
                    name="Missing match with login_count.user_id"),
]

# Run validation across multiple DataFrames
results = validate(
    backend=PolarsBackend(),
    checks=checks,
    dfs={
        "user": df_users,
        "issue": df_issues,
        "login_count": df_login_counts,
    },
)

# Output
print(results)
results.print_report("full")
