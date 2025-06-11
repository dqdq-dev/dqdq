<p align="center">
    <a href="https://dmschauer.github.io/dqdq">
        <img src="docs/img/dqdq_logo_banner.png" style="padding: 0px 10px"/>
    </a>
</p>

<p align="center">
    <em>
    Lightweight Data Quality Checks, from built-ins to raw SQL, write once run anywhere
    </em>
</p>

</p>
<p align="center">
<a href="https://pypi.org/project/fastapi" target="_blank">
    <img src="https://img.shields.io/pypi/pyversions/fastapi.svg?color=%2334D058" alt="Supported Python versions">
</a>
<a href="https://pypi.org/project/fastapi" target="_blank">
    <img src="https://img.shields.io/pypi/v/fastapi?color=%2334D058&label=pypi%20package" alt="Package version">
</a>
<a href="https://github.com/fastapi/fastapi/actions?query=workflow%3ATest+event%3Apush+branch%3Amaster" target="_blank">
    <img src="https://github.com/fastapi/fastapi/actions/workflows/test.yml/badge.svg?event=push&branch=master" alt="Test">
</a>
<a href="https://coverage-badge.samuelcolvin.workers.dev/redirect/fastapi/fastapi" target="_blank">
    <img src="https://coverage-badge.samuelcolvin.workers.dev/dmschauer/dqdq.svg" alt="Coverage">
</a>
</p>

**Documentation:** [https://dmschauer.github.io/dqdq/](https://dmschauer.github.io/dqdq/)


**Source Code:** (insert link)
___

HyperDQ is made by data practicioners for data practicioners. It puts the developer experience first by offering simplicity, flexibility and comprehensive documentation.

This page compares it with other data quality libraries.

# Support

`HyperDQ` works with Dataframes (in-memory) as well as remote data sources (without loading data into memory). See the docs (insert link) or examples (insert link) for details on supported backends.


 Support | Type | API 
---|---|---
✅ | Dataframe | Polars
✅ | Dataframe| Pandas
✅ | Dataframe| Pyspark
🛠️ | Dataframe| Dask
✅ | Remote | AWS Athena
🛠️ | Remote | AWS Redshift
🛠️ | Remote | GCP BigQuery
🛠️ | Remote | Snowflake
🛠️ | Remote | Postgres
🛠️ | Remote | MySQL
🛠️ | Remote | Trino

# Features

- Developer experience first
    - Simple API, allowing you to speed up development
    - Flexibile checks, no getting stuck on edge cases
    - Error messages that actually tell you what's wrong
- Data Quality Tests
    - Using your own SQL queries, as simple or as complex as required
    - Built-in checks (`Unique`, `NotNull`,...), [complete list](#list-of-built-in-checks) below
    - Templating your own checks in a minute
- Multi-dataset support
    - Compare multiple datasets for integrity checks
    - Run reports on one or multiple datasets at once
- Programmatic postprocessing
    - `to_df()`, `to_dict()`
    - Differentiate checks by severity level (critical, warning)
- Reports
    - Built-in HTML report ready to send out
    - Basic CLI output
    - Rich CLI output
    - Multiple levels of details (summary, detailed, failures only...)
    - Customization Features

# Installation

```zsh
pip install dqdq
```
```zsh
uv add dqdq
```

# Basic Usage

Workflow:
1. Define Checks
2. Run Checks
3. (optional) Create report

Given a DataFrame...

```python
# Using Polars for demonstration
import polars as pl

df = pl.DataFrame(
    schema=[
        ("id", pl.Int64),
        ("amount", pl.Float64)],
    data = [
        (1, 100.0),
        (2, 50.0),
        (3, 200.0),
        (None, 300.0)] # DQ problem: id is missing
```

...do the following:

```python
from dqdq import validate
from dqdq.checks import SQLCheck, NotNull, Unique
from dqdq.backends import PolarsBackend

# 1. Define Checks
checks = [
    NotNull(column='id'),
    Unique(column='id'),
    SQLCheck(query="SELECT * FROM df WHERE amount < 0"), # full SQL support!
]

# 2. Run Checks
results = validate(backend=PolarsBackend(),
                   checks=checks,
                   df=df)
print(results)
print(f"Did all checks pass? {results.all_passed()}")

# Output:
# ValidationResult(total_checks=3, failed=1, warnings=0, passed=2, execution_errors=0)
# Did all checks pass? False
```

> [!IMPORTANT]
> `SQLCheck` follows this convention:
> A check passes if it returns 0 rows.
> If it returns any rows, it fails.


> [!INFO]
> The [List of all built-in checks ](#list-of-built-in-checks) is linked below.


After you have onbtained a `ValidationResult`, you can effortlessly generate reports in several levels of detail.

For more info on Reports and Customization, see [this section](#feature-reporting-and-customization).

```python
# (optional) 3. a) Create Report (CLI, basic looking)
print(results.report())
print(results.report("summary"))
print(results.report("full"))
```

```python
# (optional) 3. b) Create Report (CLI, fancy looking)
results.print_report()
```


```python
# (optional) 3. c) Create Report (HTML file)
from dqdq.reporting import generate_html_report

html_report = generate_html_report(results)
with open("dq_report.html", "w") as f:
    f.write(html_report)

print(html_report)
# <html>
# ...
# </html>
# File can be opened in browser or sent as email content, attachement...
```

![](docs/img/validation_report.png "Python Data Quality Validation Report")

You can dynamically toggle the "Details" and "Sample Rows" buttons to display more information.

# Examples

You can for example check these Examples:
- In [`examples/backends`](examples/backends) you find an example for using each dataframe or remote backend
- In [`examples/checks`](examples/checks) you find an example for using each built-in check

# Advanced Usage

The basic examples above can be extended in multiple ways.

## Features and Tutorials

Each Feature has its own subsection in the Documentation:

- [Using Multiple Datasets]()
- [Control Flow Handling]()
- [Custom Checks]()
- [Reporting and Customization]()

There you also find corresponding tutorials. For each tutorial the code is also available separately as a Python scrips and as a Juypter Notebook.

### Feature: Using Multiple Datasets

`HyperDQ` allows you to validate multiple dataframes or tables at once, including joins and subqueries. This can be used for integrety checks like the following:

```python
import polars as pl

df_a = pl.DataFrame([{"id": 1}, {"id": 2}, {"id": 3}])
df_b = pl.DataFrame([{"id": 1}, {"id": 2}, {"id": 4}])

checks = [SQLCheck(
    name="IDs in A also in B",
    query="SELECT id FROM a WHERE id NOT IN (SELECT id FROM b)"
)]

results = validate(
    backend=PolarsBackend(),
    checks=checks,
    dfs={"a": df_a, "b": df_b},
)
```

Tutorial:
- Multi-dataframe example [Tutorial \| Python \| Jupyter]

### Feature: Control Flow Handling

[Control Flow]() means implementing different based on check results and their severity.

For example, you might want to:
-  send an email alert to the dev team, when a set of low severity checks failed, 
- but send one to the dev team and also to downstream data teams when another set of critical check failed

This is just one out of many workflows `HyperDQ` handles out-of-the-box:

```python
results = validate(...)

if results.any_critical() or results.any_errors():
    send_email_to_dev_team(results) # pseudo-code
    send_email_to_downstream_teams(results) # pseudo-code
elif results.any_warnings()
    send_email_to_dev_team(results) # pseudo-code
```

Another option is to implement your own custom postprocessing. For that `HyperDQ` provides its `ValidationResult` output in several pre-structured formats.

Both are explained in more detail in the [Documentation]() and in the tutorials.

Tutorials:
-  Control Flow Handling by Result Status and Severity [Tutorial \| Python \| Jupyter]
-  Custom Programmatic Postprocessing [Tutorial \| Python \| Jupyter]
-  Overview of Helper methods [Tutorial \| Python \| Jupyter]

### Feature: Custom Checks

Likely you want to check the same type of property for many dataframes, tables or columns. To minimize code duplication, define a factory function that returns a templated `SQLCheck`, like so:

```python
def range_check(min: int, max: int, column: str, table: str = "df", **kwargs)-> SQLCheck:
    return SQLCheck(
        query=f"""
        SELECT *
        FROM {table}
        WHERE {column} NOT BETWEEN {min} AND {max}
        """,
        **kwargs
    )

checks = [
    range_check(min=0, max=100, column="percent")
]
```
In case you're worried about the f-String, you likely don't have to, more on that [here](#what-about-sql-injections).

To execute arbitrary Python code as part of your checks, you can also define a `PythonCheck`. You likely won't need that. It's just nice to know that you have the flexibility if ever needed. To see how to use it, see the tutorial below.

Tutorials:
- Defining a templated `SQLCheck` as a Function [Tutorial \| Python \| Jupyter]
- Using `PythonCheck` for checks with maximum flexibility [Tutorial \| Python \| Jupyter]

### Feature: Reporting and Customization

[Reporting and Customization]() is easy to understand but flexibility makes it complex. Since most users prefer simplicity over flexibility, HyperDQ offers default reports in several levels of detail.

```python
# Sorted from compact and basic-looking to more detailed and visually appealing
results = validate(...)

# CLI
print(results)

# CLI report
print(results.report())
print(results.report("compact"))
print(results.report("summary")) # default
print(results.report("full"))
print(results.report("failures"))
print(results.report("statuses"))
print(results.report(tz="CET")) # when not using UTC
print(results.report(title="My title"))

# Rich CLI report
results.print_report()
results.print_report("compact")
results.print_report("full")
results.print_report("failures")
results.print_report("statuses")
results.print_report(tz="CET")
results.print_report(title="My title")
results.print_custom_report(config=ReportConfig()) # see Docs or Tutorial

# HTML report
html_report = generate_html_report(results)
```

If you want to customize your DQ reports, you can check out the [Documentation]() or the tutorials below. The following should also give you an idea.

```
@dataclass
class ReportConfig:
    title: Optional[str] = None
    timezone: str = "UTC"
    show_header: bool = True
    show_summary: bool = True
    show_checks: bool = True
    show_details: bool = False
    show_passed: bool = True
    show_failed: bool = True
    show_errors: bool = True
    show_execution_times: bool = False
    max_sample_rows: int = 3
    compact_mode: bool = False
    use_emojis: bool = True
    use_rich: bool = True
```

Tutorials:
- Reporting Options for Basic CLI report [Tutorial \| Python \| Jupyter]
- Reporting Options for Rich CLI report [Tutorial \| Python \| Jupyter]
- Reporting Options for HTML report [Tutorial \| Python \| Jupyter]

# List of built-in checks

You could implement your checks just using the `SQLCheck` since it offers the same flexibility that SQL does. For convenienve `HyperDQ` also offers the following built-in and unit-tested checks.

The examples shown are for the single df use case. For multi-df or remote use cases they are almost the same, just add the `table=` argument. Only `SQLCheck` never needs a `table=` argument. Also see [`examples/checks`](examples/checks) for example implementations. 

 Check | Description | Example (single df)
---|---|---
 `SQLCheck` | Any SQL statement. Check is considered as failed if at least one row is returned. | SQLCheck(query="SELECT...")
 `SQLFilter` | Like `SQLCheck` but saves some typing: `SELECT * FROM df/table WHERE {expr}` | SQLFilter(expr="col_name < 0")
 `Unique` (single column) | Each value in row should be unique | Unique(column="")
 `Unique` (multiple columns) | Combination of columns should be unique | Unique(columns=["", ...])
 `UniqueAll` | No duplicated row |  UniqueAll()
 `UniqueAllExcept` | No duplicated row when looking at all but the excluded columns | UniqueAllExcept(exclude_columns=["",...])
 `NotNull` | Column should not have missing values | NotNull(column="")
 `NotNullAnd` | Combination of columns should have at least one non-NULL value | NotNullAnd(columns=["",...])
 `NotNullOr` | Combination of columns should not have a single non-NULL value | NotNullOr(columns=["",...])
 
# FAQ

## Which SQL dialect is being used?

For Pandas and Polars it's [DuckDB](https://duckdb.org/docs/stable/sql/query_syntax/select).
For all others it's the native dialect, .i.e. for Pyspark it's [Spark SQL](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/index.html), for Postgres it's postgresQL etc.

For a complete list, see this page (insert link) on supported dataframes and other backends.

## I only use Pandas. Will dqdq install Pyspark?

No. `dqdq` works across many dataset types but avoids installing unneeded dependencies. 

When you try to use a `Backend` for which dependencies are missing in your Python environment, you will get a custom error saying that you need to install them first.

## Can I mix different Backend types as part of the same test run?

No, but you can reuse the same checks you already wrote by simply changing the argument given in `validate(backend="<other backend type>")`. See (insert link) for the list of supported dataset types.

## What about SQL injections?

The short answer:
- using this library for ETL pipelines and data workflows ✅ 
- using this library for web applications ❌

For more on this topic, you can read this (insert link).

# Roadmap

- Documentation for concepts, library structure (diagram)
- Documentation for implementing custom checks
- Unit Tests
- E2E Tests
- Parameter für "Fail early"
    - -> "not executed" für Checks, die nicht mehr ausgeführt wurden in Report
- Helper for unit testing the checks
- Built-in checks:
    - IsIn()
    - IsBetween()
    - CountByGroup(name="",
               group_by=["",
                        ""],
               min_count=0,
               max_count=9)
- Cutoff per check (static_number or percent_of_rows)
- Implement custom PythonCheck

# Dependencies

Explained in detail [here](insert link).

To get started:
- `pip install hyperdq`
- `pip install hyperdq[pandas]`
- `pip install hyperdq[pyspark]`
- `pip install hyperdq`

Note: Make sure you put "hyperdq[pyspark]" in quotes to ensure it works in all terminals.


# Issues

Please [create an issue](https://github.com/dmschauer/dqdq/issues) if you have ideas for improvement!

# Contributing

Contributions welcome. See [CONTRIBUTING.md](CONTRIBUTING.md)

# License

All rights reserved. See [LICENSE](LICENSE)








## Control Flow

One of the nice things about this library is that it doesn't leave you alone with figuring out how to process its output.

You have several ways to distinguish and implement a custom control flow.

Checks can have the following severity levels:
- `WARNING`
- `CRITICAL` (default)

Check Results can have the following status:
- `PASSED` (returned 0 rows)
- `FAILED` (returned any rows)
- `ERROR` (query failed, e.g. due to a syntax error)

After executing `results = validate(...)` you can use the following:

| Functions | Description |
|------|-------------|
| `results.all_passed()` | Returns `True` if all checks passed without any failures or errors. |
| `results.any_passed()` | Returns `True` if at least one check passed. |
| `results.any_failed()` | Returns `True` if any check failed (excluding errors). |
| `results.any_errors()` | Returns `True` if any check raised an execution error.|
| `results.any_failed_or_errors()` | Returns `True` if anything failed or errored. Useful for aborting pipelines.|
| `results.any_warnings()` | Returns `True` if any WARNING-level check failed.|
| `results.any_critical()` | Returns `True` if any CRITICAL-level check failed. |

You can use them e.g. like the following.

For a more complex example without pseudo-code, see this tutorial (insert link).

```python
results = validate(...)

# mailing functions are pseudo-code
if results.any_critical() or results.any_errors():
    send_email_to_dev_team()
    send_email_to_downstream_teams()
elif results.any_warnings()
    send_email_to_dev_team()
```

```python
results = validate(...)

# mailing functions are pseudo-code
if results.all_passed():
    logger.info("All DQ checks passed")
else:
    logger.error("DQ checks detected issues. Logging full report:")
    logger.info(results.report("full"))
```

You could also use the following properties for custom messages (alerts, logs,...).

#### Counts

 Property | Description 
|------|-------------|
 `results.total_checks_count` | Number of all checks.
| `results.passed_checks_count` | Number of passed checks.|
| `results.failed_checks_count` | Number of failed checks.|
| `results.execution_errors_count` | Number of checks that errored.|
| `results.critical_failures_count` | Number of CRITICAL failures.|
| `results.warning_failures_count` | Number of WARNING failures.|
| `results.created_utc` | Timestamp (UTC) when validation ran.|

## Programmatic postprocessing

The `CheckResult` object also has the following properties to make custom programmatic postprocessing easier. 

This tutorial (insert link) shows an example.

#### Subset of check results

| Property | Description |
|------|-------------|
| `results.to_df` | All information in `CheckResults` object converted to a `pl.DataFrame`.|
| `results.to_dict` | All information in `CheckResults` object converted to a `dict`.|
| `results.total_checks` | List of all `CheckResult` objects.|
| `results.passed_checks` | List of checks that passed.|
| `results.failed_checks` | List of checks that failed.|
| `results.execution_errors` | List of checks that errored during execution.|
| `results.critical_failures` | Subset of failed checks marked CRITICAL.|
| `results.warning_failures` | Subset of failed checks marked WARNING.|


## Validating multiple DataFrames

```python
results = validate(dfs={"orders": df_orders, "users": df_users})
````

You can supply an arbitrary number of DataFrames with arbitrary names. These can then be used e.g. in joins and subqueries within the same check.

```python
import polars as pl

df_system_a = pl.DataFrame(
    schema=[
        ("id", pl.Int64),
        ("amount", pl.Float64)],
    data = [
        (1, 100.0),
        (2, 50.0),
        (3, 200.0),)

df_system_b = pl.DataFrame(
    schema=[
        ("id", pl.Int64)],
    data = [
        (1),
        (2),
        (4)])

checks = [
    SQLCheck(
        name="Integrity Check: IDs match between Sources A and B",
        query="""
            SELECT id, 'A' AS only_found_in
            FROM sys_a
            WHERE id NOT IN (SELECT id FROM sys_b)

            UNION ALL

            SELECT id, 'B' AS only_found_in
            FROM sys_b
            WHERE id NOT IN (SELECT id FROM sys_a)
        """),
]
results = validate(backend=PolarsBackend(),
                    checks=checks,
                    dfs={
                        "sys_a": df_system_a,
                        "sys_b": df_system_b,
                    })
```
