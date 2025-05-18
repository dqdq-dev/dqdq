<p align="center">
    <a href="https://dmschauer.github.io/dqdq">
        <img src="img/dqdq_logo_banner.png" style="padding: 0px 10px"/>
    </a>
</p>

<p align="center">
    <em>
    Lightweight Data Quality Checks, from built-ins to raw SQL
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

Supported DataFrame libraries:
- `Pandas`
- `Polars`
- `PySpark`

Future expansion:
- `AWS Athena/Glue Data Catalogue`
- `Snowflake`
- `BigQuery`
- `Azure`
- `Postgres`
- `Trino`
- ...

# Motivation

Data quality testing is an easy enough concept, but a lot of data quality libraries make it harder than it needs to be.

This library gives you complete freedom to define your own checks, while also providing standard checks.

Problems I found with other data quality libraries:
- too inconvenient to setup
- too hard to understand
- too restrictive in what kind of checks are supported
- focused on only one type of DataFrame library
- doesn't help with post-processing its results

In contrast `dqdq`:
- is super lightweight
- has a super simple API
- has built-in checks, raw SQL checks and a one-function interface for custom checks
- is DataFrame-agnostic (Pandas, Polars, Pyspark)
- supports data at rest (relational, columnar, datalakes)
- provides reports in multiple levels of detail
- enables programmatic post-processing

# Features

- Data Quality tests:
    - Using your own SQL queries
    - Testing multiple DataFrames or Tables at once, incl. joins
    - Built-in checks for common use cases like completeness, uniqueness, count by group...
    - Templating your own checks with a one-function interface
- Report generation: `to_html_report()`, `to_string()`
- Programmatic post-processing: `to_dataframe()`, `to_list()`

# Installation

```zsh
pip install dqdq
```

(Optional) In case you haven't installed a DataFrame library already, pick one of these, but you don't need to. These are purely for convenience:
- Also install Pandas: `pip install dqdq[pandas]`
- Also install Polars: `pip install dqdq[polars]`
- Also install PySpark: `pip install dqdq[pyspark]`
- All of the above: `pip install dqdq[all]`

# Basic usage

> [!IMPORTANT]
> dqdq works with the following convention:
>
> A check passes if the SQL query returns 0 rows.
>
> If it returns any rows, the check has failed.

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
from dqdq import SQLCheck, Validator

# 1. Define Checks
checks = [
    SQLCheck(
        name="No negative amount",
        query="""select id, amount from df
        where amount < 0"""),
    SQLCheck(
        name="No missing ID",
        query="""select * from df
        where id IS NULL"""),
]

# 2. Run Checks
validator = Validator(checks=checks)
results = validator.run(df=df)
print(results)

# Output:
# ValidationResult(total_checks=2, failed=1, warnings=0, passed=1, execution_errors=0)
```

Check the section [Control Flow](#control-flow)
 for an explanation of check result status.

# Advanced Usage

The above example can be extended in multiple ways.

Note that the `results` (`ValidationResult`) object was already created above.

Also see the [examples](examples/) folder for complete example scripts.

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

## Reusing Validator across DataFrame types

The same `Validator` object works on every supported DataFrame type, i.e. the following will work:

```python
suite = Validator(checks=checks)

pandas_results = suite.run(df=pandas_df)
polars_results = suite.run(df=polars_df)
pyspark_results = suite.run(df=pyspark_df)
```

This is because the `Validator` detects the object type of the supplied DataFrame(s) and chooses an appropriate SQL backend to run the checks.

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

# FAQ

## Which SQL dialect is being used?

It's always `DuckDB SQL` except for `Pyspark`, i.e.:

- `Pandas`: [DuckDB](https://duckdb.org/docs/stable/sql/query_syntax/select)
- `Polars`: [DuckDB](https://duckdb.org/docs/stable/sql/query_syntax/select)
- `Pyspark`: [Spark SQL](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/index.html)

## I only use Polars or Pandas. Will dqdq install Pyspark?

No. `dqdq` works across DataFrame types but avoids unused dependencies by using lazy imports.

## Can I mix different DataFrame types as part of the same test run?

No, but you can reuse the same `ValidationSuite` object across DataFrame types.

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

Please [create an issue](https://github.com/dmschauer/dqdq/issues) if you have ideas for improvement!

# Contributing

Contributions welcome. See [CONTRIBUTING.md](CONTRIBUTING.md)

# Documentation

[https://dmschauer.github.io/dqdq/](https://dmschauer.github.io/dqdq/)

# License

All rights reserved. See [LICENSE](LICENSE)
