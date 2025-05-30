from abc import ABC, abstractmethod
from typing import List, Dict, Any, Union, Optional
from .checks import CheckResult, BaseCheck, NotNull, SQLCheck

from dataclasses import dataclass
from datetime import datetime
import polars as pl
import duckdb

@dataclass
class QueryResult:
    result: pl.DataFrame
    error_message: Optional[str]
    ts_execution_start: datetime
    ts_execution_end: datetime

class Backend(ABC):
    """Abstract base class for all backends."""
    
    @property
    def backend_type(self) -> str:
        """Return backend type derived from class name."""
        return self.__class__.__name__.replace('Backend', '').lower()
    
    @abstractmethod
    def validate(self, checks: List[BaseCheck]) -> None:
        """Validate checks using backend-specific logic."""
        pass


class DataFrameBackend(Backend):
    """Base class for backends that work with local DataFrames."""

    def __init__(self, dfs: Optional[Dict[str, Any]] = None, df: Optional[Any] = None):
        """
        Initialize with a dictionary of DataFrames or a single DataFrame.

        Args:
            dfs: Dictionary mapping table names to DataFrames
            df: Single DataFrame, which will be assigned a default name "df"
        """
        self._normalize_dfs(df=df, dfs=dfs)
        self._validate_dataframe_types()
    
    def _normalize_dfs(self, dfs: Optional[Dict[str, Any]] = None, df: Optional[Any] = None) -> None:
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
    
    def get_available_tables(self) -> List[str]:
        """Return list of available table names."""
        return list(self.dfs.keys())

class RemoteBackend(Backend):
    """Base class for backends that connect to remote services."""
    
    def __init__(self, auth_config: Dict[str, Any], **connection_params):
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
    def _get_required_auth_fields(self) -> List[str]:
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
    
    def get_available_tables(self) -> List[str]:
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
        except ImportError:
            raise ImportError("polars is required for PolarsBackend")
        
        for name, df in self.dfs.items():
            if not isinstance(df, pl.DataFrame):
                raise TypeError(f"DataFrame '{name}' must be a polars.DataFrame, got {type(df)}")
    
    def validate(self, checks: List[BaseCheck]) -> None:
        print(f"Polars validation with {len(self.dfs)} DataFrames: {list(self.dfs.keys())}")
        # Implement Polars-specific validation logic

class PandasBackend(DataFrameBackend):
    def _validate_dataframe_types(self) -> None:
        """Validate that all DataFrames are Pandas DataFrames."""
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("pandas is required for PandasBackend")
        
        for name, df in self.dfs.items():
            if not isinstance(df, pd.DataFrame):
                raise TypeError(f"DataFrame '{name}' must be a pandas.DataFrame, got {type(df)}")
    
    def validate(self, checks: List[BaseCheck]) -> None:
        print(f"Pandas validation with {len(self.dfs)} DataFrames: {list(self.dfs.keys())}")
        # Implement Pandas-specific validation logic
        for check in checks:
            self.validate_check(check)

    def validate_check(self, check: BaseCheck) -> CheckResult:
        print(f"validating Check: {check.computed_name}")

        rows = pl.DataFrame()

        if isinstance(check,NotNull):
            if check.table is None:
                check.table = "df"
            rows = self.validate_not_null(check.table,
                                   check.columns,
                                   self.dfs)
        if isinstance(check,SQLCheck):
            rows = self.validate_raw_sql(check.query,
                                   self.dfs)
            
        check_result = CheckResult(
            failed_rows = rows
        )

        print(check_result)

        return check_result

    def validate_not_null(self,
                          table: Optional[str],
                          columns: list[str],
                          dfs: dict[str, Any]) -> pl.DataFrame:
        query = "select * "
        return query

    # TODO: sollte glaube nur df zurückliefern
    # QueryResult an anderer Stelle zusammenbauen
    def execute_duckdb_query(self, query: str, dfs: dict[str, Any]) -> QueryResult:
        conn = duckdb.connect()
        ts_start = datetime.now()
        try:
            for df_name, df in dfs.items():
                conn.register(df_name, df)
            result = conn.execute(query).pl()
            ts_end = datetime.now()
            return QueryResult(
                result=result,
                error_message=None,
                ts_execution_start=ts_start,
                ts_execution_end=ts_end,
            )
        except Exception as e:
            ts_end = datetime.now()
            return QueryResult(
                result=pl.DataFrame(),
                error_message=str(e),
                ts_execution_start=ts_start,
                ts_execution_end=ts_end,
            )
        finally:
            conn.close()


    def validate_raw_sql(self,
                        query: str,
                        dfs: dict[str, Any]):
        result = self.execute_duckdb_query(query=query, dfs = dfs)
        return result.result # TODO: refactor. QueryResult???

class PySparkBackend(DataFrameBackend):
    def _validate_dataframe_types(self) -> None:
        """Validate that all DataFrames are PySpark DataFrames."""
        try:
            from pyspark.sql import DataFrame as SparkDataFrame
        except ImportError:
            raise ImportError("pyspark is required for PySparkBackend")
        
        for name, df in self.dfs.items():
            if not isinstance(df, SparkDataFrame):
                raise TypeError(f"DataFrame '{name}' must be a pyspark.sql.DataFrame, got {type(df)}")
    
    def validate(self, checks: List[BaseCheck]) -> None:
        print(f"PySpark validation with {len(self.dfs)} DataFrames: {list(self.dfs.keys())}")
        # Implement PySpark-specific validation logic

# Remote Backend Implementations
class AthenaBackend(RemoteBackend):
    def __init__(self, session: Optional[Any] = None, **connection_params):
        """
        Initialize Athena backend.
        
        Args:
            session: boto3.Session instance, or None for default session
            **connection_params: Additional parameters like s3_staging_dir, region
        """
        # For Athena, we don't need traditional auth_config - user handles authentication via session
        super().__init__(auth_config={}, **connection_params)
        self.session = session
    
    def _get_required_auth_fields(self) -> List[str]:
        """No required auth fields - user handles authentication via session."""
        return []
    
    def _create_connection(self) -> Any:
        """Create Athena client from session."""
        try:
            import boto3
        except ImportError:
            raise ImportError("boto3 is required for AthenaBackend")
        
        if self.session is None:
            # Use default session (respects environment variables, IAM roles, etc.)
            session = boto3.Session()
            print("Using default AWS session for Athena")
        else:
            session = self.session
            print("Using provided boto3 Session for Athena")
        
        return session.client('athena')
    
    def validate(self, checks: List[BaseCheck]) -> None:
        print("Athena validation with session-based authentication")
        # Implement Athena-specific validation logic

class BigQueryBackend(RemoteBackend):
    def _get_required_auth_fields(self) -> List[str]:
        return ["project_id", "credentials_path"]
    
    def _create_connection(self) -> Any:
        """Create connection to Google BigQuery."""
        try:
            from google.cloud import bigquery
        except ImportError:
            raise ImportError("google-cloud-bigquery is required for BigQueryBackend")
        
        print(f"Connecting to BigQuery project {self.auth_config['project_id']}")
        return bigquery.Client(
            project=self.auth_config['project_id'],
            # In practice, you'd handle credentials properly
        )
    
    def validate(self, checks: List[BaseCheck]) -> None:
        print(f"BigQuery validation for project {self.auth_config['project_id']}")
        # Implement BigQuery-specific validation logic

class SnowflakeBackend(RemoteBackend):
    def _get_required_auth_fields(self) -> List[str]:
        return ["user", "password", "account", "warehouse", "database", "schema"]
    
    def _create_connection(self) -> Any:
        """Create connection to Snowflake."""
        try:
            import snowflake.connector
        except ImportError:
            raise ImportError("snowflake-connector-python is required for SnowflakeBackend")
        
        print(f"Connecting to Snowflake account {self.auth_config['account']}")
        return snowflake.connector.connect(
            user=self.auth_config['user'],
            password=self.auth_config['password'],
            account=self.auth_config['account'],
            warehouse=self.auth_config['warehouse'],
            database=self.auth_config['database'],
            schema=self.auth_config['schema']
        )
    
    def _close_connection(self) -> None:
        """Close Snowflake connection."""
        if self._connection:
            self._connection.close()
    
    def validate(self, checks: List[BaseCheck]) -> None:
        print(f"Snowflake validation for {self.auth_config['database']}.{self.auth_config['schema']}")
        # Implement Snowflake-specific validation logic
