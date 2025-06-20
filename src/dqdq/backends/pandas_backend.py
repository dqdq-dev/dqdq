import pandas as pd
import polars as pl

from ..results import SpecificCheckResult
from .base_dataframe_backend import BaseDataFrameBackend


class PandasBackend(BaseDataFrameBackend):
    """Pandas backend that converts results to Polars for consistency."""

    def _run_not_null(self, df: pd.DataFrame, column: str) -> SpecificCheckResult:
        """Use pandas filtering for null checks, convert result to Polars."""
        df_result = None
        error_message = None
        try:
            # Filter for null values
            pandas_result = df[df[column].isnull()]

            # Convert to Polars for consistent return type
            df_result = pl.from_pandas(pandas_result)
        except Exception:
            import traceback

            error_message = traceback.format_exc()

        return SpecificCheckResult(
            df_result=df_result,  # ty: ignore[invalid-argument-type]
            error_message=error_message,
            details=None,
        )

    def _check_dataframe_types(self, dfs: dict[str, pd.DataFrame]) -> None:
        for name, df in dfs.items():
            if not isinstance(df, pd.DataFrame):
                raise TypeError(f"DataFrame for '{name}' is not a Pandas DataFrame (got {type(df).__name__})")
