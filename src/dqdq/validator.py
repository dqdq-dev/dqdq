from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Optional

from typeguard import typechecked

from .backends import Backend, DataFrameBackend, RemoteBackend
from .checks import BaseCheck, IsInCheck, NotNull, RangeCheck, SQLCheck, UniquenessCheck
from .internal_validation import validate_check
from .results import CheckResult, CheckResultStatus, ValidationRunResult


def resolve_dataframes(df: Optional[Any], dfs: Optional[dict[str, Any]]) -> dict[str, Any]:
    if (df is not None and dfs is not None) or (df is None and dfs is None):
        raise ValueError(
            "Invalid configuration. Provide either a single DataFrame using `df=...` "
            "or a dictionary using `dfs={'users': df_users, ...}`, but not both or neither."
        )

    if df is not None:
        if isinstance(df, dict):
            raise TypeError("`df` must be a single DataFrame, not a dictionary.")
        return {"df": df}

    if not isinstance(dfs, dict):
        raise TypeError(f"`dfs` must be a dictionary of named DataFrames, got {type(dfs).__name__}")
    if not dfs:
        raise ValueError("`dfs` must contain at least one named DataFrame.")
    return dfs


def validate_df_types(backend: Backend, dfs: dict[str, Any]) -> None:
    backend_type_name = type(backend).__name__

    for name, df in dfs.items():
        mod, _type = type(df).__module__, type(df).__name__

        if backend_type_name == "PolarsBackend":
            if not (mod.startswith("polars") and _type == "DataFrame"):
                raise TypeError(f"{name}: expected polars.DataFrame, got {type(df)}")
        elif backend_type_name == "PandasBackend":
            if not (mod.startswith("pandas") and _type == "DataFrame"):
                raise TypeError(f"{name}: expected pandas.DataFrame, got {type(df)}")
        elif backend_type_name == "PySparkBackend":  # noqa: SIM102
            if not (mod == "pyspark.sql.dataframe" and _type == "DataFrame"):
                raise TypeError(f"{name}: expected pyspark.sql.DataFrame, got {type(df)}")
        # Add additional backends as needed


def validate_backend_compat(backend: Backend, dfs: dict[str, Any]) -> None:
    if isinstance(backend, RemoteBackend) and dfs:
        raise ValueError(
            f"Remote backend {type(backend).__name__} does not accept local DataFrames. "
            "Use remote table names in checks instead."
        )
    if isinstance(backend, DataFrameBackend) and not dfs:
        raise ValueError(f"Local backend {type(backend).__name__} requires at least one DataFrame.")


def validate_all_checks(checks: list[BaseCheck], dfs: dict[str, Any], backend: Backend) -> None:
    errors = []
    for check in checks:
        try:
            print("validating a check")
            validate_check(check, dfs, backend)
        except ValueError as e:
            errors.append(f"Check '{check.name}' failed: {e}")
    if errors:
        raise ValueError("One or more checks are invalid:\n- " + "\n- ".join(errors))


@typechecked
@dataclass(frozen=True)
class Validator:
    backend: Backend
    checks: list[BaseCheck]
    df: Optional[Any] = None
    dfs: Optional[dict[str, Any]] = None
    name: Optional[str] = None

    dataframes: MappingProxyType = field(init=False)

    def __post_init__(self) -> None:
        resolved_dfs = resolve_dataframes(self.df, self.dfs)
        validate_df_types(self.backend, resolved_dfs)
        validate_backend_compat(self.backend, resolved_dfs)
        validate_all_checks(self.checks, resolved_dfs, self.backend)
        object.__setattr__(self, "dataframes", MappingProxyType(resolved_dfs))

    def run(self) -> ValidationRunResult:
        results = []

        for check in self.checks:
            table_name = check.table
            df = self.dataframes.get(table_name) if table_name else None

            if isinstance(check, UniquenessCheck):
                result = self.backend.run_uniqueness_check(check, df, table_name)
            elif isinstance(check, RangeCheck):
                result = self.backend.run_range_check(check, df, table_name)
            elif isinstance(check, SQLCheck):
                result = self.backend.run_sql_check(check, self.dataframes)
            elif isinstance(check, IsInCheck):
                result = self.backend.run_isin_check(check, self.dataframes, table_name)
            elif isinstance(check, NotNull):
                result = self.backend.run_not_null_check(check, df, table_name)
            else:
                result = CheckResult(
                    check,
                    CheckResultStatus.EXECUTION_ERROR,
                    None,
                    "Undefined Checktype",
                    datetime.now(),
                    datetime.now(),
                )

            results.append(result)

        return ValidationRunResult(results)
