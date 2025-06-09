"""
Multi-DataFrame Integrity Checks Example

Demonstrates how to define and run SQL-based data quality checks
across multiple Polars DataFrames using the Polars backend.
The same can be done with all other backends.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
from dqdq.checks import SQLCheck

# Define example data
df_customers = pl.DataFrame({
    'customer_id': [1, 2, 3],
    'name': ['Alice', 'Bob', 'Charlie']
})

df_orders = pl.DataFrame({
    'order_id': [101, 102, 103, 104],
    'customer_id': [1, 2, 3, 4],  # note: customer_id=4 doesn't exist
    'amount': [100, 200, 300, 400]
})

# Define checks
checks = [
    SQLCheck(
        name="Orders by invalid customer_id",
        query="""
        SELECT o.order_id, o.customer_id
        FROM
            orders AS o
        LEFT JOIN
                customers AS c
            ON o.customer_id =  c.customer_id
        WHERE
            c.customer_id IS NULL
        """
    )
]

# Validate DataFrames
results = validate(
    backend=PolarsBackend(),
    checks=checks,
    dfs={'customers': df_customers, 'orders': df_orders}
)

# Check examples/report_terminal.py for nicer looking reports
# Check examples/report_html.py for a much nicer looking report
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("full"))
