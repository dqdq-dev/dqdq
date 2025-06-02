from typing import Any

import pandas as pd
import pytest

from dqdq.backend.PandasBackend import PandasBackend
from dqdq.backends import AthenaBackend, DataFrameBackend
from dqdq.checks import BaseCheck, BetweenCheck, CheckResult, NotNull, SeverityLevel, SQLCheck, Uniqueness, check_sql
from dqdq.core import validate_checks


class MockCheck(BaseCheck):
    def __init__(self, table_name: str, **kwargs):
        super().__init__(**kwargs)
        self.table_name = table_name

    def get_table_names(self) -> list[str]:
        return [self.table_name]


class ExtendedCheck(SQLCheck):
    def __init_subclass__(cls) -> None:
        return super().__init_subclass__()


@pytest.fixture
def sample_dfs_pandas() -> list[pd.DataFrame]:
    df_users = pd.DataFrame({"id": [1, 2, None, 4], "name": ["Alice", "Bob", "Charlie", None]})
    df_orders = pd.DataFrame({"user_id": [1, 2], "amount": [100, 200]})
    df_dict = {"users": df_users, "orders": df_orders}
    return df_dict


@pytest.fixture
def pandas_backend(sample_dfs_pandas) -> PandasBackend:
    return PandasBackend(dfs=sample_dfs_pandas)


def test_DataframeBackend_initializeWithArgdf_works():
    class DummyBackend(DataFrameBackend):
        def _validate_dataframe_types(self):
            pass

        def validate(self, checks: list[Any]):
            pass

        def run_check(self, check: BaseCheck) -> CheckResult:
            pass

    DummyBackend(df="")


def test_DataframeBackend_initializeWithArgdfs_works():
    class DummyBackend(DataFrameBackend):
        def _validate_dataframe_types(self):
            pass

        def validate(self, checks: list[Any]):
            pass

        def run_check(self, check: BaseCheck) -> CheckResult:
            pass

    DummyBackend(dfs={})


def test_DataframeBackend_initializeWithWrongDatatype_throwsException():
    class DummyBackend(DataFrameBackend):
        def _validate_dataframe_types(self):
            pass

        def validate(self, checks: list[Any]):
            pass

        def run_check(self, check: BaseCheck) -> CheckResult:
            pass

    with pytest.raises(TypeError, match="dfs must be a dictionary"):
        DummyBackend(dfs="this string isn't a dictionary...")


def test_PandasBackend_initializeWithCorrectDatatype_df_works(sample_dfs_pandas):
    PandasBackend(dfs=sample_dfs_pandas)


def test_PandasBackend_initializeWithWrongDatatype_dfs_throwsException(sample_dfs_pandas):
    with pytest.raises(TypeError, match="must be a pandas.DataFrame"):
        PandasBackend(dfs={"name": "this string isn't a Pandas DataFrame"})


def test_PandasBackend_initializeWithWrongDatatype_df_throwsException(sample_dfs_pandas):
    with pytest.raises(TypeError, match="must be a pandas.DataFrame"):
        PandasBackend(df={"name": "this string isn't a Pandas DataFrame"})


# TODO: "need to specify which df when validating multiple dfs"
# pandas_backend = PandasBackend(df=...)
# validate_checks(checks, pandas_backend)
#   for check in checks
#     pandas_backend.proof_check()
#        "need to specify which df when validating multiple dfs"
#        or "specified df not in list" with multiple
#     pandas_backend.run_check()
#        "need to specify which df when validating multiple dfs"
#        or Nothing, continue
# pandas_backend = PandasBackend(dfs=...)

# def my_custom_statement(col:str) -> BaseCheck:
#     custom_sql = f"select * from df where {col} > 100"
#     return create_sql_check(query=custom_sql)


# def too_high_amount(col: str) -> SQLCheck:
#     custom_sql = f"select * from df where {col} > 100"
#     return SQLCheck(query=custom_sql)

# df_users = pd.DataFrame({"id": [1, 2], "name": ["Alice", "Bob"]})
# df_orders = pd.DataFrame({"user_id": [1, 2], "amount": [100, 200]})

# pandas_backend = PandasBackend(
#     dfs={
#         "users": df_users,
#         "orders": df_orders
#     })
# pandas_backend = PandasBackend(
#     df=df_orders)

# checks = [
#     NotNull(columns=["id"]),
#     SQLCheck(query="select * from df"),
#     too_high_amount(col="amount"),
# ]
# validate_checks(pandas_backend, checks=checks)


@pytest.mark.skip("athena remote")
def test_pandas_valid(pandas_backend):
    valid_checks = [MockCheck("users"), MockCheck(table_name="orders")]
    validate_checks(valid_checks, pandas_backend)


def test_pandas_invalid(pandas_backend):
    try:
        invalid_checks = [MockCheck(table_name="users"), MockCheck(table_name="nonexistent_table")]
        validate_checks(invalid_checks, pandas_backend)
    except ValueError as e:
        print(f"Expected error: {e}")


def test_pandas_mychecks(pandas_backend):
    mychecks = [
        check_sql(query="select * from users where id > 1", name="my SQL check"),
        SQLCheck(query="select * from users where id <= 1"),
        SQLCheck(query="select * from users where id == 1000"),
        NotNull(columns=["id"], table="users"),
        NotNull(columns=["id"], table="orders"),
    ]
    results = validate_checks(mychecks, pandas_backend)
    print(results)


def test_pandas_mychecks_single(sample_dfs_pandas):
    df_users = sample_dfs_pandas.get("users")
    print(df_users.head())
    pandas_backend_single = PandasBackend(df=df_users)
    mychecks = [
        NotNull(columns=["id"]),
        NotNull(columns=["name"], table="df", severity=SeverityLevel.WARNING),
        NotNull(columns=["id", "name"]),
        BetweenCheck(column="id", lower_bound=-5, upper_bound=1),
        Uniqueness(columns=["id"]),
    ]
    results = validate_checks(mychecks, pandas_backend_single)
    print(results)
    report = results.to_html_report(max_rows=100, title="yo")
    with open("pandas_single.html", "w") as f:
        f.write(report)


def test_generate_html_report_generatesOutput(pandas_backend):
    mychecks = [
        check_sql(query="select * from users where id > 1", name="my SQL check"),
        SQLCheck(query="select * from users where id <= 1", severity=SeverityLevel.WARNING),
        SQLCheck(query="select * from users where id == 1000"),
        NotNull(columns=["id"], table="users"),
        NotNull(columns=["amount"], table="orders"),
        BetweenCheck(column="id", lower_bound=-5, upper_bound=1, table="users"),
        Uniqueness(columns=["id"], table="users"),
    ]
    results = validate_checks(checks=mychecks, backend=pandas_backend)
    report = results.to_html_report(max_rows=100)
    with open("polars_unique.html", "w") as f:
        f.write(report)


@pytest.mark.skip("athena remote")
def test_athena_connections():
    # Remote backend usage examples - Session-only authentication
    import boto3

    # 1. Default credentials (perfect for Glue jobs, EC2 instances, environment variables)
    print("using default backend")
    athena_default = AthenaBackend()
    print(athena_default)

    # 2. Named profile (most common in development)
    print("using named session")
    session_profile = boto3.Session(profile_name="iamadmin-prod-north", region_name="eu-central-1")
    athena_profile = AthenaBackend(session=session_profile)
    print(athena_profile)

    # 3. Explicit credentials via session
    print("using access key")
    session_explicit = boto3.Session(aws_access_key_id="-", aws_secret_access_key="-", region_name="us-east-1")  # noqa: S106
    athena_explicit = AthenaBackend(session=session_explicit)
    print(athena_explicit)

    # # 4. Assume role - user handles role assumption
    # sts_client = boto3.client('sts')
    # assumed_role = sts_client.assume_role(
    #     RoleArn='arn:aws:iam::123456789012:role/AthenaRole',
    #     RoleSessionName='my-athena-session'
    # )
    # credentials = assumed_role['Credentials']

    # session_with_role = boto3.Session(
    #     aws_access_key_id=credentials['AccessKeyId'],
    #     aws_secret_access_key=credentials['SecretAccessKey'],
    #     aws_session_token=credentials['SessionToken'],
    #     region_name='us-east-1'
    # )
    # athena_assume_role = AthenaBackend(session=session_with_role)

    # # 5. Cross-account with external ID - user handles
    # cross_account_role = sts_client.assume_role(
    #     RoleArn='arn:aws:iam::987654321098:role/CrossAccountRole',
    #     RoleSessionName='cross-account-session',
    #     ExternalId='my-external-id'
    # )
    # cross_credentials = cross_account_role['Credentials']

    # session_cross_account = boto3.Session(
    #     aws_access_key_id=cross_credentials['AccessKeyId'],
    #     aws_secret_access_key=cross_credentials['SecretAccessKey'],
    #     aws_session_token=cross_credentials['SessionToken']
    # )
    # athena_cross_account = AthenaBackend(session=session_cross_account)

    # # 6. Using environment variables with specific region
    # session_env_region = boto3.Session(region_name='eu-west-1')
    # athena_env_region = AthenaBackend(session=session_env_region)

    # # 7. Multiple profiles for different environments
    # dev_session = boto3.Session(profile_name='dev')
    # prod_session = boto3.Session(profile_name='prod')

    # athena_dev = AthenaBackend(session=dev_session)
    # athena_prod = AthenaBackend(session=prod_session)

    # Any checks can be passed to remote backends
    # validate_checks([MockCheck("any_table")], athena_default)


def test_():
    pass
