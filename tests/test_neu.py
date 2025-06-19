import boto3
import polars as pl
import pytest

from dqdq import NotNull, Unique, validate
from dqdq.backends.athena_backend import AthenaBackend


def test_polarsbackend_unique():
    df_input = pl.DataFrame({"id": [1, None, 3], "name": ["Alice", "Bob", "Charlie"]})

    checks = [
        Unique(column="id"),
        NotNull(column="id"),
        NotNull(column="yoyoyooy"),
    ]

    result = validate(df=df_input, checks=checks, backend="polars")

    print(result)


def test_polarsbackend_fails_on_non_df():
    df_input = "not_a_df"
    checks = [Unique(column="id")]

    with pytest.raises(TypeError, match="not a Polars DataFrame"):
        validate(df=df_input, checks=checks, backend="polars")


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
