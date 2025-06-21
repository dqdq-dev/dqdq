# Athena Backend

Using the `AthenaBackend` requires you to setup a connection to your AWS account.

You need to pass a working `pyspark.sql.SparkSession` object to an instance of `PySparkBackend` which is then used by the `validate` function as shown below.

```mermaid
flowchart LR
    subgraph AthenaBackend
        boto3.Session
    end

    validate --"uses"--> AthenaBackend
```

For details on creating the `boto3.session`, refer to the [boto3 Quickstart](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/quickstart.html), [boto3 Documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/session.html) or the [boto3 Reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/core/session.html).

Also, make sure you have `boto3` installed when trying to run this. If you don't already have it installed, use either `pip install boto3` or `pip install hyperdq[athena]`.

## Using a profile

```python
--8<-- "examples/backends/backend_athena.py"
```

## Alternative ways of setting up a connection

```python
--8<-- "examples/demo_athena_session.py"
```
