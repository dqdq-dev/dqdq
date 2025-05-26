from .reporting import generate_html_report
from .results import ValidationRunResult


def to_html_report(self: ValidationRunResult, max_rows: int = 10) -> str:
    return generate_html_report(self, max_rows=max_rows)
