# PySpark Backend

The `PySparkBackend` is the only `DataFrameBackend` that requires a setup.

You need to pass a working `pyspark.sql.SparkSession` object to an instance of `PySparkBackend` which is then used by the `validate` function as shown below.

```mermaid
flowchart LR
    subgraph PySparkBackend
        SparkSession
    end

    validate --"uses"--> PySparkBackend
```

For details on creating the `pyspark.sql.SparkSession`, refer to the [PySpark Documentation](https://spark.apache.org/docs/latest/sql-getting-started.html).

Also, make sure you have `pyspark` installed when trying to run this. If you don't already have it installed, use either `pip install pyspark` or `pip install hyperdq[pyspark]`.

```python
--8<-- "examples/backends/backend_pyspark.py"
```
