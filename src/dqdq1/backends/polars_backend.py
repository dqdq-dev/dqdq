from .base_backend import DataFrameBackend

class PolarsBackend(DataFrameBackend):
    def _run_check(self, check, dataframes):
        if hasattr(check, "handle_polars"):
            return check.handle_polars(dataframes)
        else:
            raise NotImplementedError
    