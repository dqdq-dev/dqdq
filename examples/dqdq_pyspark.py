from pyspark.sql import SparkSession

from dqdq import SeverityLevel, SQLCheck, Validator

# Sample data
spark = SparkSession.builder.master("local").appName("dqdq-example").getOrCreate()

# Sample data
df1 = spark.createDataFrame(
    [(1, 100.0), (5, 1000.0), (6, 1400.0), (2, None), (3, None), (None, 300.0)],
    schema="id LONG, amount DOUBLE",
)

df2 = spark.createDataFrame([(1,), (2,), (43333,)], schema="id LONG")


# 1. Create Checks
#
# checks we expect to succeed:
# - "No negative amount"
# - "No near-zero amount"
#
# check we expect to fail:
# - "ID always filled"
# - "IDs need to match another"

checks = [
    SQLCheck("No negative amount", "select * from df where amount < 0"),
    SQLCheck(name="No near-zero amount", query="select * from df where amount < 0.01"),
    # Fails on 2 rows, reporting only 1 of them
    SQLCheck(
        name="Amount not NULL",
        query="select * from df where id IS NULL",
        n=200,
    ),
    # Expected to fail (as a WARNING)
    SQLCheck(
        name="IDs match another",
        query="""
            SELECT id, 'df1' AS source
            FROM df1
            WHERE id NOT IN (
                SELECT id FROM df2 WHERE id IS NOT NULL
            )

            UNION ALL

            SELECT id, 'df2' AS source
            FROM df2
            WHERE id NOT IN (
                SELECT id FROM df1 WHERE id IS NOT NULL
            )
        """,
        severity=SeverityLevel.WARNING,
        n=200,
    ),
]

# 2. Run Checks
suite = Validator(checks=checks)
results = suite.run(
    df=df1,  # Dataframes can be supplied multiple times with different aliases
    df1=df1,
    df2=df2,
)

# 3.1 Create basic CLI reports
print("Check passed:", results.is_ok())
print("\n")
print(results.to_string())
print("\n")

# 3.2 Export as HTML report
import webbrowser  # noqa: E402
from pathlib import Path  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

report_path = Path("polars_report.html")
report_path.write_text(results.to_html_report(tz=ZoneInfo("UTC")))

print(f"HTML report written to '{report_path}'")
print(f"Opening '{report_path}' in your standard browser")
print("\n")
webbrowser.open(report_path.resolve().as_uri())

# 3.3 Programmatic post-processing
result_list = results.to_list()
result_df = results.to_polars()
print("Not performing any post-processing")
