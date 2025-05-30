from abc import ABC, abstractmethod
from typing import List, Dict, Any, Union, Optional
from .checks import BaseCheck, SQLCheck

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
    def __init__(self, auth_config: Optional[Dict[str, Any]] = None, **connection_params):
        """
        Initialize Athena backend with flexible authentication.
        
        Args:
            auth_config: Optional authentication configuration. If None, uses default AWS credentials.
            **connection_params: Additional connection parameters like region, s3_staging_dir
        """
        # Handle case where no auth_config is provided (use default AWS credentials)
        if auth_config is None:
            auth_config = {}
        
        # Set required region and s3_staging_dir from connection_params if not in auth_config
        if 'region' not in auth_config and 'region' in connection_params:
            auth_config['region'] = connection_params['region']
        if 's3_staging_dir' not in auth_config and 's3_staging_dir' in connection_params:
            auth_config['s3_staging_dir'] = connection_params['s3_staging_dir']
        
        super().__init__(auth_config, **connection_params)
    
    def _get_required_auth_fields(self) -> List[str]:
        """
        Return required fields based on authentication method.
        For AWS, we're flexible - only region is truly required.
        """
        # Only region is required - s3_staging_dir is optional but recommended
        required = ["region"]
        
        # If explicit credentials are provided, both key and secret are required
        if "aws_access_key_id" in self.auth_config:
            required.extend(["aws_secret_access_key"])
        
        return required
    
    def _create_connection(self) -> Any:
        """Create connection to AWS Athena with flexible authentication."""
        try:
            import boto3
        except ImportError:
            raise ImportError("boto3 is required for AthenaBackend")
        
        region = self.auth_config.get('region', 'us-east-1')
        
        # Build client kwargs
        client_kwargs = {'service_name': 'athena', 'region_name': region}
        
        # Handle different authentication scenarios
        if "aws_access_key_id" in self.auth_config and "aws_secret_access_key" in self.auth_config:
            # Explicit credentials
            client_kwargs.update({
                'aws_access_key_id': self.auth_config['aws_access_key_id'],
                'aws_secret_access_key': self.auth_config['aws_secret_access_key']
            })
            
            # Optional session token for temporary credentials
            if "aws_session_token" in self.auth_config:
                client_kwargs['aws_session_token'] = self.auth_config['aws_session_token']
            
            auth_method = "explicit credentials"
        
        elif "role_arn" in self.auth_config:
            # Assume role authentication
            sts_client = boto3.client('sts', region_name=region)
            
            assume_role_kwargs = {
                'RoleArn': self.auth_config['role_arn'],
                'RoleSessionName': self.auth_config.get('session_name', 'athena-backend-session')
            }
            
            # Optional external ID for cross-account roles
            if "external_id" in self.auth_config:
                assume_role_kwargs['ExternalId'] = self.auth_config['external_id']
            
            response = sts_client.assume_role(**assume_role_kwargs)
            credentials = response['Credentials']
            
            client_kwargs.update({
                'aws_access_key_id': credentials['AccessKeyId'],
                'aws_secret_access_key': credentials['SecretAccessKey'],
                'aws_session_token': credentials['SessionToken']
            })
            
            auth_method = f"assumed role {self.auth_config['role_arn']}"
        
        elif "profile_name" in self.auth_config:
            # Named profile authentication
            session = boto3.Session(profile_name=self.auth_config['profile_name'])
            client = session.client('athena', region_name=region)
            auth_method = f"profile {self.auth_config['profile_name']}"
            
            print(f"Connecting to Athena in region {region} using {auth_method}")
            return client
        
        else:
            # Default credentials (environment, instance profile, etc.)
            auth_method = "default AWS credentials (environment/instance profile/etc.)"
        
        print(f"Connecting to Athena in region {region} using {auth_method}")
        return boto3.client(**client_kwargs)
    
    def validate(self, checks: List[BaseCheck]) -> None:
        region = self.auth_config.get('region', 'us-east-1')
        print(f"Athena validation with connection to {region}")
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
    if isinstance(backend, RemoteBackend):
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
    valid_checks = [MockCheck("users"), MockCheck("orders")]
    invalid_checks = [MockCheck("users"), MockCheck("nonexistent_table")]
    my_checks = [
        SQLCheck(query="select id from users where id > 100")
    ]
    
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
    validate_checks(valid_checks, pandas_backend)
    
    # # This would raise ValueError - table doesn't exist
    # try:
    #     invalid_checks = [MockCheck("users"), MockCheck("nonexistent_table")]
    #     validate_checks(invalid_checks, pandas_backend)
    # except ValueError as e:
    #     print(f"Expected error: {e}")
    
    # # Remote backend usage (no table validation needed)
    
    # # 1. Explicit credentials
    # athena_explicit = AthenaBackend(
    #     auth_config={
    #         "aws_access_key_id": "your_key",
    #         "aws_secret_access_key": "your_secret",
    #         "region": "us-east-1",
    #         "s3_staging_dir": "s3://your-bucket/athena-results/"
    #     }
    # )
    
    # # 2. Assume role
    # athena_assume_role = AthenaBackend(
    #     auth_config={
    #         "role_arn": "arn:aws:iam::123456789012:role/AthenaRole",
    #         "session_name": "my-athena-session",
    #         "region": "us-east-1"
    #     }
    # )
    
    # # 3. Named profile
    # athena_profile = AthenaBackend(
    #     auth_config={
    #         "profile_name": "production",
    #         "region": "us-east-1"
    #     }
    # )
    
    # # 4. Default credentials (Glue job, EC2 instance profile, environment variables, etc.)
    # athena_default = AthenaBackend(
    #     auth_config={"region": "us-east-1"}
    # )
    
    # # 5. Minimal - just region (uses default auth + default region)
    # athena_minimal = AthenaBackend(region="us-east-1")
    
    # # Any checks can be passed to remote backends
    # validate_checks([MockCheck("any_table")], athena_default)