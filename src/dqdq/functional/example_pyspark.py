from dqdq.functional.checks import NotNull, SQLCheck, Unique, UniqueAll, UniqueAllExcept, NotNullAnd, NotNullOr
from dqdq.functional.validate import validate
from dqdq.functional.reporting import generate_html_report
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

df_users = spark.createDataFrame(
        [
            (1, "Alice"),
            (None, "Bob"),
            (3, None), 
        ],
        ["id", "name"],
    )

df_orders = spark.createDataFrame(
        [
            (100, 1),
            (200, None),    
            (300, 3),
            (300, 3),
        ],
        ["amount", "id"],
    )

dfs = {
    "users": df_users,
    "orders": df_orders,
}

checks = [
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check2", severity="warning"),
    SQLCheck("SELECTdgdfg * FROM users WHERE id IS NULL", name="some syntax error check", severity="warning"),
    NotNull(column="amount", table="orders"),
    NotNull(table="orders", column="amount"),
    Unique(table="orders", columns=["amount", "id"]),
    UniqueAll(table="orders"),
    UniqueAllExcept(table="orders", exclude_columns=["amount"]),
    NotNullAnd(table="orders", columns=["amount", "id"]),
    NotNullOr(table="orders", columns=["amount", "id"]),
]

results = validate(checks=checks, backend="pyspark", dfs=dfs, backend_options={"spark": spark})
print("pyspark single DF result:")
print(results)
results.print_custom_report()

file_name = "pyspark_report.html"
report = generate_html_report(results)
with open(file_name, "w") as f:
    f.write(report)
spark.stop()


spark2 = SparkSession.builder.getOrCreate()
df_orders = spark2.createDataFrame(
        [
            (100, 1),
            (200, None),    
            (300, 3),
            (300, 3),
        ],
        ["amount", "id"],
    )

checks = [
    NotNull(column="amount"),
    NotNull(column="amount"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check2", severity="warning"),
    SQLCheck("SELECTdgdfg * FROM users WHERE id IS NULL", name="some syntax error check", severity="warning"),
    NotNull(column="amount"),
    NotNull(column="amount"),
    Unique(columns=["amount", "id"]),
    UniqueAll(),
    UniqueAllExcept( exclude_columns=["amount"]),
    NotNullAnd(columns=["amount", "id"]),
    NotNullOr( columns=["amount", "id"]),
]

results = validate(checks=checks, backend="pyspark", df=df_orders, backend_options={"spark": spark2})
print("pyspark single DF result:")
print(results)
results.print_custom_report()

file_name = "pyspark_report.html"
report = generate_html_report(results)
with open(file_name, "w") as f:
    f.write(report)
spark2.stop()