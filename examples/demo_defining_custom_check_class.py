"""
Demo: Defining a custom check

HyperDQ gives you the freedom to easily define your own checks.

You have several options:
- Using a plain SQLCheck (should cover >80% of use cases)
- Templating your own SQLCheck (should cover another 19% of use cases)
- Defining an entire new Class (for rare special cases)

Making this easy and flexible is one of the core design goals of HyperDQ.

"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.validate import validate
from dqdq.checks import SQLCheck
import jinja2

df = pl.DataFrame({
    'id': [1, 2, 3],
    'name': ['Alice', 'Bob', None],
    'age': [25, 30, 35],
})

# Just template your own SQLCheck using an f-String
# Arguments you want to handle the default way can simply be forwarded using **kwargs
def range_check(min: int, max: int, column: str, table: str = "df", **kwargs)-> SQLCheck:
    return SQLCheck(
        query=f"""
        SELECT *
        FROM {table}
        WHERE {column} NOT BETWEEN {min} AND {max}
        """,
        **kwargs
    )

# Of course you could also use libraries to format the SQL query string
def range_check_jinja(min: int, max: int, column: str, table: str = "df", **kwargs) -> SQLCheck:
    template_str = """
    SELECT *
    FROM {{ table }}
    WHERE {{ column }} NOT BETWEEN {{ min }} AND {{ max }}
    """
    template = jinja2.Template(template_str)
    query = template.render(min=min, max=max, column=column, table=table)
    return SQLCheck(query=query, **kwargs)

checks = [
    SQLCheck(query="SELECT * FROM df WHERE age < 18"),
    range_check(column="age",
                min=20,
                max=30,
                severity="warning"), # note: we didn't explicitly define `severity=` above
    range_check_jinja(column="age",
                min=20,
                max=30,
                name="My templated Jinja Check"), # note: we didn't explicitly define `name=` above
]

results = validate(backend=PolarsBackend(),
                   checks=checks,
                   df=df)

# Check examples/report_terminal.py for nicer looking reports
# Check examples/report_html.py for a much nicer looking report
print(results.report("full"))





from dqdq.checks import BaseCheck
from dqdq.check_result import SeverityLevel
from typing import Optional, Union

class MyCheck(BaseCheck):
    def __init__(self, name: Optional[str] = None, severity: Union[SeverityLevel, str] = SeverityLevel.CRITICAL):
        if isinstance(severity, str):
            severity = SeverityLevel[severity.upper()]
        self.name = name
        self.severity = severity

    @property
    def computed_name(self) -> str:
        return self.name or self.__class__.__name__
    