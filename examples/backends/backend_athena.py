"""
Athena Backend Example

Demonstrates how to perform data quality checks using the Athena backend.
Shows how to create sample table to use for a proof of concept.

The following assumes there is a table like this called "my_database"."my_table"
that can be accessed by your IAM Principal in the workgroup "primary"
    ┌─────┬────────┬─────┐
    │ id  ┆ name   ┆ age │
    │ --- ┆ ----   ┆ --- │
    │ int ┆ string ┆ int │
    ╞═════╪════════╪═════╡
    │ 1   ┆ Alice  ┆ 25  │
    │ 2   ┆ Bob    ┆ 30  │
    │ 3   ┆ NULL   ┆ 35  │
    └─────┴────────┴─────┘
You can create it via:
    CREATE DATABASE IF NOT EXISTS my_database;
    CREATE TABLE my_database.my_table
    WITH(table_type = 'ICEBERG',
        location = 's3://<your-bucket-name>/my_database/my_table/',
        is_external = false)
    AS
    SELECT * FROM VALUES
        (1, 'Alice', 25),
        (2, 'Bob', 30),
        (3, CAST(NULL AS VARCHAR), 35)
    AS t (id, name, age);
"""

import boto3
from dqdq.backends.athena_backend import AthenaBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck

# Create boto3 Session for your AWS account
# See `examples/demo_athena_session.py` for other ways of setting up a boto3.Session.
#
# You could also _not_ supply a session.
# In this case HyperDQ will attempt to use the default profile.
# You would typically do so when:
# - using AWS Glue, Lambda, EC2 etc.
# - using Environment variables for your credentials
session = boto3.Session(
    profile_name="iamadmin-prod-north"
)
athena_backend = AthenaBackend(
    session=session,
    database="my_database",
    workgroup="primary"
)

# Define checks
checks = [
    NotNull(column='name'),
    Unique(column='id'),
    SQLCheck(query="SELECT * FROM df WHERE age < 18"),
    SQLCheck(query="SELECT intentionally_wrong_column"),
]
# Validate DataFrame
results = validate(backend=athena_backend,
                   checks=checks)

# Check reporting.py for nicer looking reports
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("full"))
