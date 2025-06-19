# Dependencies

> [!TIP]
> For supported backends (DataFrames, Datalakes and Databases), see this page instead.

HypderDQ has few core dependencies, most of them only used for generating reports.

Here they are listed together with their internal usage:

Library | Internal usage
-- | --
polars | Representing identified data quality issues in `CheckResult` objects
duckdb | Running some of the checks on Polars, Pandas and Dask dataframes
rich | Generating CLI reports (insert link to docs)
jinja2 | Generating HTML reports (insert link to docs)
markupsafe | Generating HTML reports (insert link to docs)
sqlparse | Generating HTML reports (formatting SQL queries within)


Note: Make sure you put "hyperdq[pyspark]" in quotes to ensure it works in all terminals.
