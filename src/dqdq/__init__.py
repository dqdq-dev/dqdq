"""
DQDQ - Data Quality Checks Library

A flexible library for data quality validation across multiple DataFrame backends.
"""

from .checks import (
    BaseCheck,
    TemplatedCheck,
    SQLCheck,
    PythonCheck,
    NotNull,
    NotNullAnd,
    NotNullOr,
    Unique,
    UniqueAll,
    UniqueAllExcept,
    IsIn,
    IsBetween,
    SeverityLevel,
)

from .validate import validate
from .results import ValidationResult
from .check_result import CheckResult, CheckResultStatus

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
