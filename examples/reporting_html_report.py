"""
Polars Backend Example

Demonstrates how to create a Polars DataFrame and perform
data quality checks using the Polars backend.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck
from dqdq.reporting import generate_html_report

# Define example data
df = pl.DataFrame({
    'id': [1, 2, 3],
    'name': ['Alice', 'Bob', None],
    'age': [25, 30, 35],
})

# Define checks
checks = [
    NotNull(column='name'),
    Unique(column='id'),
    SQLCheck(query="SELECT * FROM df WHERE age < 18"),
    SQLCheck(query="SELECT intentionally_wrong_column"),
]

# Validate DataFrame
results = validate(backend=PolarsBackend(),
                   checks=checks,
                   df=df)

# -----------------------------------------------------
# Up to here this was equivalent to `backend_polars.py`
# -----------------------------------------------------

# Write HTML report
report = generate_html_report(results, max_rows=100)
with open("polars_results.html", "w") as f:
    f.write(report)
