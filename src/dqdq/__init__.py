"""
DQDQ - Data Quality Checks Library

A flexible library for data quality validation across multiple DataFrame backends.
"""

from .check_result import CheckResult, CheckResultStatus
from .checks import (
    BaseCheck,
    IsBetween,
    IsIn,
    NotNull,
    NotNullAnd,
    NotNullOr,
    PythonCheck,
    SeverityLevel,
    SQLCheck,
    TemplatedCheck,
    Unique,
    UniqueAll,
    UniqueAllExcept,
)
from .results import ValidationResult
from .validate import validate

__all__ = [
    # Core validation
    "validate",
    "ValidationResult",
    "CheckResult",
    "CheckResultStatus",
    # Check classes
    "BaseCheck",
    "TemplatedCheck",
    "SQLCheck",
    "PythonCheck",
    "NotNull",
    "NotNullAnd",
    "NotNullOr",
    "Unique",
    "UniqueAll",
    "UniqueAllExcept",
    "IsIn",
    "IsBetween",
    # Enums
    "SeverityLevel",
]

__version__ = "0.1.0"
