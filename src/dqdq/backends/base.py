from abc import ABC, abstractmethod
from typing import Any

import sqlparse

from ..checks import BaseCheck


class Backend(ABC):
    @abstractmethod
    def validate(self, checks: list[BaseCheck], *args: Any, **kwargs: Any) -> list[Any]:
        """
        Validate checks. Subclasses can define their own specific parameters.

        Args:
            checks: List of checks to validate
            *args: Additional positional arguments (implementation-specific)
            **kwargs: Additional keyword arguments (implementation-specific)

        Returns:
            List of validation results
        """
        pass

    def format_sql(self, query: str) -> str:
        return str(sqlparse.format(query, reindent=True, keyword_case="upper"))


class DataFrameBackend(Backend):
    pass

    def _check_dataframe_types(self, dfs: dict[str, Any]) -> None:
        pass


def get_backend_by_name(name: str, **kwargs: Any) -> Backend:  # noqa: C901
    name = name.lower()

    def ensure_required(cls: type) -> None:
        missing = [k for k in getattr(cls, "REQUIRED_OPTIONS", []) if k not in kwargs]
        if missing:
            raise ValueError(
                f"{cls.__name__} requires the following options in `backend_options`: {', '.join(missing)}"
            )

    try:
        if name == "pandas":
            try:
                import pandas  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "PandasBackend requires `pandas`. Install it before using this backend, either directly or via `dqdq[pandas]`."
                ) from err
            from .pandas_backend import PandasBackend

            return PandasBackend()

        elif name == "polars":
            try:
                import polars  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "PolarsBackend requires `polars`. Install it before using this backend, either directly or via `dqdq[polars]`."
                ) from err
            from .polars_backend import PolarsBackend

            return PolarsBackend()

        elif name == "pyspark":
            try:
                import pyspark  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "PySparkBackend requires `pyspark`. Install it before using this backend, either directly or via `dqdq[pyspark]`."
                ) from err
            from .pyspark_backend import PySparkBackend

            ensure_required(PySparkBackend)
            return PySparkBackend(spark=kwargs["spark"])

        elif name == "athena":
            try:
                import boto3  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "AthenaBackend requires `boto3`. Install it before using this backend, either directly or via `dqdq[athena]`."
                ) from err

            try:
                import awswrangler as wr  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "AthenaBackend requires `awswrangler`. Install it before using this backend, either directly or via `dqdq[athena]`."
                ) from err

            from .athena_backend import AthenaBackend

            ensure_required(AthenaBackend)
            return AthenaBackend(**kwargs)

        elif name == "bigquery":
            try:
                from google.cloud import bigquery  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "BigQueryBackend requires `google-cloud-bigquery`. Install it before using this backend, either directly or via `dqdq[gcp]`."
                ) from err

            from .bigquery_backend import BigQueryBackend

            ensure_required(BigQueryBackend)
            return BigQueryBackend(project_id=kwargs["project_id"])

        elif name == "snowflake":
            try:
                import snowflake.connector  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "SnowflakeBackend requires `snowflake-connector-python`. Install it before using this backend, either directly or via `dqdq[snowflake]`."
                ) from err

            from .snowflake_backend import SnowflakeBackend

            ensure_required(SnowflakeBackend)
            return SnowflakeBackend(account=kwargs["account"], user=kwargs["user"])

        elif name == "trino":
            try:
                import trino  # noqa: F401
            except ImportError as err:
                raise ImportError(
                    "TrinoBackend requires `trino`. Install it before using this backend, either directly or via `dqdq[trino]`."
                ) from err

            from .trino_backend import TrinoBackend

            ensure_required(TrinoBackend)
            return TrinoBackend(host=kwargs["host"])

        else:
            raise ValueError(f"Unknown backend '{name}'")

    except ImportError as e:
        raise RuntimeError(f"Backend '{name}' could not be initialized: {e}") from e
