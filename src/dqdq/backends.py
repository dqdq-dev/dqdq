from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

import duckdb
import polars as pl

from .checks import BaseCheck, CheckResult, NotNull, SQLCheck, SQLBasedCheck


# TODO: evtl. QueryResult umbenennen
@dataclass
class QueryResult:
    df: Optional[pl.DataFrame]
    error_message: Optional[str]


class Backend(ABC):
    """Abstract base class for all backends."""

    @property
    def backend_type(self) -> str:
        """Return backend type derived from class name."""
        return self.__class__.__name__.replace("Backend", "").lower()

    @abstractmethod
    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        """Validate checks using backend-specific logic."""
        pass


class DataFrameBackend(Backend):
    """Base class for backends that work with local DataFrames."""

    def __init__(self, dfs: Optional[dict[str, Any]] = None, df: Optional[Any] = None):
        """
        Initialize with a dictionary of DataFrames or a single DataFrame.

        Args:
            dfs: Dictionary mapping table names to DataFrames
            df: Single DataFrame, which will be assigned a default name "df"
        """
        self._normalize_dfs(df=df, dfs=dfs)
        self._validate_dataframe_types()

    def _normalize_dfs(self, dfs: Optional[dict[str, Any]] = None, df: Optional[Any] = None) -> None:
        if (dfs is None and df is None) or (dfs is not None and df is not None):
            raise ValueError("You must provide exactly one of 'dfs' or 'df', not both or neither.")

        if df is not None:
            self.dfs = {"df": df}
        else:
            if not isinstance(dfs, dict):
                raise TypeError("dfs must be a dictionary mapping table names to DataFrames")
            self.dfs = dfs

    @abstractmethod
    def _validate_dataframe_types(self) -> None:
        """Validate that DataFrames are of the correct type for this backend."""
        pass

    def get_available_tables(self) -> list[str]:
        """Return list of available table names."""
        return list(self.dfs.keys())

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        print(f"Dataframe validation with {len(self.dfs)} DataFrames: {list(self.dfs.keys())}")

        check_results = []

        for check in checks:
            check_result = self.run_check(check)
            check_results.append(check_result)

        return check_results

    @abstractmethod
    def run_check(self, check: BaseCheck) -> CheckResult:
        pass


class RemoteBackend(Backend):
    """Base class for backends that connect to remote services."""

    def __init__(self, auth_config: dict[str, Any], **connection_params: Any) -> None:
        """
        Initialize with authentication configuration.

        Args:
            auth_config: Authentication configuration dictionary
            **connection_params: Additional connection parameters
        """
        self.auth_config = auth_config
        self.connection_params = connection_params
        self._connection = None
        self._validate_auth_config()

    def _validate_auth_config(self) -> None:
        """Validate authentication configuration."""
        if not isinstance(self.auth_config, dict):
            raise TypeError("auth_config must be a dictionary")

        required_fields = self._get_required_auth_fields()
        missing_fields = [field for field in required_fields if field not in self.auth_config]

        if missing_fields:
            raise ValueError(f"Missing required authentication fields: {missing_fields}")

    @abstractmethod
    def _get_required_auth_fields(self) -> list[str]:
        """Return list of required authentication fields."""
        pass

    @abstractmethod
    def _create_connection(self) -> Any:
        """Create connection to remote service."""
        pass

    def setup(self) -> None:
        """Setup connection to remote service."""
        if self._connection is None:
            self._connection = self._create_connection()

    def get_available_tables(self) -> list[str]:
        """Return list of available tables. Override in subclasses if needed."""
        # For remote backends, this might query the catalog
        # Default implementation returns empty list
        return []

    def close(self) -> None:
        """Close connection to remote service."""
        if self._connection:
            self._close_connection()
            self._connection = None

    def _close_connection(self) -> None:
        """Close the connection. Override if needed."""
        pass


# DataFrame Backend Implementations
class PolarsBackend(DataFrameBackend):
    def _validate_dataframe_types(self) -> None:
        """Validate that all DataFrames are Polars DataFrames."""
        try:
            import polars as pl
        except ImportError as e:
            raise ImportError("polars is required for PolarsBackend") from e

        for name, df in self.dfs.items():
            if not isinstance(df, pl.DataFrame):
                raise TypeError(f"DataFrame '{name}' must be a polars.DataFrame, got {type(df)}")


class PandasBackend(DataFrameBackend):
    def _validate_dataframe_types(self) -> None:
        """Validate that all DataFrames are Pandas DataFrames."""
        try:
            import pandas as pd
        except ImportError as e:
            raise ImportError("pandas is required for PandasBackend") from e

        for name, df in self.dfs.items():
            if not isinstance(df, pd.DataFrame):
                raise TypeError(f"DataFrame '{name}' must be a pandas.DataFrame, got {type(df)}")

    def run_check(self, check: BaseCheck) -> CheckResult:
        print(f"validating Check: {check.computed_name}")
        ts_execution_start = datetime.now()

        # TODO: Mapping mit Class Types und Default
        query_result = QueryResult(df=None, error_message=None)
        details = None

        if isinstance(check, NotNull):
            query_result = self.validate_not_null(check.table, check.columns, self.dfs)
        if isinstance(check, SQLBasedCheck):
            details = check.formatted_query
            query_result = self.validate_raw_sql(query=check.compiled_query,
                                                 dfs=self.dfs)

        ts_execution_end = datetime.now()

        check_result = CheckResult(
            check=check,
            ts_execution_start=ts_execution_start,
            ts_execution_end=ts_execution_end,
            df_result=query_result.df,
            error_message=query_result.error_message,
            details=details,
        )

        return check_result

    def validate_not_null(self, table: str, columns: list[str], dfs: dict[str, Any]) -> QueryResult:
        if len(columns) == 1:
            where_clause = f"{columns[0]} IS NULL"
        else:
            where_clause = " AND ".join(f"{col} IS NULL" for col in columns)

        query = f"SELECT * FROM {table} WHERE {where_clause}"
        query_result = self.execute_duckdb_query(dfs=dfs, query=query)
        return query_result

    # TODO: evtl. QueryResult umbenennen
    def execute_duckdb_query(self, query: str, dfs: dict[str, Any]) -> QueryResult:
        conn = duckdb.connect()
        try:
            for df_name, df in dfs.items():
                conn.register(df_name, df)
            df_duckdb_result = conn.execute(query).pl()
            error_message = None
        except Exception as e:
            df_duckdb_result = pl.DataFrame()
            error_message = str(e)
        finally:
            conn.close()

        return QueryResult(
            df=df_duckdb_result,
            error_message=error_message,
        )

    # TODO: evtl. QueryResult umbenennen
    def validate_raw_sql(self, query: str, dfs: dict[str, Any]) -> QueryResult:
        result = self.execute_duckdb_query(query=query, dfs=dfs)
        return result


class PySparkBackend(DataFrameBackend):
    def _validate_dataframe_types(self) -> None:
        """Validate that all DataFrames are PySpark DataFrames."""
        try:
            from pyspark.sql import DataFrame as SparkDataFrame
        except ImportError as e:
            raise ImportError("pyspark is required for PySparkBackend") from e

        for name, df in self.dfs.items():
            if not isinstance(df, SparkDataFrame):
                raise TypeError(f"DataFrame '{name}' must be a pyspark.sql.DataFrame, got {type(df)}")


# Remote Backend Implementations
class AthenaBackend(RemoteBackend):
    def __init__(self, session: Optional[Any] = None, **connection_params: Any):
        """
        Initialize Athena backend.

        Args:
            session: boto3.Session instance, or None for default session
            **connection_params: Additional parameters like s3_staging_dir, region
        """
        # For Athena, we don't need traditional auth_config - user handles authentication via session
        super().__init__(auth_config={}, **connection_params)
        self.session = session

    def _get_required_auth_fields(self) -> list[str]:
        """No required auth fields - user handles authentication via session."""
        return []

    def _create_connection(self) -> Any:
        """Create Athena client from session."""
        try:
            import boto3
        except ImportError as e:
            raise ImportError("boto3 is required for AthenaBackend") from e

        if self.session is None:
            # Use default session (respects environment variables, IAM roles, etc.)
            session = boto3.Session()
            print("Using default AWS session for Athena")
        else:
            session = self.session
            print("Using provided boto3 Session for Athena")

        return session.client("athena")

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        print("Athena validation with session-based authentication")
        # Implement Athena-specific validation logic
        return []


class BigQueryBackend(RemoteBackend):
    def _get_required_auth_fields(self) -> list[str]:
        return ["project_id", "credentials_path"]

    def _create_connection(self) -> Any:
        """Create connection to Google BigQuery."""
        try:
            from google.cloud import bigquery
        except ImportError as e:
            raise ImportError("google-cloud-bigquery is required for BigQueryBackend") from e

        print(f"Connecting to BigQuery project {self.auth_config['project_id']}")
        return bigquery.Client(
            project=self.auth_config["project_id"],
            # In practice, you'd handle credentials properly
        )

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        print(f"BigQuery validation for project {self.auth_config['project_id']}")
        # Implement BigQuery-specific validation logic
        return []


class SnowflakeBackend(RemoteBackend):
    def _get_required_auth_fields(self) -> list[str]:
        return ["user", "password", "account", "warehouse", "database", "schema"]

    def _create_connection(self) -> Any:
        """Create connection to Snowflake."""
        try:
            import snowflake.connector
        except ImportError as e:
            raise ImportError("snowflake-connector-python is required for SnowflakeBackend") from e

        print(f"Connecting to Snowflake account {self.auth_config['account']}")
        return snowflake.connector.connect(
            user=self.auth_config["user"],
            password=self.auth_config["password"],
            account=self.auth_config["account"],
            warehouse=self.auth_config["warehouse"],
            database=self.auth_config["database"],
            schema=self.auth_config["schema"],
        )

    def _close_connection(self) -> None:
        """Close Snowflake connection."""
        if self._connection:
            self._connection.close()

    def validate(self, checks: list[BaseCheck]) -> list[CheckResult]:
        print(f"Snowflake validation for {self.auth_config['database']}.{self.auth_config['schema']}")
        # Implement Snowflake-specific validation logic
        return []
