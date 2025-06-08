"""
Basic Single DataFrame Quality Checks Example

This example demonstrates basic data quality checks on a single DataFrame 
using the Polars backend with standard checks and custom SQL.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.checks import NotNullCheck, SQLCheck

def main():
    # Create a sample DataFrame
    df = pl.DataFrame({
        'id': [1, 2, 3, 4, 5],
        'name': ['Alice', 'Bob', None, 'David', 'Eve'],
        'age': [25, 30, 35, None, 40]
    })

    # Initialize the backend
    backend = PolarsBackend()

    # Perform Not Null Check on 'name' column
    not_null_check = NotNullCheck(column='name')
    not_null_result = backend.validate(df, not_null_check)
    print("Not Null Check Results:")
    print(not_null_result)

    # Custom SQL Check (e.g., checking age is positive)
    sql_check = SQLCheck(
        query="SELECT * FROM df WHERE age <= 0 OR age IS NULL"
    )
    sql_result = backend.validate(df, sql_check)
    print("\nCustom SQL Check Results:")
    print(sql_result)

if __name__ == '__main__':
    main()
