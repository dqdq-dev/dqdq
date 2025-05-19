class DDException(Exception):
    """Base class for all dd-related Exceptions."""

    pass


class ValidationError(DDException):
    """Raised when there's an issue with configuration."""

    pass


class ConfigException(DDException):
    """Raised when there's an issue with configuration."""

    pass


class BackendNotSupportedException(DDException):
    """Raised when a backend is not supported."""

    pass


class CheckFailedException(DDException):
    """Raised when a data quality check fails."""

    def __init__(self, message: str, check_name: str | None = None):
        self.check_name = check_name
        super().__init__(f"{check_name + ': ' if check_name else ''}{message}")
