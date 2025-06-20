import boto3
import pytest

from dqdq import Unique, validate
from dqdq.backends.athena_backend import AthenaBackend


@pytest.mark.skip
def test_athenabackend_unique():
    session = boto3.Session(profile_name="iamadmin-prod-north")
    athena_backend = AthenaBackend(session=session, database="my_database", workgroup="primary")

    checks = [Unique(column="user_id", table="my_table")]

    results = validate(checks=checks, backend=athena_backend)

    print(results)
    print("\n\n")
    print(results.report("summary"))
    print("\n\n")
    print(results.report("full"))
