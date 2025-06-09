"""
Polars Backend Example

Demonstrates how to create a Polars DataFrame and perform 
data quality checks using the Polars backend.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck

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

# Check examples/report_terminal.py for nicer looking reports
# Check examples/report_html.py for a much nicer looking report
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("full"))
