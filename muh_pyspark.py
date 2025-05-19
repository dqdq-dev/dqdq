import polars as pl
from pyspark.sql import SparkSession

from dqdq import *

# Initialize Spark session
spark = SparkSession.builder.appName("DataQuality").getOrCreate()

# Convert Polars DataFrames to PySpark DataFrames
df_users_pl = pl.DataFrame({"id": [1, 2, 2], "amount": [100, 200, -50]})
df_orders_pl = pl.DataFrame({"order_id": [1, 2, 4], "amount": [100, 200, -50]})
df_users = spark.createDataFrame(df_users_pl.to_pandas())
df_orders = spark.createDataFrame(df_orders_pl.to_pandas())

checks = [
    UniquenessCheck(columns="id", table="df"),
    SQLCheck(name="mein SQL", query="select * from df where amount between 100 and 200"),
    GreaterThanCheck(column="amount", threshold=0, name="Positive amount", table="df"),
]

print("--validator 1")
validator = Validator(backend=PySparkBackend(spark=spark),
                      checks=checks,
                      df=df_users)
#validator.on_data(dfs={"df": df_users})
#validator.on_data(df=df_users)
# validator.on_data(df = df_users, dfs={"df": df_users})


# validator.add_checks(checks)
# validator.add_check(UniquenessCheck(columns="id", table="df"))
# validator.add_check(SQLCheck(name="mein SQL", query="select * from df where amount between 100 and 200"))
# validator.add_check(GreaterThanCheck(column="amount", threshold=0, name="Positive amount", table="df"))
results = validator.run()
print(results)

print("--validator2")
checks2 = [
    UniquenessCheck(columns="id", table="users"),
    UniquenessCheck(columns="order_id", table="orders"),
    UniquenessCheck(columns="order_id", table="orders", name="unique2"),
    GreaterThanCheck(column="amount", threshold=0, name="positive", table="users"),
    SQLCheck(name="mein SQL", query="select * from users where id == 2"),
]
validator2 = Validator(backend=PySparkBackend(spark=spark),
                       dfs={"users": df_users, "orders": df_orders},
                       checks=checks2)
# validator2.add_check(UniquenessCheck(columns="id", table="users"))
# validator2.add_check(UniquenessCheck(columns="order_id", table="orders"))
# validator2.add_check(UniquenessCheck(columns="order_id", table="orders", name="unique2"))
# validator2.add_check(GreaterThanCheck(column="amount", threshold=0, name="positive", table="users"))
# validator2.add_check(SQLCheck(name="mein SQL", query="select * from users where id == 2"))
# print("BEFORE RESETTING")
# validator2.on_data(dfs={"users": df_users})
# print("AFTER RESETTING")
results2 = validator2.run()
print(results2)


print("--validator3")
validator3 = Validator(backend=PySparkBackend(spark=spark), checks=checks, dfs={"df": df_users})
# validator3.on_data(df=df_users)
results3 = validator3.run()
print(results3)
