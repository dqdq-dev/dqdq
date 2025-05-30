from abc import ABC, abstractmethod
from typing import List, Dict, Any, Union, Optional
from .checks import BaseCheck, TemplatedCheck, TemplatedMultiCheck
from .backends import Backend, DataFrameBackend, RemoteBackend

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
        _validate_specification_multi_df(checks, backend)
        backend.validate(checks)
    
    # Setup backend (connection for remote, already done in init for dataframe)   
    if isinstance(backend, RemoteBackend):
        backend.setup()

        try:
            backend.validate(checks)
        finally:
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

def _validate_specification_multi_df(checks: List[BaseCheck], backend: DataFrameBackend) -> None:
    if len(backend.dfs) < 2:
        pass

    if len(backend.dfs) > 2:
        for check in checks:
            if isinstance(check, TemplatedCheck):
                if check.table is None:
                    raise ValueError("need to specify which df when validating multiple dfs")
            if isinstance(check, TemplatedMultiCheck):
                if check.tables is None:
                    raise ValueError("need to specify which df when validating multiple dfs")