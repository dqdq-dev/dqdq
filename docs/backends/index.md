# Backends

`HyperDQ` works with Dataframes as well as remote data sources.

| API          | Type      | Support | `validate` Argument
| ------------ | --------- | ------- | ------- |
| Polars       | Dataframe | ✅       | `polars` |
| Pandas       | Dataframe | ✅       | `pandas` |
| Pyspark      | Dataframe | ✅       | `pyspark` |
| Dask         | Dataframe | 🛠️     | `dask` |
| AWS Athena   | Remote    | ✅       | `athena` |
| AWS Redshift | Remote    | 🛠️     | `redshift` |
| GCP BigQuery | Remote    | 🛠️     | `bigquery` |
| Snowflake    | Remote    | 🛠️     | `snowflake` |
| Postgres     | Remote    | 🛠️     | `postgres` |
| MySQL        | Remote    | 🛠️     | `mysql` |
| Trino        | Remote    | 🛠️     | `trino` |

When working with Dataframes, the processing takes place where Dataframes already live, i.e. locally in case of `polars`and `pandas`, and in case of `pyspark` according to the `SparkSession`'s definition.

When working with remote backends, the data is processed remotely. Only small samples of check results are transferred to the user's side, even when multiple TBs of data are processed.


```mermaid
flowchart TD
    subgraph User Environment
        direction TB
        A["User calls validate()"]
        R[Receives CheckResults]

        LocalProc["Process DataFrames locally"]
    end

    subgraph Remote Environment
        direction TB
        RemoteProc[Process Tables remotely]
    end

    A --with Dataframe Backend--> LocalProc
    LocalProc --> R

    A --with Remote Backend--> RemoteProc
    RemoteProc --Sample of failed rows only--> R

```

To access data in remote backends you need to setup connections. To do so:

1. Create a connection as usual
2. Pass the connection to an instance of the specific Backend class
3. Pass it to the `validate` function

The following sections shows examples of *how* to do that. You can also refer to the [example scripts on GitHub]().

The general idea is to have loose coupling with remote environments, but to give users guidance with how to get started.
