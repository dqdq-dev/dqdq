from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Optional

from typeguard import typechecked

from .backends import Backend, DataFrameBackend, RemoteBackend
from .checks import BaseCheck, IsInCheck, NotNull, RangeCheck, SQLCheck, UniquenessCheck
from .internal_validation import validate_check
from .results import CheckResult, CheckResultStatus, ValidationRunResult


def _validate_df_arguments(df: Optional[Any], dfs: Optional[dict[str, Any]]) -> None:
    if (df is not None and dfs is not None) or (df is None and dfs is None):
        raise ValueError(
            "Invalid configuration. Provide either a single DataFrame using `df=...` "
            "or a dictionary using `dfs={'users': df_users, ...}`, but not both or neither."
        )

    if (df is not None) and isinstance(df, dict):
        raise TypeError("`df` must be a single DataFrame, not a dictionary.")

    if (dfs is not None) and not isinstance(dfs, dict):
        raise TypeError(f"`dfs` must be a dictionary of named DataFrames, got {type(dfs).__name__}")
    
    if (dfs is not None) and len(dfs) < 1:
        raise ValueError("`dfs` must contain at least one named DataFrame.")


def _resolve_dataframes(df: Optional[Any], dfs: Optional[dict[str, Any]]) -> dict[str, Any]:
    if dfs is not None:
        return dfs
    else:
        return {"df": df}


# def _validate_df_types(backend: Backend, dfs: dict[str, Any]) -> None:
#     backend_type_name = type(backend).__name__

#     for name, df in dfs.items():
#         mod, _type = type(df).__module__, type(df).__name__

#         if backend_type_name == "PolarsBackend":
#             if not (mod.startswith("polars") and _type == "DataFrame"):
#                 raise TypeError(f"{name}: expected polars.DataFrame, got {type(df)}")
#         elif backend_type_name == "PandasBackend":
#             if not (mod.startswith("pandas") and _type == "DataFrame"):
#                 raise TypeError(f"{name}: expected pandas.DataFrame, got {type(df)}")
#         elif backend_type_name == "PySparkBackend":  # noqa: SIM102
#             if not (mod == "pyspark.sql.dataframe" and _type == "DataFrame"):
#                 raise TypeError(f"{name}: expected pyspark.sql.DataFrame, got {type(df)}")
#         # Add additional backends as needed

def _validate_df_types(backend: Backend, dfs: dict[str, Any]) -> None:
    for name, df in dfs.items():
        try:
            backend.validate_dataframe(df)
        except TypeError as e:
            raise TypeError(f"{name}: {e}")

def _validate_backend_compat(backend: Backend, dfs: dict[str, Any]) -> None:
    if isinstance(backend, RemoteBackend) and dfs:
        raise ValueError(
            f"Remote backend {type(backend).__name__} does not accept local DataFrames. "
            "Use remote table names in checks instead."
        )
    if isinstance(backend, DataFrameBackend) and not dfs:
        raise ValueError(f"Local backend {type(backend).__name__} requires at least one DataFrame.")


def _validate_all_checks(checks: list[BaseCheck], dfs: dict[str, Any], backend: Backend) -> None:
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
        _validate_df_arguments(self.df, self.dfs)
        dfs_dict = _resolve_dataframes(self.df, self.dfs)
        _validate_df_types(self.backend, dfs_dict)
        _validate_backend_compat(self.backend, dfs_dict)
        _validate_all_checks(self.checks, dfs_dict, self.backend)
        object.__setattr__(self, "dataframes", MappingProxyType(dfs_dict))


    def run(self) -> ValidationRunResult:
        dispatch_map = {
            SQLCheck: lambda check: self.backend.run_sql_check(check, self.dataframes),
            UniquenessCheck: lambda check: self.backend.run_uniqueness_check(check, self.dataframes.get(check.table), check.table),
            RangeCheck: lambda check: self.backend.run_range_check(check, self.dataframes.get(check.table), check.table),
            IsInCheck: lambda check: self.backend.run_isin_check(check, self.dataframes, check.table),
            NotNull: lambda check: self.backend.run_not_null_check(check, self.dataframes.get(check.table), check.table),
        }

        results = []
        for check in self.checks:
            handler = dispatch_map.get(type(check))
            if handler:
                result = handler(check)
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


    def run(self) -> ValidationRunResult:
        results = []

        for check in self.checks:
            if isinstance(check, SQLCheck):
                result = self.backend.run_sql_check(check, self.dataframes)
            elif isinstance(check, UniquenessCheck):
                table_name = check.table
                df = self.dataframes.get(table_name)
                result = self.backend.run_uniqueness_check(check, df, table_name)
            elif isinstance(check, RangeCheck):
                table_name = check.table
                df = self.dataframes.get(table_name)
                result = self.backend.run_range_check(check, df, table_name)
            elif isinstance(check, IsInCheck):
                table_name = check.table
                result = self.backend.run_isin_check(check, self.dataframes, table_name)
            elif isinstance(check, NotNull):
                table_name = check.table
                df = self.dataframes.get(table_name)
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
