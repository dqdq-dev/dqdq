from abc import ABC, abstractmethod
from typing import Any

import sqlparse

from ..checks import BaseCheck


class Backend(ABC):
    @abstractmethod
    def validate(self, checks: list[BaseCheck], dfs: dict[str, Any] | None = None) -> list[Any]:
        pass

    def format_sql(self, query: str) -> str:
        return str(sqlparse.format(query, reindent=True, keyword_case="upper"))


class DataFrameBackend(Backend):
    pass

    def _check_dataframe_types(self) -> bool:
        return True


def get_backend_by_name(name: str, **kwargs) -> Backend:
    name = name.lower()

    def ensure_required(cls):
        missing = [k for k in getattr(cls, "REQUIRED_OPTIONS", []) if k not in kwargs]
        if missing:
            raise ValueError(
                f"{cls.__name__} requires the following options in `backend_options`: {', '.join(missing)}"
            )

    try:
        if name == "pandas":
            try:
                import pandas  # noqa: F401
            except ImportError:
                raise ImportError(
                    "PandasBackend requires `pandas`. Install it before using this backend, either directly or via `dqdq[pandas]`."
                )
            from .pandas_backend import PandasBackend

            return PandasBackend()

        elif name == "polars":
            try:
                import polars  # noqa: F401
            except ImportError:
                raise ImportError(
                    "PolarsBackend requires `polars`. Install it before using this backend, either directly or via `dqdq[polars]`."
                )
            from .polars_backend import PolarsBackend

            return PolarsBackend()

        elif name == "pyspark":
            try:
                import pyspark  # noqa: F401
            except ImportError:
                raise ImportError(
                    "PySparkBackend requires `pyspark`. Install it before using this backend, either directly or via `dqdq[pyspark]`."
                )
            from .pyspark_backend import PySparkBackend

            ensure_required(PySparkBackend)
            return PySparkBackend(**kwargs)

        elif name == "athena":
            try:
                import boto3  # noqa: F401
            except ImportError:
                raise ImportError(
                    "AthenaBackend requires `boto3`. Install it before using this backend, either directly or via `dqdq[athena]`."
                )

            try:
                import awswrangler as wr  # noqa: F401
            except ImportError:
                raise ImportError(
                    "AthenaBackend requires `awswrangler`. Install it before using this backend, either directly or via `dqdq[athena]`."
                )

            from .athena_backend import AthenaBackend

            ensure_required(AthenaBackend)
            return AthenaBackend(**kwargs)

        else:
            raise ValueError(f"Unknown backend '{name}'")

    except ImportError as e:
        raise RuntimeError(f"Backend '{name}' could not be initialized: {e}") from e
