"""
Pandas Backend Example

Demonstrates how to create a Pandas DataFrame and perform 
data quality checks using the Pandas backend.
"""

import pandas as pd
from dqdq.backends.pandas_backend import PandasBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck

# Define example data
df = pd.DataFrame({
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
results = validate(backend=PandasBackend(),
                   checks=checks,
                   df=df)

# Check examples/report_terminal.py for more reporting options
# Check examples/report_html.py for an even nicer looking report
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("failues"))
print("\n\n")
print(results.report("full"))
print("\n\n")
print(results.report("full"))
