import boto3

# Initialize Athena client
athena = boto3.client('athena', region_name="eu-central-1")

# Create database first
create_db_sql = "CREATE DATABASE IF NOT EXISTS my_database"

response1 = athena.start_query_execution(
    QueryString=create_db_sql,
    ResultConfiguration={
        'OutputLocation': 's3://dmnkprod-athena-results/'  # Replace with your S3 bucket
    }
)

print(f"Database creation started: {response1['QueryExecutionId']}")

# SQL to create table with sample data
create_table_sql = """
CREATE TABLE my_database.my_table AS
SELECT * FROM VALUES 
    (1, 'Alice', 25),
    (2, 'Bob', 30),
    (3, NULL, 35)
AS t (id, name, age)
"""

# Execute table creation query
response2 = athena.start_query_execution(
    QueryString=create_table_sql,
    ResultConfiguration={
        'OutputLocation': 's3://dmnkprod-athena-results/'  # Replace with your S3 bucket
    }
)

print(f"Table creation started: {response2['QueryExecutionId']}")