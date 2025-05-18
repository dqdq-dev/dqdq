from typing import Dict, Any
from .checks import BaseCheck, SQLCheck
from .backends import DataFrameBackend

def validate_check(check: BaseCheck, dfs: Dict[str, Any], backend: Any) -> None:
    """Validate a check's attributes against registered DataFrames and backend."""
    if isinstance(check, SQLCheck):
        return  # SQLCheck uses query-based table names, no table validation needed

    if not check.table:
        raise ValueError(
            f"Check '{check.get_name()}' is missing a 'table' attribute, required for all checks except SQLCheck. "
            f"Specify the target table, e.g., {check.__class__.__name__}(..., table='df')."
        )

    if isinstance(backend, DataFrameBackend):
        if check.table not in dfs:
            raise ValueError(
                f"Check '{check.get_name()}' specifies table '{check.table}', which is not found in registered DataFrames: {list(dfs.keys())}. "
                "Ensure the table name matches a DataFrame name provided in on_data()."
            )
    