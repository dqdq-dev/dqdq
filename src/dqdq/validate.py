from typing import Any, Optional
from copy import deepcopy

from .backends.base import Backend, DataFrameBackend, get_backend_by_name
from .checks import BaseCheck, TemplatedCheck
from .results import ValidationResult


def validate(
    checks: list[BaseCheck],
    backend: str | Backend,
    df: Optional[Any] = None,
    dfs: Optional[dict[str, Any]] = None,
    backend_options: Optional[dict[str, Any]] = None,
) -> ValidationResult:
    """Validate data using the specified backend and checks."""
    backend_instance = _resolve_backend(backend, backend_options)
    
    if isinstance(backend_instance, DataFrameBackend):
        resolved_dfs, processed_checks = _prepare_dataframe_validation(
            checks, df, dfs
        )
        backend_instance._check_dataframe_types(resolved_dfs)
        check_results = backend_instance.validate(checks=processed_checks, dfs=resolved_dfs)
    else:
        _ensure_no_dataframe_args_for_non_dataframe_backend(df, dfs)
        _ensure_table_attribute_set(checks=checks)
        check_results = backend_instance.validate(checks=checks)
    
    return ValidationResult(check_results)


def _resolve_backend(backend: str | Backend, backend_options: Optional[dict[str, Any]]) -> Backend:
    """Resolve backend string or instance to a Backend instance."""
    if isinstance(backend, str):
        backend_options = backend_options or {}
        return get_backend_by_name(backend, **backend_options)
    return backend


def _prepare_dataframe_validation(
    checks: list[BaseCheck],
    df: Optional[Any],
    dfs: Optional[dict[str, Any]],
) -> tuple[dict[str, Any], list[BaseCheck]]:
    """Prepare and validate DataFrame inputs and checks."""
    # Validate and resolve DataFrames
    resolved_dfs = _resolve_dataframes(df, dfs)
    
    # Process checks based on whether we have single or multiple DataFrames
    if len(resolved_dfs) == 1:
        processed_checks = _process_single_dataframe_checks(checks)
    else:
        processed_checks = _process_multiple_dataframe_checks(checks, resolved_dfs)
        
    return resolved_dfs, processed_checks


def _ensure_no_dataframe_args_for_non_dataframe_backend(
    df: Optional[Any], 
    dfs: Optional[dict[str, Any]]
) -> None:
    """Ensure DataFrame arguments are not provided for non-DataFrame backends."""
    if df is not None or dfs is not None:
        raise ValueError(
            "DataFrame arguments ('df' or 'dfs') cannot be used with non-DataFrame backends. "
            "Remove the 'df' and 'dfs' parameters when using this backend type."
        )


def _resolve_dataframes(df: Optional[Any], dfs: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Resolve df/dfs arguments into a standardized dict format."""
    # Validate mutual exclusivity
    if df is not None and dfs is not None:
        raise ValueError(
            "Cannot provide both 'df' and 'dfs' parameters. "
            "Use 'df' for a single DataFrame or 'dfs' for multiple named DataFrames."
        )
    
    # Require at least one DataFrame
    if df is None and dfs is None:
        raise ValueError(
            "DataFrame backend requires data. "
            "Provide either 'df' (single DataFrame) or 'dfs' (dict of named DataFrames)."
        )
    
    # Handle single DataFrame case
    if df is not None:
        if isinstance(df, dict):
            raise ValueError(
                "'df' must be a single DataFrame, not a dictionary. "
                "Use 'dfs' parameter to provide multiple named DataFrames."
            )
        return {"df": df}
    
    # Handle multiple DataFrames case
    if not isinstance(dfs, dict):
        raise ValueError(
            "'dfs' must be a dictionary mapping table names to DataFrames. "
            "Example: dfs={'customers': df1, 'orders': df2}"
        )
    
    if len(dfs) < 2:
        raise ValueError(
            "'dfs' must contain at least 2 DataFrames. "
            "Use 'df' parameter for single DataFrame validation."
        )
    
    return dfs


def _process_single_dataframe_checks(checks: list[BaseCheck]) -> list[BaseCheck]:
    """Process checks for single DataFrame validation."""
    processed_checks: list[BaseCheck] = []
    checks_with_table_specified: list[BaseCheck] = []
    
    for check in checks:
        if isinstance(check, TemplatedCheck):
            if check.table is not None:
                checks_with_table_specified.append(check)
            
            # Create a copy with table set to default
            processed_check = deepcopy(check)
            processed_check.table = "df"
            processed_checks.append(processed_check)
        else:
            processed_checks.append(check)
    
    # Warn about unnecessary table specifications
    if checks_with_table_specified:
        check_names = [f"{check.computed_name}" for check in checks_with_table_specified]
        formatted = '\n- '.join(check_names)
        raise ValueError(
            "When validating a single DataFrame, checks should not specify a 'table' parameter, "
            "but the following checks do so:\n"
            f"- {formatted}\n"
            "Remove the 'table' parameter from these checks."
        )
    
    return processed_checks


def _process_multiple_dataframe_checks(
    checks: list[BaseCheck], 
    dfs: dict[str, Any]
) -> list[BaseCheck]:
    """Process and validate checks for multiple DataFrame validation."""
    available_tables = set(dfs.keys())
    missing_table_checks: list[BaseCheck] = []
    invalid_table_checks: list[tuple[BaseCheck, str]] = []
    
    for check in checks:
        if isinstance(check, TemplatedCheck):
            if check.table is None:
                missing_table_checks.append(check)
            elif check.table not in available_tables:
                invalid_table_checks.append((check, check.table))
    
    # Build comprehensive error message
    errors = []
    
    if missing_table_checks:
        check_names = [f"{check.computed_name}" for check in missing_table_checks]
        formatted = '\n- '.join(check_names)
        errors.append(
            "When validating multiple DataFrames, each check must specify which table to validate, "
            "but the following checks are missing table specifications:\n"
            f"- {formatted}\n"
            "Specify the 'table' parameter for these checks."
        )

    if invalid_table_checks:
        invalid_refs = [f"{check.computed_name} references '{table}'" for check, table in invalid_table_checks]
        formatted = '\n- '.join(invalid_refs)
        available_list = "', '".join(sorted(available_tables))
        errors.append(
            "The following checks reference non-existent tables:\n"
            f"- {formatted}\n"
            f"Available tables are: '{available_list}'. "
            "Ensure that the 'table' parameter matches the names in the supplied 'dfs'."
        )
    
    if errors:
        raise ValueError(" ".join(errors))
    
    return checks


# Utility function for testing
def _validate_dataframe_setup(
    df: Optional[Any] = None,
    dfs: Optional[dict[str, Any]] = None
) -> dict[str, Any]:
    """Utility function to test DataFrame resolution logic in isolation."""
    return _resolve_dataframes(df, dfs)


def _ensure_table_attribute_set(checks: list[BaseCheck]) -> None:
    """
    Ensure table attribute is correctly set for TemplatedChecks.
    
    For each TemplatedCheck:
    - If table is not None, ensure it's a non-empty string
    - If table is an empty string or not a string, set it to None
    """
    missing_table_checks: list[BaseCheck] = []
    for check in checks:
        if isinstance(check, TemplatedCheck):
            if check.table is None:
                missing_table_checks.append(check)
    
    errors = []
    if missing_table_checks:
        check_names = [f"{check.computed_name}" for check in missing_table_checks]
        formatted = '\n- '.join(check_names)
        errors.append(
            "When using a TemplatedCheck on a RemoteBackend, each check must specify which table to validate, "
            "but the following checks are missing table specifications:\n"
            f"- {formatted}\n"
            "Specify the 'table' parameter for these checks."
        )

    if errors:
        raise ValueError(" ".join(errors))