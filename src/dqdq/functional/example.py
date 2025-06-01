# --------------------------
# Example usage (single DataFrame)
# --------------------------
import boto3

# users_df = pd.DataFrame({"id": [1, 2, None]})
# checks = [
#     SQLCheck("SELECT * FROM df_default WHERE id IS NULL", name="Null ID Check"),
#     NotNull(column="id")
# ]
# results = validate(checks=checks, backend="pandas", dfs=users_df)
# print(results)
# --------------------------
# Example usage (multiple DataFrames)
# --------------------------
import polars as pl

from dqdq.functional.checks import NotNull, SQLCheck, Unique, NotNullAnd, NotNullOr, UniqueAll, UniqueAllExcept
from dqdq.functional.reporting import generate_html_report
from dqdq.functional.utils.aws import write_failed_check_results_to_s3
from dqdq.functional.validate import validate

dfs = {"users": pl.DataFrame({"id": [1, 2, None]}), "orders": pl.DataFrame({"amount": [100, 200, 300, 300],
                                                                            "id": [1, None, 3, 3]})}
checks = [
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check2", severity="warning"),
    SQLCheck("SELECTdgdfg * FROM users WHERE id IS NULL", name="some syntax error check", severity="warning"),
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount333"),
]
results = validate(checks=checks, backend="polars", dfs=dfs)

report = generate_html_report(results, max_rows=100)
with open("polars_multi.html", "w") as f:
    f.write(report)


print("polars result:")

print("--------------------------------")
print(results)
print("--------------------------------")
print(results.report("summary"))
print("--------------------------------")
print(results.report("failures"))
print("--------------------------------")
print(results.report("full"))
print("--------------------------------")
print(results.report("statuses"))
print("--------------------------------")
print(results.report("compact"))

print(results.report())

results.print_custom_report()
results.print_custom_report(title="Custom Validation Report", show_details=True, show_execution_times=True)


checks = [
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    SQLCheck("SELECT * FROM users WHERE id IS NULL", name="Null ID Check2", severity="warning"),
    SQLCheck("SELECTdgdfg * FROM users WHERE id IS NULL", name="some syntax error check", severity="warning"),
    NotNull(table="orders", column="amount"),
    NotNull(table="orders", column="amount"),
    Unique(table="orders", columns=["amount", "id"]),
    UniqueAll(table="orders"),
    UniqueAllExcept(table="orders", exclude_columns=["amount"]),
    NotNullAnd(table="orders", columns=["amount", "id"]),
    NotNullOr(table="orders", columns=["amount", "id"]),
]
results = validate(checks=checks, backend="polars", dfs=dfs)

results.print_custom_report()
print(results)
print(results.report(tz="CET"))

report = generate_html_report(results, max_rows=100)
with open("many.html", "w") as f:
    f.write(report)

import sys

sys.exit()
# print("DETAILS MULTI:")
# for result in results.results:
#     print(result)
#     print(result.check)
#     print(result.df_result)
#     print(result.error_message)
#     print(result.details)
#     print(result.status)
#     print(result.status == CheckResultStatus.FAILED)
#     print(result.ts_execution_start)
#     print(result.ts_execution_end)


# --------------------------
# Example usage (1 DataFrame POLARS)
# --------------------------
checks = [SQLCheck("SELECT * FROmM df_default WHERE id IS NULL", name="Null ID Check"), NotNull(column="id")]
results = validate(checks=checks, backend="polars", dfs=pl.DataFrame({"id": [1, 2, None]}))
print("polars result:")
print(results)

report = generate_html_report(results, max_rows=100)
with open("polars_single.html", "w") as f:
    f.write(report)


#
# Pyspark
#
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
df = spark.createDataFrame(
    [
        (1, "Alice"),
        (None, "Bob"),
        (3, None),
    ],
    ["id", "name"],
)

checks = [
    SQLCheck("SELECT * FROM df_default WHERE id IS NULL", name="Null ID Check"),
    NotNull(table="df_default", column="name"),
]

results = validate(checks=checks, backend="pyspark", dfs=df, backend_options={"spark": spark})
print("pyspark single DF result:")
print(results.results)

# --------------------------
# Example usage (Athena)
# --------------------------
# import sys
# sys.exit()


boto3_session = boto3.Session(profile_name="iamadmin-prod-north", region_name="eu-north-1")

results = validate(
    checks=[
        SQLCheck("SELECT * FROM my_table", name="Just get all rows"),
        SQLCheck("sfdfsghdghh dsfgdfh", name="garbage check"),
        SQLCheck("select * from my_table where user_id > 100", name="vety high user_id"),
        NotNull(table="my_table", column="user_id"),
    ],
    backend="athena",
    backend_options={
        "session": boto3_session,
        "database": "my_database",
    },
)
print(results.results)

report = generate_html_report(results, max_rows=100)
with open("athena.html", "w") as f:
    f.write(report)

write_failed_check_results_to_s3(results=results, s3_prefix="s3://", session=boto3_session)
