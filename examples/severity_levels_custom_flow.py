"""
Severity Levels and Custom Data Flow Example

This example demonstrates how to use severity levels in data quality checks
and integrate them into a custom data processing workflow.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.checks import NotNullCheck, RangeCheck
from dqdq.check_result import CheckResult

def process_data_with_quality_checks(df):
    """
    Custom data processing function that integrates data quality checks
    with different severity levels.
    """
    # Initialize the backend
    backend = PolarsBackend()

    # Define checks with different severity levels
    checks = [
        # High severity: Null values in critical columns
        NotNullCheck(column='id', severity='high'),
        
        # Medium severity: Age range validation
        RangeCheck(column='age', min_value=18, max_value=65, severity='medium')
    ]

    # Perform checks and collect results
    results = [backend.validate(df, check) for check in checks]

    # Custom data flow based on check results
    def handle_data_quality(df, results):
        # Aggregate results by severity
        severity_summary = {
            'high': any(result.status == 'failed' and result.severity == 'high' for result in results),
            'medium': any(result.status == 'failed' and result.severity == 'medium' for result in results)
        }

        # Decision logic based on severity
        if severity_summary['high']:
            print("High severity issues detected. Stopping data processing.")
            return None
        
        if severity_summary['medium']:
            print("Medium severity issues detected. Proceeding with caution.")
            # Optional: Log or alert about medium severity issues
        
        # If no critical issues, proceed with data processing
        return df.filter(pl.col('age').is_between(18, 65))

    # Process data based on quality checks
    processed_df = handle_data_quality(df, results)
    
    return processed_df, results

def main():
    # Create a sample DataFrame with some data quality issues
    df = pl.DataFrame({
        'id': [1, None, 3, 4, 5],
        'name': ['Alice', 'Bob', 'Charlie', 'David', 'Eve'],
        'age': [25, 17, 70, 40, 45]
    })

    # Process data with quality checks
    processed_df, check_results = process_data_with_quality_checks(df)

    # Print check results
    print("\nData Quality Check Results:")
    for result in check_results:
        print(result)

    # Print processed DataFrame (if not None)
    if processed_df is not None:
        print("\nProcessed DataFrame:")
        print(processed_df)

if __name__ == '__main__':
    main()
