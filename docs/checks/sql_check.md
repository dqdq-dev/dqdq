# SQLCheck

`HyperDQ` offers the full flexibility of `SQL`. Any data quality issue you can describe with an SQL query, you can also define with `SQLCheck`.

## Convention

`SQLCheck` works with the following convention:

!!! note "SQLCheck convention"
    A check passes if the statement returns **zero rows**.
    If it returns **any rows**, it fails.

### Example

Let’s say you have a table (or DataFrame) called `users`:

| id | name    | email                                             |
| -- | ------- | ------------------------------------------------- |
| 1  | Alice   | [alice@example.com](mailto:alice@example.com)     |
| 2  | Bob     | *(NULL)*                                          |
| 3  | Charlie | [charlie@example.com](mailto:charlie@example.com) |

- `SELECT * FROM users WHERE email IS NULL` would return 1 row and thus fail.
- `SELECT * FROM users WHERE name IS NULL`  would return 0 rows and thus succeed.

## `SQLFilter` Check

Many `SQLCheck` use cases will be in the form of `SELECT * FROM df WHERE {expr}`.

For these you can use the shorthand `SQLFilter` check.

### Example

To make a check for users with negative `id` values, the following are equivalent:

```python
# shorthand
SQLFilter(expr="id < 0")
# more standard
SQLCheck(query="SELECT * FROM df WHERE id < 0")
```

What's great is that you got both

- the simplicity for a common use-case
- the flexibility for more complex checks, for example involving `GROUP BY`, CTEs, subqueries or window functions

## Templated `SQLCheck`

To avoid code duplication, you can create templated checks.

- The important part is specifying the `query` that the underlying `SQLCheck` is initialized with.
- Optionally you can also template the `name`. It is used in [Reporting](/dqdq/reporting).

There are two ways to implement them:

- Function based
- Class based


### Example

For example, if you want to make an integrity check between columns of two tables or dataframes.

#### Function based (preferred)

```python
def create_foreign_key_exists_check(
    child_table: str,
    child_column: str,
    parent_table: str,
    parent_column: str
) -> SQLCheck:
    query = (
        f"SELECT * FROM {child_table} "
        f"WHERE {child_column} IS NOT NULL "
        f"AND {child_column} NOT IN (SELECT {parent_column} FROM {parent_table})"
    )
    name = f"{child_table}_{child_column}_fk_exists_in_{parent_table}_{parent_column}"
    return SQLCheck(query=query, name=name)

check = create_foreign_key_exists_check(
    child_table="orders",
    child_column="customer_id",
    parent_table="customers",
    parent_column="id")
```

#### Class based

```python
class ForeignKeyExistsCheck(SQLCheck):
    def __init__(self, child_table: str, child_column: str, parent_table: str, parent_column: str):
        query = (
            f"SELECT * FROM {child_table} "
            f"WHERE {child_column} IS NOT NULL "
            f"AND {child_column} NOT IN (SELECT {parent_column} FROM {parent_table})"
        )
        name = f"{child_table}_{child_column}_fk_exists_in_{parent_table}_{parent_column}"
        super().__init__(query=query, name=name)

check = ForeignKeyExistsCheck(
            child_table="orders",
            child_column="customer_id",
            parent_table="customers",
            parent_column="id")
```

## SQL Dialect by Backend

`HypderDQ` mostly uses the native SQL dialect for executing `SQLCheck`. The only exceptions are `polars` and `pandas`, for which `DuckDB` is used.

| `validate` Argument | SQL Dialect         |
|---------------------|---------------------|
| `polars`            | [DuckDB](https://duckdb.org/docs/stable/sql/introduction.html) |
| `pandas`            | [DuckDB](https://duckdb.org/docs/stable/sql/introduction.html) |
| `pyspark`           | [SparkSQL](https://spark.apache.org/docs/latest/sql-programming-guide.html) *(own)* |
| `dask`              | [DuckDB](https://duckdb.org/docs/stable/sql/introduction.html) |
| `athena`            | [ANSI SQL (Trino-compatible)](https://docs.aws.amazon.com/athena/latest/ug/ddl-sql-reference.html) *(own)* |
| `redshift`          | [Redshift SQL](https://docs.aws.amazon.com/redshift/latest/dg/cm_chap_SQLCommandRef.html) *(own)* |
| `bigquery`          | [BigQuery SQL](https://cloud.google.com/bigquery/docs/introduction-sql) *(own)* |
| `snowflake`         | [Snowflake SQL](https://docs.snowflake.com/en/sql-reference-commands) *(own)* |
| `postgres`          | [PostgreSQL](https://www.postgresql.org/docs/current/sql.html) *(own)*  |
| `mysql`             | [MySQL](https://dev.mysql.com/doc/refman/8.0/en/sql-statements.html) *(own)* |
| `trino`             | [ANSI SQL (Trino-compatible)](https://trino.io/docs/current/language.html) *(own)* |
