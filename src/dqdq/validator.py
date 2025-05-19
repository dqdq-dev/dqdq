from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Dict, Optional, Tuple

from typeguard import typechecked

from .backends import Backend, RemoteBackend, DataFrameBackend
from .checks import BaseCheck, IsInCheck, RangeCheck, SQLCheck, UniquenessCheck
from .internal_validation import validate_check
from .results import CheckResult, ValidationResults


@typechecked
@dataclass(frozen=True)
class Validator:
    backend: Backend
    df: Optional[Any] = None
    dfs: Optional[Dict[str, Any]] = None
    checks: Tuple[BaseCheck, ...] = field(default_factory=tuple)

    dataframes: MappingProxyType = field(init=False)

    def __post_init__(self):
        # Enforce that exactly one of df or dfs is given
        if (self.df is not None and self.dfs is not None) or (self.df is None and self.dfs is None):
            raise ValueError(
                "Invalid configuration. You must provide either a single DataFrame using `df=...` "
                "or a dictionary of named DataFrames using `dfs={'users': df_users, ...}`, but not both or neither."
            )

        # Handle df case
        if self.df is not None:
            if isinstance(self.df, dict):
                raise TypeError(
                    "Invalid configuration. Parameter `df` must be a single DataFrame, not a dictionary. "
                    "Alternatively you could use `dfs={'users': df_users, ...}`."
                )
            self._validate_df_type(self.df)
            resolved_dfs = {"df": self.df}

        # Handle dfs case
        else:
            if not isinstance(self.dfs, dict):
                raise TypeError(
                    "Invalid configuration. Parameter `dfs` must be a dictionary of named DataFrames. "
                    "Example: `dfs={'users': df_users, ...}`. "
                    f"Instead received type: {type(self.dfs).__name__}. "
                )
            if not self.dfs:
                raise ValueError(
                    "Invalid configuration. Parameter `dfs` must contain at least one named DataFrame. "
                    "Example: `dfs={'users': df_users, ...}`."
                )
            for name, df in self.dfs.items():
                self._validate_df_type(df)
            resolved_dfs = self.dfs

        # Block local DataFrames with remote backends
        if isinstance(self.backend, RemoteBackend) and resolved_dfs:
            raise ValueError(
                "Invalid configuration. Remote backends like "
                f"`{type(self.backend).__name__}` do not accept local DataFrames. "
                "Use remote table names in checks instead. Example:\n"
                "`UniquenessCheck(columns='id', table='schema.users')`"
            )

        # Local backends must receive at least one DataFrame
        if isinstance(self.backend, DataFrameBackend) and not resolved_dfs:
            raise ValueError(
                "Invalid configuration. Local backends like "
                f"`{type(self.backend).__name__}` require at least one DataFrame. "
                "Example: `Validator(backend=..., df=df_users)` "
                "or `Validator(backend=..., dfs={'users': df_users})`"
            )

        # Validate checks at init time
        errors = []
        for check in self.checks:
            try:
                validate_check(check, resolved_dfs, self.backend)
            except ValueError as e:
                errors.append(f"Check '{check.get_name()}' failed: {e}")
        if errors:
            raise ValueError("One or more checks are invalid:\n- " + "\n- ".join(errors))

        # Make final dataframes mapping immutable
        object.__setattr__(self, "dataframes", MappingProxyType(resolved_dfs))

    def _validate_df_type(self, df: Any) -> None:
        backend_type_name = type(self.backend).__name__

        if backend_type_name == "PolarsBackend":
            if not (type(df).__module__.startswith("polars") and type(df).__name__ == "DataFrame"):
                raise TypeError(
                    "Invalid DataFrame type for PolarsBackend. Expected a Polars DataFrame (polars.DataFrame), "
                    f"but got {type(df)}."
                )

        elif backend_type_name == "PandasBackend":
            if not (type(df).__module__.startswith("pandas") and type(df).__name__ == "DataFrame"):
                raise TypeError(
                    "Invalid DataFrame type for PandasBackend. Expected a Pandas DataFrame (pandas.DataFrame), "
                    f"but got {type(df)}."
                )

        elif backend_type_name == "PySparkBackend":
            if not (type(df).__module__ == "pyspark.sql.dataframe" and type(df).__name__ == "DataFrame"):
                raise TypeError(
                    "Invalid DataFrame type for PySparkBackend. Expected a PySpark DataFrame (pyspark.sql.DataFrame), "
                    f"but got {type(df)}."
                )

        # Add other backend type checks here if needed

    def run(self) -> ValidationResults:
        results = []

        for check in self.checks:
            table_name = check.get_table()
            df = self.dataframes.get(table_name) if table_name else None

            if isinstance(check, UniquenessCheck):
                result = self.backend.run_uniqueness_check(check, df, table_name)
            elif isinstance(check, RangeCheck):
                result = self.backend.run_range_check(check, df, table_name)
            elif isinstance(check, SQLCheck):
                result = self.backend.run_sql_check(check, self.dataframes, table_name)
            elif isinstance(check, IsInCheck):
                result = self.backend.run_isin_check(check, self.dataframes, table_name)
            else:
                result = CheckResult(check.get_name(), False, "Unknown check type")

            results.append(result)

        return ValidationResults(results)
