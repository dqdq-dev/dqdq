from .backends import Backend, DataFrameBackend, RemoteBackend
from .checks import BaseCheck, CheckResult, TemplatedCheck, TemplatedMultiCheck


def validate_checks(checks: list[BaseCheck], backend: Backend) -> list[CheckResult]:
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
        _modify_checks_for_single_df_support(checks, backend)
        _validate_specification_multi_df(checks, backend)
        _validate_table_names_for_dataframe_backend(checks, backend)
        results = backend.validate(checks)

    # Setup backend (connection for remote, already done in init for dataframe)
    if isinstance(backend, RemoteBackend):
        backend.setup()

        try:
            backend.validate(checks)
        finally:
            backend.close()

    return results


def _modify_checks_for_single_df_support(checks: list[BaseCheck], backend: DataFrameBackend) -> None:
    if len(backend.dfs) >= 2:
        pass
    else:
        for check in checks:
            if isinstance(check, TemplatedCheck) and check.table is None:
                check.table = "df"


def _validate_table_names_for_dataframe_backend(checks: list[BaseCheck], backend: DataFrameBackend) -> None:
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
        if hasattr(check, "get_table_names"):
            required_tables.update(check.get_table_names())
        elif hasattr(check, "table_name"):
            required_tables.add(check.table_name)
        elif hasattr(check, "table_names"):
            required_tables.update(check.table_names)
        elif hasattr(check, "table"):
            required_tables.add(check.table)
        # Add more patterns as needed based on your BaseCheck implementation

    # Check for missing tables
    missing_tables = required_tables - available_tables
    if missing_tables:
        raise ValueError(
            f"The following tables referenced in checks are not available in the DataFrame backend: "
            f"{sorted(missing_tables)}. Available tables: {sorted(available_tables)}"
        )


def _validate_specification_multi_df(checks: list[BaseCheck], backend: DataFrameBackend) -> None:
    if len(backend.dfs) < 2:
        pass
    else:
        for check in checks:
            if isinstance(check, TemplatedCheck):
                print("dat isn TemplatedCheck")
                if check.table is None:
                    raise ValueError(
                        f"Pre-Validation failed for Check `{check.computed_name}`. You need to supply `table=...` to specify which df to validate when validating multiple dfs"
                    )
            if isinstance(check, TemplatedMultiCheck):
                if check.tables is None:
                    raise ValueError(
                        f"Pre-Validation failed for Check `{check.computed_name}`. You need to set `tables={{...}}` to specify which df to validate when validating multiple dfs"
                    )
