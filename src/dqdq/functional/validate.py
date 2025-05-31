from typing import Any, Optional
from dqdq.functional.backends.base import Backend, DataFrameBackend, get_backend_by_name
from dqdq.functional.checks import BaseCheck, TemplatedCheck
from dqdq.functional.results import ValidationResult

def validate(
    checks: list[BaseCheck],
    backend: str | Backend,
    dfs: Optional[dict[str, Any]] | Any = None,
    backend_options: Optional[dict[str, Any]] = None,
) -> ValidationResult:
    if isinstance(backend, str):
        backend_options = backend_options or {}
        backend_instance = get_backend_by_name(backend, **backend_options)
    else:
        backend_instance = backend

    if dfs is not None and not isinstance(dfs, dict):
        dfs = {"default_df": dfs}  # Normalize to dict

    if isinstance(backend_instance, DataFrameBackend):
        _validate_specification(checks, dfs)
        _validate_table_names_for_dataframe_backend(checks, dfs)

    print("got dfs:")
    print(dfs)
    print("got backend_instance:")
    print(backend_instance)

    check_results = backend_instance.validate(checks=checks, dfs=dfs)
    return ValidationResult(check_results)

def _validate_table_names_for_dataframe_backend(checks: list[BaseCheck], dfs: dict[str, Any]) -> None:
    """
    Validate that all table names referenced in checks exist in the DataFrame backend.

    Args:
        checks: List of checks to validate.
        backend: DataFrame backend instance.

    Raises:
        ValueError: If any table name is not found in the backend's DataFrames.
    """
    available_tables = set(dfs)

    # Extract table names from checks
    required_tables = set()
    for check in checks:
        if isinstance(check, TemplatedCheck):
            required_tables.add(check.table)

    # Check for missing tables
    missing_tables = required_tables - available_tables
    if missing_tables:
        raise ValueError(
            f"The following tables referenced in checks are not available in the DataFrame backend: "
            f"{sorted(missing_tables)}. Available tables: {sorted(available_tables)}"
        )

def _validate_specification(checks: list[BaseCheck], dfs: dict[str, Any]) -> None:
    if len(dfs) < 2:
        pass
    else:
        for check in checks:
            if isinstance(check, TemplatedCheck):
                print("dat isn TemplatedCheck")
                if check.table is None:
                    raise ValueError(
                        f"Pre-Validation failed for Check `{check.computed_name}`. You need to supply `table=...` to specify which df to validate when validating multiple dfs"
                    )