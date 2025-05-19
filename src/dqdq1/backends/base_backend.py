from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any

from ..checks import BaseCheck
from ..results import ValidationResult


class BaseBackend(ABC):
    def run_checks(self, checks: Sequence[BaseCheck], **kwargs) -> ValidationResult:
        results = []
        for check in checks:
            result = self._run_check(check, **kwargs)
            results.append(result)
        return ValidationResult(results)

    @abstractmethod
    def _run_check(self, check: BaseCheck, **kwargs):
        """Run a single check, implemented differently by each backend"""
        pass


class DataFrameBackend(BaseBackend, ABC):
    @abstractmethod
    def _run_check(self, check, dataframes: dict[str, Any]):
        raise NotImplementedError


class QueryBackend(BaseBackend, ABC):
    @abstractmethod
    def _run_check(self, check):
        raise NotImplementedError
