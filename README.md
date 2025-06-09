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

This library is made by data practicioners for data practicioners. It puts the developer experience first by offering simplicity, flexibility and comprehensive documentation. Part of it is this comparison with other data quality libraries.

# Support

`HyperDQ` works with Dataframes (in-memory) as well as remote data sources (without loading data into memory). See (insert link) for details.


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
    - Simple API
    - Flexibile checks
    - Error messages that actually tell you what's wrong
- Data Quality Tests
    - Using your own SQL queries, as simple or as complex as required
    - Built-in checks (`Unique`, `NotNull`,...). See [complete list](#list-of-built-in-checks) below.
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
    SQLCheck(query="SELECT * FROM df WHERE amount < 0"),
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
> HyperDQ works with this convention:
> A check passes if the SQL query returns 0 rows.
> If it returns any rows, the check has failed.

To get a report, choose one you like.

For more info on Reports and customization, see the Documentation (insert link).


```python
# (optional) 3. a) Create Report (HTML file)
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

```python
# (optional) 3. b) Create Report (CLI, basic looking)
print(results.report())
```

```python
# (optional) 3. c) Create Report (CLI, fancy looking)
results.print_report()
```

# Examples

You can for example check these Examples:
- In [`examples/backends`](examples/backends) you find an example for using each dataframe or remote backend
- In [`examples/checks`](examples/checks) you find an example for using each built-in check
    - TODO: make example for single_df.py (Polars) and multi_df.py (Polars) + .ipynb versions

# Advanced Usage

The basic examples above can be extended in multiple ways.

## Features and Tutorials

Each Feature has its own subsection in the Documentation, linked below.

There you also find corresponding tutorials. For each tutorial the code is also available separately as a Python scrips and as a Juypter Notebook.

### Control Flow

[Control Flow]() means controlling the immediate reactions to the check results. For example you might want to only send an email alert to the dev team, when a check flagged as a warning failed, but to the dev team and downstream data teams when a critical check failed.

```python
# example with pseudo-code

results = validate(...)

if results.any_critical() or results.any_errors():
    send_email_to_dev_team()
    send_email_to_downstream_teams()
elif results.any_warnings()
    send_email_to_dev_team()
```

Tutorials:
-  case-by-case [Tutorial \| Python \| Jupyter]
-  custom programmatic [Tutorial \| Python \| Jupyter]

### Multiple Dataframes

Validating [Multiple Dataframes/Tables]() at once is a Feature that other libraries lack.
It can be used for integrety checks.

```python
results = validate(...,
                   dfs={"orders": df_orders,
                         "users": df_users})
```

Tutorial:
- Multi-dataframe example [Tutorial \| Python \| Jupyter]

### Custom Checks

Likely you will want to check the same properties for multiple dataframes, tables or columns. By defining a Function that returns an `SQLCheck` you can save yourself from copying code.  In case you're worried about the f-String, you likely don't have to, see [here](#what-about-sql-injections).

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

You also have the option to define a `PythonCheck` that executes arbitrary code. More about [Custom Checks]() in the Documentation.

Tutorials:
- Defining a templated `SQLCheck` as a Function [Tutorial \| Python \| Jupyter]
- Defining a custom `PythonCheck` Class [Tutorial \| Python \| Jupyter]

### Features and Tutorials

- [Control Flow]()
    -  case-by-case [Tutorial \| Python \| Jupyter]
    -  custom programmatic [Tutorial \| Python \| Jupyter]
- [Multiple Dataframes]()
    - Multi-dataframe example [Tutorial \| Python \| Jupyter]
- [Programmatic Postprocessing]()
    - Custom post-processing [Tutorial \| Python \| Jupyter]
- [Custom Checks]()
    - Defining a custom check as a Function [Tutorial \| Python \| Jupyter]
    - Defining a custom check as a Class [Tutorial \| Python \| Jupyter]
- [Reporting and Customization]()
    - Reporting Options for Basic CLI report [Tutorial \| Python \| Jupyter]
    - Reporting Options for Rich CLI report [Tutorial \| Python \| Jupyter]
    - Reporting Options for HTML report [Tutorial \| Python \| Jupyter]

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

# List of built-in checks

Arguably the most important check is the `SQLCheck`. It allows you to use raw SQL on your dataframes, so that you are not limited in what you can test. You can always fall back on it when you need to. No chance of getting 95% there and then realizing that your library of choice requires a weird workaround for things that should be easy.

You can also define your own templated checks as shown here (insert link).

For convenienve HyperDQ also offers the following built-in and unit-tested checks. The examples show the single df use case. For multi-df or remote use cases you also need to specify `table=` for each one.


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
- using this library for ETL pipelines and data workflows: ✅ 
- using this library for web applications: ❌

For more on this topic, read the following.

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

# Documentation

[https://dmschauer.github.io/dqdq/](https://dmschauer.github.io/dqdq/)

# Issues

Please [create an issue](https://github.com/dmschauer/dqdq/issues) if you have ideas for improvement!

# Contributing

Contributions welcome. See [CONTRIBUTING.md](CONTRIBUTING.md)

# License

All rights reserved. See [LICENSE](LICENSE)
