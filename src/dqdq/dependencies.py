from collections.abc import Sequence
from typing import Optional, TypedDict


class DependencyInfo(TypedDict):
    import_name: str
    package_name: str
    available: bool


DEPENDENCY_REGISTRY: dict[str, DependencyInfo] = {}


def register_dependency(name: str, import_name: str, package_name: Optional[str] = None) -> None:
    """Register a library in the dependency registry."""
    try:
        __import__(import_name)
        DEPENDENCY_REGISTRY[name] = {
            "import_name": import_name,
            "package_name": package_name or name,
            "available": True,
        }
    except ImportError:
        DEPENDENCY_REGISTRY[name] = {
            "import_name": import_name,
            "package_name": package_name or name,
            "available": False,
        }


class DependencyChecker:
    @staticmethod
    def check(dependencies: Sequence[str], component_name: str) -> None:
        """Check if required dependencies are available, raise ImportError if not."""
        # missing = [dep for dep in dependencies if not DEPENDENCY_REGISTRY.get(dep, {}).get("available", False)]

        missing = [
            dep for dep in dependencies if dep not in DEPENDENCY_REGISTRY or not DEPENDENCY_REGISTRY[dep]["available"]
        ]

        if missing:
            libraries = " and ".join(dep.capitalize() if dep == "boto3" else dep for dep in missing)
            packages = " ".join(DEPENDENCY_REGISTRY[dep]["package_name"] for dep in missing)
            verb = "are" if len(missing) > 1 else "is"
            pronoun = "them" if len(missing) > 1 else "it"
            raise ImportError(
                f"{libraries} {verb} not installed. Install {pronoun} with `pip install {packages}` to use {component_name}."
            )


# Register all dependencies
register_dependency("pandas", "pandas")
register_dependency("duckdb", "duckdb")
register_dependency("polars", "polars")
register_dependency("pyspark", "pyspark.sql", "pyspark")
register_dependency("boto3", "boto3")
register_dependency("awswrangler", "awswrangler")
register_dependency("bigquery", "google.cloud.bigquery", "google-cloud-bigquery")
