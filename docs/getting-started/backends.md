# Backends

Write your Checks (insert link) once, run them anywhere.

HyperDQ supports a lot of backends.

Conceptually they are split into DataFrameBackends and RemoteBackends.

The logic is that Dataframes are already loaded into memory. Thus the checks run locally.

Data that resides in datalakes and databases though doesn't need to be loaded into memory. The checks can run on the native engine, i.e. data in postgres remains in postgres database instead of than being loaded into a dataframe. Only the check results are returned to the local environment.

This is the list of supported Backends:


Note: Make sure you put "hyperdq[pyspark]" in quotes to ensure it works in all terminals.
