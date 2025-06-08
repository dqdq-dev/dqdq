"""
Athena Backend Example

Demonstrates how to create an Athena DataFrame and perform 
data quality checks using the Athena backend.
"""

import boto3
from dqdq.backends.athena_backend import AthenaBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck

def main():

    # When working outside of AWS you would need to specify a boto3.Session
    # On AWS Glue and AWS Lambda, HyperDQ will infer the default session,
    # so you don't need to specify one when creating an AthenaBackend()
    athena_backend = AthenaBackend(
        database="my_database",
        workgroup="primary"
    )

    # Define checks
    checks = [
        NotNull(column='name'),
        Unique(column='id'),
        # Assumes there is a table called "my_database"."my_table"
        # and it is accesible by your IAM role in the workgroup "primary"
        SQLCheck(query="""SELECT * 
                        FROM my_table 
                        WHERE id > 100""",
                 name="ID higher than expected"),
        SQLCheck(query="SELECT intentional syntax error"),
    ]

    # Validate DataFrame
    results = validate(backend=athena_backend,
                       checks=checks)
    
    # Check examples/reporting.py for nicer looking reports
    print(results)
    print(results.report())
    print(results.report("full"))

if __name__ == '__main__':
    main()
