# Built-in Checks

## List of Built-in Checks

You can implement everything using only [SQLCheck](checks/sql_check), since it gives you full SQL flexibility.

But for convenience, `HyperDQ` includes the following built-in, unit-tested checks.

!!! note "Multi-DF or remote data"
    For multi-df or remote use cases, just add the `table=` argument (except for `SQLCheck`, which doesn't need one).

For complete example implementations, see also: [`examples/checks`](examples/checks)

Check <span style="visibility:hidden">avoidlinebreak</span>| Description | Example (single df)
---|---|---
`SQLCheck` | Any SQL query. Fails if query returns any rows. | `SQLCheck(query="SELECT ...")`
`SQLFilter` | Shortcut for `SELECT * FROM df WHERE {expr}` | `SQLFilter(expr="col_name < 0")`
`Unique` (single col) | Column must have unique values | `Unique(column="id")`
`Unique` (multi col) | Combined values across columns must be unique | `Unique(columns=["a", "b"])`
`UniqueAll` | Whole row must be unique | `UniqueAll()`
`UniqueAllExcept` | All but excluded columns must be unique | `UniqueAllExcept(exclude_columns=["t"])`
`NotNull` | Column must not contain nulls | `NotNull(column="x")`
`NotNullAnd` | At least one of the listed columns must be non-null | `NotNullAnd(columns=["a", "b"])`
`NotNullOr` | None of the listed columns should be entirely null per row | `NotNullOr(columns=["a", "b"])`
