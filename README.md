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

`HyperDQ` works with Dataframes (in-memory) as well as on remote data sources (without loading data into memory). See (insert link) for details.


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
    - Super simple API
    - Flexibile checks
    - Error messages that actually tell you what's wrong
- Data Quality Tests
    - Using your own SQL queries, as simple or as complex as required
    - Built-in checks (Uniqueness, Completeness...), see complete list (insert link)
    - Templating your own checks in a minute
- Multi-dataset support
    - Compare multiple datasets for integrity checks
    - Run reports on one or multiple datasets at once
- Programmatic postprocessing
    - `to_dataframe()`, `to_list()`, `to_dict()`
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
print(f"Overall status: {results.all_ok()}")

# Output:
# ValidationResult(total_checks=3, failed=1, warnings=0, passed=2, execution_errors=0)
# Overall status: False
```

> [!IMPORTANT]
> dqdq works with the following convention:
> A check passes if the SQL query returns 0 rows.
> If it returns any rows, the check has failed.

To get a report, choose one you like.
For more customization features see (insert link)

```python
# (optional) 3. a) Create Report (HTML file)
from dqdq.reporting import generate_html_report

report = generate_html_report(results)
with open("dq_report.html", "w") as f:
    f.write(report)

# <html>
# ...
# </html>
# Can be opened in browser or sent as email content or attachement
```

```python
# (optional) 3. b) Create Report (CLI, basic looking)
print(results.report())
```

```python
# (optional) 3. c) Create Report (CLI, fancy looking)
results.print_report()
```

# Advanced Usage

The basic example above can be extended in multiple ways.

You can for example check these Examples:
- Example usage for each [Backend](examples/), including connection setup
- [Multi-dataframe example](examples/)
- [Every built-in check](examples/)

You can also check these Tutorials:
- [Defining a Custom Check (as a Function, simpler)](examples/)
- [Defining a Custom Check (as a Class, more complex)](examples/)
- [Control Flow: case-by-base postprocessing by result and severity level](examples/)
- [Control Flow: custom programmatic postprocessing](examples/)
- [Reporting Options for Basic CLI report](examples/)
- [Reporting Options for Rich CLI report](examples/)
- [Reporting Options for HTML report](examples/)


# Basic Control Flow

One of this library's strengths is that it doesn't leave you alone with

## Check if all tests passed

```python
results.is_ok() # True/False
```

## Reporting results

`dqdq` supports different levels of result reporting, depending on your needs.

### Basic summary
```python
print(results)

# ValidationResult(total_checks=2, failed=1, warnings=0, passed=1, execution_errors=0)
```

### Formatted String summary
```python
results.to_string()

# Validation Results - yyyy-mm-dd hh:mm:ss UTC
# --------------------------------------------------
# SUMMARY: 2 checks executed
# ✓ PASSED: 1
# ✗ FAILURES: 1
# ⚠ WARNINGS: 0
# ⚙ EXECUTION ERRORS: 0
# --------------------------------------------------
# OVERALL STATUS: FAILED
```

### HTML report

```python
# returns HTML formatted string
html_report = results.to_html_report()

print(html_report)
# > (str)
# <html>
# ...
# </html>
```

The result looks like this:

![](img/validation_report.png "Validation Report")

You can dynamically toggle the "query" and "sample rows" buttons to display the query used by the check and errorenous rows, if present.

![](img/validation_report_opened.png "Validation Report")

You can then for example store the contents into a file, send a notification email with or without attachment, or anything else that fits your pipeline design.

```python
# optionally, write to a file
with open("report.html", "w") as html_file:
    html_file.write(html_report)
```

### Notify on failure

> [!TIP]
> One possible workflow could be the following:
> - Run checks
> - Send a notification if checks failed
> - otherwise complete your Python job run as usual

```python
results = suite.run(df=df)
if not results.is_ok():
    html_report = results.to_html_report()
    # Failure path:
    # send email notification to dev team
    # raise an error

# Happy path: continue data processing as usual
```

## Programmatic post-processing

`dqdq` also allows you to post-process test results in a custom way.

### As a `polars` DataFrame

```python
results.to_dataframe()
```

![](img/validation_report_polars.png "Data Quality Checks Polars")

### As a list of result objects

```python
# returns a list of dqdq.CheckResult objects
check_result_list = results.to_list()
```

Each `CheckResult` includes:
- `check_result.check` (original `SQLCheck`)
- `check_result.status` (e.g. PASSED, FAILED...)
- `check_result.failures` (a sample of failed rows)

For further details, check the [Documentation](https://dmschauer.github.io/dqdq/).

![](img/validation_report_list.png "Data Quality Checks Polars")


## Validating multiple DataFrames

```python
results = suite.run(df1=df1, df2=df2)
````

You can supply an arbitrary number of DataFrames with arbitrary names. These can then be used e.g. in joins and subqueries within the same check.

```python
import polars as pl

df1 = pl.DataFrame(
    schema=[
        ("id", pl.Int64),
        ("amount", pl.Float64)],
    data = [
        (1, 100.0),
        (2, 50.0),
        (3, 200.0),
        (None, 300.0)]

df2 = pl.DataFrame(
    schema=[
        ("id", pl.Int64)],
    data = [
        (1),
        (2),
        (4)]
)

checks = [
    SQLCheck(
        name="IDs match another",
        query="""
            SELECT id, 'df1' AS source
            FROM df1
            WHERE id NOT IN (
                SELECT id FROM df2 WHERE id IS NOT NULL
            )

            UNION ALL

            SELECT id, 'df2' AS source
            FROM df2
            WHERE id NOT IN (
                SELECT id FROM df1 WHERE id IS NOT NULL
            )
        """),
]
suite = Validator(checks=checks)
results = suite.run(df1=df1, df2=df2)
```

## Using custom names

You can name your DataFrames in an arbitrary way:

```python
results = suite.run(df_left=df1, df_right=df2)
```

Then adjust your `SQLCheck` query:
```sql
SELECT * FROM df_left JOIN df_right ON ...
```
## Customizing Checks and Reports

Test results and reports can be customized in the following ways.

### Setting severity

```python
# check will be reported as WARNING if it fails (default is CRITICAL)
from dqdq import SeverityLevel
SQLCheck(..., severity = SeverityLevel.WARNING)
```

Also see the section [Control Flow](#control-flow) below.

### Controlling number of failed rows

```python
# check returns up to 1000 failed rows (default is 10)
sql_check = SQLCheck(..., n = 1000),
```

### Customizing timezone

```python
from zoneinfo import ZoneInfo

# validation result includes timestamp, use CET (default is UTC)
html_report = results.to_html_report(tz=ZoneInfo("CET"))
str_report = results.to_string(tz=ZoneInfo("CET"))
```

## Control Flow

Checks can have the following severity levels:
- `WARNING`
- `CRITICAL` (default)

Check Results can have the following status:
- `PASSED` (returned 0 rows)
- `FAILED` (returned any rows)
- `ERROR` (query failed, e.g. due to a syntax error)

Accordingly, in addition to the `is_ok()` method shown above the results can be inspected in multiple ways:

```python
result.has_critical_failures()
result.has_warnings()
result.has_errors()
```

You can also filter to the respective check results:

```python
results.critical_failure_checks()
results.warning_failure_checks()
results.errored_checks()
results.passed_checks()
```

These are meant to help you with implementing a custom control flow depending on the check results.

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

## What about SQL injections?

The short answer:
- using this library for ETL pipelines and data workflows: ✅ 
- using this library for web applications: ❌

For more on this topic, read the following.

## Which SQL dialect is being used?

For Pandas and Polars it's [DuckDB](https://duckdb.org/docs/stable/sql/query_syntax/select).
For all others it's the native dialect, .i.e. for Pyspark it's [Spark SQL](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/index.html), for Postgres it's postgresQL etc.

For a complete list, see this page (insert link) on supported dataframes and other backends.

## I only use Pandas. Will dqdq install Pyspark?

No. `dqdq` works across many dataset types but avoids installing unneeded dependencies. 

When you try to use a `Backend` for which dependencies are missing in your Python environment, you will get a custom error saying that you need to install them first.

## Can I mix different Backend types as part of the same test run?

No, but you can reuse the same checks you already wrote by simply changing the argument given in `validate(backend="<other backend type>")`. See (insert link) for the list of supported dataset types.

# Roadmap

- Documentation for concepts, library structure (diagram)
- Documentation for implementing custom checks
-
- Helper for unit testing the checks
- Built-in checks:
    - is_complete
    - are_complete
    - is_unique
    - are_unique
    - is_in
    - Complete(cols=[]),
    - CountByGroup(name="",
               group_by=["",
                        ""],
               min_count=0,
               max_count=9)
    - IsIn()
    - IsBetween()


# Documentation

[https://dmschauer.github.io/dqdq/](https://dmschauer.github.io/dqdq/)

# Issues

Please [create an issue](https://github.com/dmschauer/dqdq/issues) if you have ideas for improvement!

# Contributing

Contributions welcome. See [CONTRIBUTING.md](CONTRIBUTING.md)

# License

All rights reserved. See [LICENSE](LICENSE)
