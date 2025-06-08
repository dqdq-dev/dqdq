# DQDQ Examples

This directory contains modular examples demonstrating various features of the Data Quality and Validation library.

## Example Files

1. `basic_single_df_checks.py`: 
   - Demonstrates basic data quality checks on a single DataFrame
   - Shows Not Null and Custom SQL checks
   - Uses Polars backend as default

2. `multi_df_integrity_checks.py`:
   - Illustrates data quality checks across multiple DataFrames
   - Shows custom SQL integrity checks
   - Validates foreign key relationships

3. `reporting_variations.py`:
   - Demonstrates different reporting formats
   - Generates console, HTML, and JSON reports
   - Shows multiple check types and reporting options

4. `severity_levels_custom_flow.py`:
   - Showcases severity levels in data quality checks
   - Demonstrates custom data processing workflow based on check results
   - Implements decision logic for handling data quality issues

5. `backend_pyspark.py`:
   - Shows how to create a Spark session
   - Demonstrates DataFrame creation and quality checks
   - Illustrates PySpark-specific data validation

6. `backend_athena.py`:
   - Demonstrates Athena table creation
   - Shows AWS session and client configuration
   - Illustrates Athena-specific data quality checks

7. `backend_polars.py`:
   - Demonstrates Polars DataFrame creation
   - Shows various data quality checks using Polars backend
   - Includes Not Null, Unique, Range, and SQL checks

8. `backend_pandas.py`:
   - Illustrates Pandas DataFrame creation
   - Demonstrates data quality checks with Pandas backend
   - Shows different types of validation checks

## Running Examples

To run these examples, ensure you have the DQDQ library installed and all dependencies are met. 

```bash
# Navigate to the project root
cd /path/to/project

# Run an example
python -m dqdq_examples.basic_single_df_checks
```

## Backend-Specific Requirements

- **PySpark**: Requires Apache Spark and PySpark installation
- **Athena**: Requires AWS credentials and boto3 library
- **Polars**: Requires Polars library
- **Pandas**: Requires Pandas library
- **Other Backends**: Check specific backend documentation for setup

## Key Concepts Demonstrated

- Backend-agnostic data quality checks
- Multiple check types (Not Null, Unique, Range, SQL)
- Severity level integration
- Custom data processing workflows
- Flexible reporting options
- Backend-specific session and connection management

## Best Practices

- Always validate data before processing
- Use severity levels to prioritize data quality issues
- Implement custom handling for different types of data quality problems
- Utilize multiple reporting formats for different stakeholders
- Manage backend-specific configurations securely
