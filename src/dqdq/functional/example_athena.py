from dqdq.functional.validate import validate
from dqdq.functional.reporting import generate_html_report
from dqdq.functional.checks import SQLCheck, NotNull
from dqdq.functional.utils.aws import write_failed_check_results_to_s3
import boto3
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
print(results)
results.print_custom_report()

report = generate_html_report(results, max_rows=100)
with open("athena.html", "w") as f:
    f.write(report)

write_failed_check_results_to_s3(results=results, s3_prefix="s3://", session=boto3_session)
