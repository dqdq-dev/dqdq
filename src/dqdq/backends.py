from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import polars as pl

from .checks import IsInCheck, RangeCheck, SQLCheck, UniquenessCheck
from .dependencies import DependencyChecker
from .results import CheckResult, CheckResultStatus


class Backend(ABC):
    @abstractmethod
    def run_uniqueness_check(self, check: UniquenessCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        pass

    @abstractmethod
    def run_range_check(self, check: RangeCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        pass

    @abstractmethod
    def run_sql_check(self, check: SQLCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        pass

    @abstractmethod
    def run_isin_check(self, check: IsInCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        pass


class DataFrameBackend(Backend):
    """Base class for backends that operate on local DataFrames (e.g., Pandas, Polars, PySpark)."""

    pass


class RemoteBackend(Backend):
    """Base class for backends that operate on remote tables (e.g., Athena, BigQuery)."""

    pass


# TODO: Polars Dataframe mit DuckDB zurückgeben
class PandasBackend(DataFrameBackend):
    DEPENDENCIES = ["pandas", "duckdb"]

    def __init__(self):
        DependencyChecker.check(self.DEPENDENCIES, "PandasBackend")
        import duckdb
        import pandas as pd

        self.pd = pd
        self.duckdb = duckdb

    def _execute_duckdb_query(self, query: str, dfs: Dict[str, Any], table_name: Optional[str]) -> tuple[bool, str]:
        conn = self.duckdb.connect()
        try:
            for df_name, df in dfs.items():
                conn.register(df_name, df)
            result = conn.execute(query).fetchall()
            passed = len(result) == 0
            details = f"Found {len(result)} rows matching query" if not passed else "No rows matched query"
            return passed, details
        finally:
            conn.close()

    def run_uniqueness_check(self, check: UniquenessCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, UniquenessCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name:
            return CheckResult(check.get_name(), False, "Table name required")
        dfs = {table_name: df} if df is not None else {}
        if not dfs:
            return CheckResult(check.get_name(), False, f"No DataFrame provided for table '{table_name}'")
        query = f"SELECT {', '.join(check.columns)} FROM {table_name} GROUP BY {', '.join(check.columns)} HAVING COUNT(*) > 1"
        passed, details = self._execute_duckdb_query(query, dfs, table_name)
        return CheckResult(check.get_name(), passed, details)

    def run_range_check(self, check: RangeCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, RangeCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name:
            return CheckResult(check.get_name(), False, "Table name required")
        dfs = {table_name: df} if df is not None else {}
        if not dfs:
            return CheckResult(check.get_name(), False, f"No DataFrame provided for table '{table_name}'")
        query = f"SELECT * FROM {table_name} WHERE {check.column} < {check.min_val} OR {check.column} > {check.max_val}"
        passed, details = self._execute_duckdb_query(query, dfs, table_name)
        return CheckResult(check.get_name(), passed, details)

    def run_sql_check(self, check: SQLCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, SQLCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        passed, details = self._execute_duckdb_query(check.query, dfs, table_name)
        return CheckResult(check.name, passed, details)

    def run_isin_check(self, check: IsInCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, IsInCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name or check.reference_table not in dfs:
            return CheckResult(
                check.get_name(), False, f"Table '{table_name}' or reference table '{check.reference_table}' not found"
            )
        query = f"SELECT * FROM {table_name} WHERE {check.column} NOT IN (SELECT {check.reference_column} FROM {check.reference_table})"
        passed, details = self._execute_duckdb_query(query, dfs, table_name)
        return CheckResult(check.get_name(), passed, details)


class PolarsBackend(DataFrameBackend):
    DEPENDENCIES = ["polars", "duckdb"]

    def __init__(self):
        DependencyChecker.check(self.DEPENDENCIES, "PolarsBackend")
        import duckdb
        import polars as pl

        self.pl = pl
        self.duckdb = duckdb

    def _execute_duckdb_query(
        self, query: str, dfs: Dict[str, Any], table_name: Optional[str]
    ) -> tuple[bool, str, pl.DataFrame]:
        conn = self.duckdb.connect()
        try:
            for df_name, df in dfs.items():
                conn.register(df_name, df)
            result = conn.execute(query).pl()
            print(type(result))
            passed = len(result) == 0
            details = f"Found {len(result)} rows matching query" if not passed else "No rows matched query"
            return passed, details, result
        except Exception as e:
            return False, f"Query failed: {e!s}", pl.DataFrame()
        finally:
            conn.close()

    def run_uniqueness_check(self, check: UniquenessCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, UniquenessCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name:
            return CheckResult(check.get_name(), False, "Table name required")
        dfs = {table_name: df} if df is not None else {}
        if not dfs:
            return CheckResult(check.get_name(), False, f"No DataFrame provided for table '{table_name}'")
        query = f"SELECT {', '.join(check.columns)} FROM {table_name} GROUP BY {', '.join(check.columns)} HAVING COUNT(*) > 1"
        passed, details, result = self._execute_duckdb_query(query, dfs, table_name)
        # TODO: Unterscheiden zwischen details und error_message
        # TODO: Refactoring, viel duplizierter Code am Ende eines jeden run_xxx_check()
        # TODO: wahrscheinlich sollte _execute_duckdb_query bereits ein CheckResult erzeugen
        # TODO: oder es sollte eine Helferfunktion geben, die eines aus der Rückgabe erzeugt
        # Danach kann ein ValidationResult erzeugt werden wie in der ehemaligen Implementierung
        # Und danach kann wieder ein Report erzeugt werden wie zuvor
        # Damit sollte wieder Feature-Parität mit der ehemaligen Implementierung herrschen
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )

    def run_range_check(self, check: RangeCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, RangeCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name:
            return CheckResult(check.get_name(), False, "Table name required")
        dfs = {table_name: df} if df is not None else {}
        if not dfs:
            return CheckResult(check.get_name(), False, f"No DataFrame provided for table '{table_name}'")
        query = f"SELECT * FROM {table_name} WHERE {check.column} < {check.min_val} OR {check.column} > {check.max_val}"
        passed, details, result = self._execute_duckdb_query(query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )

    def run_sql_check(self, check: SQLCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, SQLCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        passed, details, result = self._execute_duckdb_query(check.query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )

    def run_isin_check(self, check: IsInCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, IsInCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name or check.reference_table not in dfs:
            return CheckResult(
                check.get_name(), False, f"Table '{table_name}' or reference table '{check.reference_table}' not found"
            )
        query = f"SELECT * FROM {table_name} WHERE {check.column} NOT IN (SELECT {check.reference_column} FROM {check.reference_table})"
        passed, details, result = self._execute_duckdb_query(query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )


class PySparkBackend(DataFrameBackend):
    DEPENDENCIES = ["pyspark"]

    def __init__(self, spark: Any = None):
        DependencyChecker.check(self.DEPENDENCIES, "PySparkBackend")
        from pyspark.sql import SparkSession

        self.spark = spark or SparkSession.builder.appName("DataQuality").getOrCreate()

    def _execute_spark_query(
        self, query: str, dfs: Dict[str, Any], table_name: Optional[str]
    ) -> tuple[bool, str, pl.DataFrame]:
        try:
            for df_name, df in dfs.items():
                df.createOrReplaceTempView(df_name)
            result = self.spark.sql(query)
            result = pl.from_pandas(result.toPandas())
            passed = len(result) == 0
            details = f"Found {len(result)} rows matching query" if not passed else "No rows matched query"
            return passed, details, result
        except Exception as e:
            return False, f"Query failed: {e!s}", pl.DataFrame()

    def run_uniqueness_check(self, check: UniquenessCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, UniquenessCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name:
            return CheckResult(check.get_name(), False, "Table name required")
        dfs = {table_name: df} if df is not None else {}
        if not dfs:
            return CheckResult(check.get_name(), False, f"No DataFrame provided for table '{table_name}'")
        query = f"SELECT {', '.join(check.columns)} FROM {table_name} GROUP BY {', '.join(check.columns)} HAVING COUNT(*) > 1"
        passed, details, result = self._execute_spark_query(query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )

    def run_range_check(self, check: RangeCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, RangeCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name:
            return CheckResult(check.get_name(), False, "Table name required")
        dfs = {table_name: df} if df is not None else {}
        if not dfs:
            return CheckResult(check.get_name(), False, f"No DataFrame provided for table '{table_name}'")
        query = f"SELECT * FROM {table_name} WHERE {check.column} < {check.min_val} OR {check.column} > {check.max_val}"
        passed, details, result = self._execute_spark_query(query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )

    def run_sql_check(self, check: SQLCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, SQLCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        query = check.query
        passed, details, result = self._execute_spark_query(query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )

    def run_isin_check(self, check: IsInCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, IsInCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        if not table_name or check.reference_table not in dfs:
            return CheckResult(
                check.get_name(), False, f"Table '{table_name}' or reference table '{check.reference_table}' not found"
            )
        query = f"SELECT * FROM {table_name} WHERE {check.column} NOT IN (SELECT {check.reference_column} FROM {check.reference_table})"
        passed, details, result = self._execute_spark_query(query, dfs, table_name)
        return CheckResult(
            check=check,
            status=CheckResultStatus.PASSED if passed else CheckResultStatus.FAILED,
            details=details,
            failed_rows=result,
            error_message=None,
            ts_execution_start=None,
            ts_execution_end=None,
        )


class AthenaBackend(RemoteBackend):
    DEPENDENCIES = ["boto3", "awswrangler"]

    def __init__(
        self,
        database: str,
        output_location: str,
        region: str = "us-east-1",
        profile_name: Optional[str] = None,
        access_key_id: Optional[str] = None,
        secret_access_key: Optional[str] = None,
        session_token: Optional[str] = None,
    ):
        DependencyChecker.check(self.DEPENDENCIES, "AthenaBackend")
        import awswrangler as wr
        import boto3
        import botocore.exceptions

        # Validate inputs
        if not database:
            raise ValueError("Database name must be provided (e.g., 'schema').")
        if not output_location.startswith("s3://"):
            raise ValueError("Output location must be a valid S3 URI (e.g., 's3://my-bucket/athena-output/').")

        # Initialize boto3 session
        try:
            if access_key_id and secret_access_key:
                self.session = boto3.Session(
                    aws_access_key_id=access_key_id,
                    aws_secret_access_key=secret_access_key,
                    aws_session_token=session_token,
                    region_name=region,
                )
            elif profile_name:
                self.session = boto3.Session(profile_name=profile_name, region_name=region)
            else:
                self.session = boto3.Session(region_name=region)
        except botocore.exceptions.NoCredentialsError:
            raise RuntimeError(
                "No AWS credentials found. To resolve:\n"
                "- For AWS Glue/Lambda: Ensure the execution role has Athena and S3 permissions.\n"
                "- For local/external: Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables, "
                "or configure credentials in ~/.aws/credentials.\n"
                "- Alternatively, provide access_key_id and secret_access_key, or specify a profile_name.\n"
                "See https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-quickstart.html for details."
            )
        except botocore.exceptions.ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            if error_code == "InvalidClientTokenId":
                raise RuntimeError(
                    f"Invalid AWS credentials provided: {e!s}. To resolve:\n"
                    "- Verify access_key_id and secret_access_key are correct.\n"
                    "- Ensure the AWS profile '{profile_name}' exists in ~/.aws/credentials if using profile_name.\n"
                    "- Check that the IAM role has valid permissions if running in AWS Glue/Lambda.\n"
                    "Test credentials with: aws sts get-caller-identity"
                )
            raise RuntimeError(f"Failed to initialize boto3 session: {e!s}")
        except botocore.exceptions.ProfileNotFound:
            raise RuntimeError(
                f"AWS profile '{profile_name}' not found in ~/.aws/credentials. To resolve:\n"
                "- Run 'aws configure --profile {profile_name}' to set up the profile.\n"
                "- Or provide access_key_id and secret_access_key, or use default credentials.\n"
                "See https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-profiles.html for details."
            )

        self.database = database
        self.output_location = output_location.rstrip("/")

        # Verify Athena connectivity
        try:
            test_query = "SELECT 1 AS test"
            result = wr.athena.read_sql_query(
                sql=test_query,
                database=self.database,
                s3_output=self.output_location,
                boto3_session=self.session,
            )
            if not len(result) == 1 or result.iloc[0]["test"] != 1:
                raise RuntimeError("Athena connection test failed: Invalid response from test query.")
        except botocore.exceptions.ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            if error_code == "AccessDeniedException":
                raise RuntimeError(
                    f"Access denied to Athena or S3: {e!s}. To resolve:\n"
                    "- Ensure the IAM role/user has permissions: athena:StartQueryExecution, athena:GetQueryResults, s3:PutObject.\n"
                    "- For S3 output '{self.output_location}', verify the bucket exists and the IAM role has write access.\n"
                    "- Example IAM policy: https://docs.aws.amazon.com/athena/latest/ug/example-policies.html\n"
                    "- If running in AWS Glue/Lambda, check the execution role's trust policy and permissions."
                )
            elif error_code == "InvalidRequestException":
                raise RuntimeError(
                    f"Database '{self.database}' does not exist in Athena. To resolve:\n"
                    "- Create the database in Athena: 'CREATE DATABASE {self.database}' via the AWS Console or CLI.\n"
                    "- Verify the database name is correct and accessible in region '{region}'.\n"
                    "- See https://docs.aws.amazon.com/athena/latest/ug/creating-databases.html for details."
                )
            elif error_code == "NoSuchBucket":
                raise RuntimeError(
                    f"S3 bucket for output location '{self.output_location}' does not exist. To resolve:\n"
                    "- Create the S3 bucket in region '{region}' using the AWS Console or CLI: 'aws s3 mb {self.output_location}'.\n"
                    "- Ensure the bucket name is correct and the IAM role has s3:PutObject permission.\n"
                    "- See https://docs.aws.amazon.com/athena/latest/ug/querying.html#query-results-specify-location for details."
                )
            raise RuntimeError(f"Failed to connect to Athena: {e!s}")
        except botocore.exceptions.EndpointConnectionError:
            raise RuntimeError(
                f"Cannot connect to AWS region '{region}'. To resolve:\n"
                "- Verify the region is correct (e.g., 'us-east-1').\n"
                "- Check network connectivity to AWS services.\n"
                "- If running in a VPC, ensure the VPC has an Athena endpoint or internet access.\n"
                "- See https://docs.aws.amazon.com/athena/latest/ug/connectivity.html for details."
            )
        except Exception as e:
            raise RuntimeError(
                f"Unexpected error connecting to Athena: {e!s}. To troubleshoot:\n"
                "- Verify database '{self.database}' and S3 output '{self.output_location}' are correct.\n"
                "- Test connectivity with: aws athena list-databases --region {region}\n"
                "- Check AWS credentials and permissions: aws sts get-caller-identity\n"
                "- See https://docs.aws.amazon.com/athena/latest/ug/troubleshooting.html for more help."
            )

    def _execute_athena_query(self, query: str) -> tuple[bool, str]:
        """Execute an Athena query and return (passed, details)."""
        import awswrangler as wr
        import botocore.exceptions

        try:
            result = wr.athena.read_sql_query(
                sql=query,
                database=self.database,
                s3_output=self.output_location,
                boto3_session=self.session,
            )
            passed = len(result) == 0
            details = f"Found {len(result)} rows matching query" if not passed else "No rows matched query"
            return passed, details
        except botocore.exceptions.ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            if error_code == "InvalidRequestException":
                return False, (
                    f"Query failed: {e!s}. Possible causes:\n"
                    "- Table in query does not exist in database '{self.database}'.\n"
                    "- Query syntax is invalid for Athena.\n"
                    "- Verify table names and query: {query}\n"
                    "- See https://docs.aws.amazon.com/athena/latest/ug/querying.html for Athena SQL reference."
                )
            return False, f"Query failed: {e!s}"
        except Exception as e:
            return False, f"Query failed: {e!s}"

    def run_uniqueness_check(self, check: UniquenessCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, UniquenessCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        table = check.table
        if not table:
            return CheckResult(check.get_name(), False, "Table name required for Athena")
        query = (
            f"SELECT {', '.join(check.columns)} FROM {table} GROUP BY {', '.join(check.columns)} HAVING COUNT(*) > 1"
        )
        passed, details = self._execute_athena_query(query)
        return CheckResult(check.get_name(), passed, details)

    def run_range_check(self, check: RangeCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, RangeCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        table = check.table
        if not table:
            return CheckResult(check.get_name(), False, "Table name required for Athena")
        query = f"SELECT * FROM {table} WHERE {check.column} < {check.min_val} OR {check.column} > {check.max_val}"
        passed, details = self._execute_athena_query(query)
        return CheckResult(check.get_name(), passed, details)

    def run_sql_check(self, check: SQLCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, SQLCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        query = check.query.replace("{table}", check.table) if check.table else check.query
        passed, details = self._execute_athena_query(query)
        return CheckResult(check.name, passed, details)

    def run_isin_check(self, check: IsInCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, IsInCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        table = check.table
        if not table or not check.reference_table:
            return CheckResult(check.get_name(), False, "Table and reference table required for Athena")
        query = f"SELECT * FROM {table} WHERE {check.column} NOT IN (SELECT {check.reference_column} FROM {check.reference_table})"
        passed, details = self._execute_athena_query(query)
        return CheckResult(check.get_name(), passed, details)


class BigQueryBackend(RemoteBackend):
    DEPENDENCIES = ["bigquery"]

    def __init__(self, connection: Any = None):
        DependencyChecker.check(self.DEPENDENCIES, "BigQueryBackend")
        from google.cloud import bigquery

        self.connection = connection or bigquery.Client()

    def run_uniqueness_check(self, check: UniquenessCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, UniquenessCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        table = check.table
        if not table:
            return CheckResult(check.get_name(), False, "Table name required for BigQuery")
        query = (
            f"SELECT {', '.join(check.columns)} FROM {table} GROUP BY {', '.join(check.columns)} HAVING COUNT(*) > 1"
        )
        passed = True
        details = "Placeholder: BigQuery uniqueness check"
        return CheckResult(check.get_name(), passed, details)

    def run_range_check(self, check: RangeCheck, df: Any, table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, RangeCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        table = check.table
        if not table:
            return CheckResult(check.get_name(), False, "Table name required for BigQuery")
        query = f"SELECT * FROM {table} WHERE {check.column} < {check.min_val} OR {check.column} > {check.max_val}"
        passed = True
        details = "Placeholder: BigQuery range check"
        return CheckResult(check.get_name(), passed, details)

    def run_sql_check(self, check: SQLCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, SQLCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        passed = True
        details = "Placeholder: BigQuery SQL check"
        return CheckResult(check.name, passed, details)

    def run_isin_check(self, check: IsInCheck, dfs: Dict[str, Any], table_name: Optional[str]) -> CheckResult:
        if not isinstance(check, IsInCheck):
            return CheckResult("Unknown", False, f"Invalid check type: {type(check).__name__}")
        table = check.table
        if not table or not check.reference_table:
            return CheckResult(check.get_name(), False, "Table and reference table required for BigQuery")
        query = f"SELECT * FROM {table} WHERE {check.column} NOT IN (SELECT {check.reference_column} FROM {check.reference_table})"
        passed = True
        details = "Placeholder: BigQuery IsIn check"
        return CheckResult(check.get_name(), passed, details)
