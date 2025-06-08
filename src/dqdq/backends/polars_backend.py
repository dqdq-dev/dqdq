import polars as pl

from ..results import SpecificCheckResult
from .base_dataframe_backend import BaseDataFrameBackend, DuckDBMixin


class PolarsBackend(BaseDataFrameBackend, DuckDBMixin):
    """Polars backend using native Polars operations where beneficial."""
    
    def _run_not_null(self, df: pl.DataFrame, column: str) -> SpecificCheckResult:
        """Use native Polars filtering for null checks."""
        df_result = None
        error_message = None
        try:
            df_result = df.filter(pl.col(column).is_null())
        except Exception:
            import traceback
            error_message = traceback.format_exc()

        return SpecificCheckResult(df_result=df_result, error_message=error_message, details=None)


    def _check_dataframe_types(self, dfs: dict[str, pl.DataFrame]) -> None:
        for name, df in dfs.items():
            if not isinstance(df, pl.DataFrame):
                raise TypeError(f"DataFrame for '{name}' is not a Polars DataFrame (got {type(df).__name__})")