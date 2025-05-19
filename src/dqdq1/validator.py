from collections.abc import Sequence

from .checks import BaseCheck
from .exceptions import ValidationError


class Validator:
    def __init__(self, checks: Sequence[BaseCheck]) -> None:
        if len(checks) < 1:
            raise ValidationError("Validator needs at least 1 check")

        self.checks = checks
