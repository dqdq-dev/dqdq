from abc import ABC, abstractmethod
from typing import Any

from dqdq.functional.checks import BaseCheck

class Backend(ABC):
    @abstractmethod
    def validate(self, checks: list[BaseCheck], dfs: dict[str, Any] | None = None) -> list[Any]:
        pass

class DataFrameBackend(Backend):
    pass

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
                raise ImportError("PandasBackend requires `pandas`. Install it with: pip install pandas")
            from dqdq.functional.backends.pandas_backend import PandasBackend
            return PandasBackend()

        elif name == "polars":
            try:
                import polars  # noqa: F401
            except ImportError:
                raise ImportError("PolarsBackend requires `polars`. Install it with: pip install polars")
            from dqdq.functional.backends.polars_backend import PolarsBackend
            return PolarsBackend()

        elif name == "pyspark":
            try:
                import pyspark  # noqa: F401
            except ImportError:
                raise ImportError("PySparkBackend requires `pyspark`. Install it with: pip install pyspark")
            from dqdq.functional.backends.pyspark_backend import PySparkBackend
            ensure_required(PySparkBackend)
            return PySparkBackend(**kwargs)

        elif name == "athena":
            try:
                import boto3  # noqa: F401
            except ImportError:
                raise ImportError("AthenaBackend requires `boto3`. Install it with: pip install boto3")
            
            try:
                import awswrangler as wr  # noqa: F401
            except ImportError:
                raise ImportError("AthenaBackend requires `awswrangler`. Install it with: pip install awswrangler")
            
            from dqdq.functional.backends.athena_backend import AthenaBackend
            ensure_required(AthenaBackend)
            return AthenaBackend(**kwargs)

        else:
            raise ValueError(f"Unknown backend '{name}'")

    except ImportError as e:
        raise RuntimeError(f"Backend '{name}' could not be initialized: {e}") from e

