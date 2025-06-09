"""
Athena Backend Example

Demonstrates how to create an Athena DataFrame and perform
data quality checks using the Athena backend.

# For AWS Glue and AWS Lambda users, instead see:
# backend_athena_in_aws_runtime.py
"""

import boto3
from dqdq.backends.athena_backend import AthenaBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck

# Create boto3 Session for your AWS account
# In actual use follow best practices regarding securely handling credentials
# See `demo_athena_session.py` for other ways to setup a boto3 Session
session = boto3.Session(
    region_name='eu-central-1',
    aws_access_key_id='YOUR_ACCESS_KEY',
    aws_secret_access_key='YOUR_SECRET_KEY'
)

# You could also not supply a session.
# In this case HyperDQ will attempt to use the default session.
athena_backend = AthenaBackend(
    session=session,
    database="my_database",
    workgroup="primary"
)

# Define checks
# Assumes there is a table called "my_database"."my_table"
# that can be accessed by your IAM Principal in the workgroup "primary"
checks = [
    NotNull(column='name', table="my_table"),
    Unique(column='id', table="my_table"),
    SQLCheck(query="""SELECT *
                    FROM my_table
                    WHERE id > 100""",
                name="ID higher than expected"),
    SQLCheck(query="SELECT intentional syntax error"),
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
