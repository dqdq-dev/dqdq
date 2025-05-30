from abc import ABC, abstractmethod
from typing import List, Dict, Any, Union, Optional
from dqdq.checks import BaseCheck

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
    
    @abstractmethod
    def setup(self) -> None:
        """Setup backend-specific resources."""
        pass

class DataFrameBackend(Backend):
    """Base class for backends that work with local DataFrames."""
    
    def __init__(self, dfs: Dict[str, Any]):
        """
        Initialize with DataFrames.
        
        Args:
            dfs: Dictionary mapping table names to DataFrame objects
        """
        self.dfs = dfs
        self._validate_dataframes()
    
    def _validate_dataframes(self) -> None:
        """Validate that all provided DataFrames are compatible with this backend."""
        if not isinstance(self.dfs, dict):
            raise TypeError("dfs must be a dictionary")
        
        if not self.dfs:
            raise ValueError("At least one DataFrame must be provided")
        
        # Subclasses will implement specific DataFrame type validation
        self._validate_dataframe_types()
    
    @abstractmethod
    def _validate_dataframe_types(self) -> None:
        """Validate that DataFrames are of the correct type for this backend."""
        pass
    
    def setup(self) -> None:
        """Setup DataFrame backend - already initialized in __init__."""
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

# Updated validation function
def validate_checks(checks: List[BaseCheck], backend: Backend) -> None:
    """
    Validate checks with backend-specific logic.
    
    Args:
        checks: List of checks to validate.
        backend: Backend instance to use.
    
    Raises:
        TypeError: If backend is not a Backend instance.
        ValueError: If table names in checks don't exist in DataFrame backend.
    """
    if not isinstance(backend, Backend):
        raise TypeError(f"Expected a Backend instance, got {type(backend).__name__}")
    
    # For DataFrame backends, validate that all table names in checks exist
    if isinstance(backend, DataFrameBackend):
        _validate_table_names_for_dataframe_backend(checks, backend)
    
    # Setup backend (connection for remote, already done in init for dataframe)
    backend.setup()
    
    try:
        # Let the backend handle validation
        backend.validate(checks)
    finally:
        # Clean up remote connections
        if isinstance(backend, RemoteBackend):
            backend.close()

def _validate_table_names_for_dataframe_backend(checks: List[BaseCheck], backend: DataFrameBackend) -> None:
    """
    Validate that all table names referenced in checks exist in the DataFrame backend.
    
    Args:
        checks: List of checks to validate.
        backend: DataFrame backend instance.
    
    Raises:
        ValueError: If any table name is not found in the backend's DataFrames.
    """
    available_tables = set(backend.get_available_tables())
    
    # Extract table names from checks
    required_tables = set()
    for check in checks:
        # Assuming BaseCheck has a method to get table names it references
        # You'll need to implement this based on your BaseCheck structure
        if hasattr(check, 'get_table_names'):
            required_tables.update(check.get_table_names())
        elif hasattr(check, 'table_name'):
            required_tables.add(check.table_name)
        elif hasattr(check, 'table_names'):
            required_tables.update(check.table_names)
        # Add more patterns as needed based on your BaseCheck implementation
    
    # Check for missing tables
    missing_tables = required_tables - available_tables
    if missing_tables:
        raise ValueError(
            f"The following tables referenced in checks are not available in the DataFrame backend: "
            f"{sorted(missing_tables)}. Available tables: {sorted(available_tables)}"
        )

# Example usage:
if __name__ == "__main__":
    # Mock BaseCheck class for demonstration
    class MockCheck:
        def __init__(self, table_name: str):
            self.table_name = table_name
        
        def get_table_names(self) -> List[str]:
            return [self.table_name]
    
    # DataFrame backends
    import pandas as pd
    
    # Create sample DataFrames
    sample_dfs = {
        "users": pd.DataFrame({"id": [1, 2], "name": ["Alice", "Bob"]}),
        "orders": pd.DataFrame({"user_id": [1, 2], "amount": [100, 200]})
    }
    
    # DataFrame backend usage
    pandas_backend = PandasBackend(dfs=sample_dfs)
    
    # Valid checks - tables exist
    valid_checks = [MockCheck("users"), MockCheck("orders")]
    print("using valud checks")
    validate_checks(valid_checks, pandas_backend)
    
    # This would raise ValueError - table doesn't exist
    try:
        invalid_checks = [MockCheck("users"), MockCheck("nonexistent_table")]
        validate_checks(invalid_checks, pandas_backend)
    except ValueError as e:
        print(f"Expected error: {e}")
    
    # Remote backend usage examples - Session-only authentication
    import boto3
    
    # 1. Default credentials (perfect for Glue jobs, EC2 instances, environment variables)
    athena_default = AthenaBackend()
    
    # 2. Named profile (most common in development)
    session_profile = boto3.Session(profile_name='iamadmin-prod-north')
    athena_profile = AthenaBackend(session=session_profile)

    # 3. Explicit credentials via session
    session_explicit = boto3.Session(
        aws_access_key_id='AKIA...',
        aws_secret_access_key='secret...',
        region_name='us-east-1'
    )
    athena_explicit = AthenaBackend(session=session_explicit)
    
    # 4. Assume role - user handles role assumption
    sts_client = boto3.client('sts')
    assumed_role = sts_client.assume_role(
        RoleArn='arn:aws:iam::123456789012:role/AthenaRole',
        RoleSessionName='my-athena-session'
    )
    credentials = assumed_role['Credentials']
    
    session_with_role = boto3.Session(
        aws_access_key_id=credentials['AccessKeyId'],
        aws_secret_access_key=credentials['SecretAccessKey'],
        aws_session_token=credentials['SessionToken'],
        region_name='us-east-1'
    )
    athena_assume_role = AthenaBackend(session=session_with_role)
    
    # 5. Cross-account with external ID - user handles
    cross_account_role = sts_client.assume_role(
        RoleArn='arn:aws:iam::987654321098:role/CrossAccountRole',
        RoleSessionName='cross-account-session',
        ExternalId='my-external-id'
    )
    cross_credentials = cross_account_role['Credentials']
    
    session_cross_account = boto3.Session(
        aws_access_key_id=cross_credentials['AccessKeyId'],
        aws_secret_access_key=cross_credentials['SecretAccessKey'],
        aws_session_token=cross_credentials['SessionToken']
    )
    athena_cross_account = AthenaBackend(session=session_cross_account)
    
    # 6. Using environment variables with specific region
    session_env_region = boto3.Session(region_name='eu-west-1')
    athena_env_region = AthenaBackend(session=session_env_region)
    
    # 7. Multiple profiles for different environments
    dev_session = boto3.Session(profile_name='dev')
    prod_session = boto3.Session(profile_name='prod')
    
    athena_dev = AthenaBackend(session=dev_session)
    athena_prod = AthenaBackend(session=prod_session)
    
    # Any checks can be passed to remote backends
    validate_checks([MockCheck("any_table")], athena_default)