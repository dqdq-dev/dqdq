# Is it safe to use dynamic SQL?

**TL;DR:** 
- Safe for ETL pipelines where developers control the SQL statement entirely, i.e. no external input reaches it.
- Not safe for user-facing applications that take external input.

___

SQL injection is a critical security concern when __**user input**__ flows into SQL queries, but the risk profile differs significantly between user-facing applications and internal ETL workflows.

Unfortunately, such security concerns are often a) used as a weaponized fig-leaf to attack somethign b) taken out of a context where they make sense and applied to another context where they do not. So let's address this concern.

## ETL pipelines and data workflows: ✅ Generally Safe*

This library is designed for ETL work where SQL queries are written by developers, not constructed from user input. Using this library is equivalent to writing SQL queries directly in tools like PySpark, DuckDB, Polars, or database interfaces like Athena and DBeaver.
If you're comfortable writing dynamic SQL like the following in your existing data pipeline code, this library doesn't introduce additional risk:

```python
# Common patterns in data pipelines - same risk profile
# PySpark
spark.sql(f"SELECT * FROM events WHERE date >= '{start_date}'")

# DuckDB + Polars  
con.execute(f"SELECT * FROM {table_name} WHERE status = 'active'").pl()

# This library follows the same pattern
```

The library builds SQL dynamically, just like you'd manually construct queries in the pipeline code above. The key assumption is that the SQL query comes from trusted developer code, not external user input.

This caveat isn't special to this library - it applies to any code that generates SQL dynamically, including most ETL pipelines. We address this explicitly because "dynamic SQL" rightfully triggers security concerns, even in contexts where using dynamic SQL was already permitted and considered safe (like internal ETL pipeline code).

## User-facing applications: ❌ Not Appropriate

Don't use this library in client-facing code like web APIs or applications that process user input. It doesn't implement SQL injection protections because it's not designed for that use case.
For user-facing scenarios:

- Use parameterized queries or prepared statements
- Implement proper input validation with libraries like `pydantic` or `marshmallow`
- Consider ORMs that handle SQL injection protection
- Never use string concatenation with user-provided data

The fundamental principle is this: SQL injection protection is essential when user input influences query construction, but internal ETL tools operate in a trusted environment where developers control the SQL generation logic end-to-end. Simply put: With internal ETL pipelines dynamic SQL only becomes a problem when an attacker already gained the rights to edit and execute code anyway. At this point, is meaningless as a defense mechanism.

## Edge Cases

*Input parameters in internal pipelines, that reach SQL generation: If your ETL pipeline accepts external parameters that could be manipulated by untrusted sources, those inputs should be validated before reaching relevant pipeline code - but this is, again, a general input validation concern, not specific to this library.

### Edge Case Example

An example:

```python
# `query` is an unsanitized input parameter to the script
spark.sql(query)
```
This would give an attacker, who is priviledged to execute this script but not manipulate it, attack surface to execute any query he wants with the job's permissions. Note though, that this has nothing to do with `hyperdq` in particular, but is a more general concern that needs to be handled separately.

In contrast:
```python
df_filtered = spark.sql("SELECT * from df WHERE category = 'abc'")
```
This usage of SQL is totally fine because there is no way to manipulate it.

Similarly the following is equally safe, because again it can't be manipulated externally.

```python
from hyperdq import SQLCheck
checks = [
    SQLCheck(query="SELECT * from df WHERE category = 'abc'")
]
```