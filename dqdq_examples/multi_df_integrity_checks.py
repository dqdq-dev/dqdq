"""
Multi-DataFrame Integrity Checks Example

This example demonstrates data quality checks across multiple DataFrames 
using custom SQL integrity checks with the Polars backend.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.checks import SQLCheck

def main():
    # Create sample DataFrames
    customers_df = pl.DataFrame({
        'customer_id': [1, 2, 3, 4, 5],
        'name': ['Alice', 'Bob', 'Charlie', 'David', 'Eve']
    })

    orders_df = pl.DataFrame({
        'order_id': [101, 102, 103, 104, 105],
        'customer_id': [1, 2, 3, 6, 5],  # Note: customer_id 6 doesn't exist
        'amount': [100, 200, 300, 400, 500]
    })

    # Initialize the backend
    backend = PolarsBackend()

    # Custom SQL Integrity Check: Validate foreign key relationship
    integrity_check = SQLCheck(
        query="""
        SELECT o.order_id, o.customer_id 
        FROM orders_df o 
        LEFT JOIN customers_df c ON o.customer_id = c.customer_id 
        WHERE c.customer_id IS NULL
        """
    )
    
    # Validate the integrity check across both DataFrames
    integrity_result = backend.validate(
        {'customers_df': customers_df, 'orders_df': orders_df}, 
        integrity_check
    )
    
    print("Multi-DataFrame Integrity Check Results:")
    print(integrity_result)

if __name__ == '__main__':
    main()
