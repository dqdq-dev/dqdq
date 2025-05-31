
# --------------------------
# Example usage (single DataFrame)
# --------------------------
import pandas as pd
from dqdq.functional.validate import validate
from dqdq.functional.checks import SQLCheck, NotNull

users_df = pd.DataFrame({"id": [1, 2, None]})
checks = [
    SQLCheck("SELECT * FROM default_df WHERE id IS NULL", name="Null ID Check"),
    NotNull(column="id")
]
results = validate(checks=checks, backend="pandas", dfs=users_df)
print(results)

# --------------------------
# Example usage (multiple DataFrames)
# --------------------------
from dqdq.functional.validate import validate
from dqdq.functional.checks import SQLCheck, NotNull

import polars as pl

dfs = {
    "users": pl.DataFrame({"id": [1, 2, None]}),
    "orders": pl.DataFrame({"amount": [100, 200]})
}
checks = [
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    NotNull(table="orders", column="amount")
]
results = validate(checks=checks, backend="polars", dfs=dfs)
print("polars result:")
print(results)



checks = [
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    NotNull(column="amount")
]
results = validate(checks=checks, backend="polars", dfs=pl.DataFrame({"id": [1, 2, None]}))
print("polars result:")
print(results)


# 
# Pyspark
# 
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
df = spark.createDataFrame([
    (1, "Alice"),
    (None, "Bob"),
    (3, None),
], ["id", "name"])

checks = [
    SQLCheck("SELECT * FROM default_df WHERE id IS NULL", name="Null ID Check"),
    NotNull(table="default_df", column="name")
]

results = validate(checks=checks, backend="pyspark", dfs=df, backend_options={
    "spark": spark
})
print("pyspark single DF result:")
print(results.results)

# --------------------------
# Example usage (Athena)
# --------------------------
import sys
sys.exit()

import boto3
from dqdq.functional.validate import validate
from dqdq.functional.checks import SQLCheck, NotNull

results = validate(
    checks=[
        SQLCheck("SELECT * FROM my_table", name="Null ID Check"),
        NotNull(table="my_table", column="user_id")
    ],
    backend="athena",
    backend_options={
        "session": boto3.Session(profile_name="iamadmin-prod-north", region_name="eu-north-1"),
        "database": "my_database",
    }
)
print(results.results)
