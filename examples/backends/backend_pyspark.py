"""
PySpark Backend Example

Demonstrates how to create a PySpark DataFrame and perform
data quality checks using the PySpark backend.
"""

from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, IntegerType, StringType
from dqdq.backends.pyspark_backend import PySparkBackend
from dqdq.validate import validate
from dqdq.checks import NotNull, Unique, SQLCheck

# Create Spark Session and Backend
spark = SparkSession.builder.appName("DataQualityChecks").getOrCreate()
pyspark_backend = PySparkBackend(spark=spark)

# Define example data
data = [
    (1, 'Alice', 25),
    (2, 'Bob', 30),
    (3, None, 35)
]
schema = StructType([
    StructField("id", IntegerType(), False),
    StructField("name", StringType(), True),
    StructField("age", IntegerType(), False)
])
df = spark.createDataFrame(data, schema)

# Define checks
checks = [
    NotNull(column='name'),
    Unique(column='id'),
    SQLCheck(query="SELECT * FROM df WHERE age < 18"),
    SQLCheck(query="SELECT intentionally_wrong_column"),
]

# Validate DataFrame
results = validate(backend=pyspark_backend,
                    checks=checks,
                    df=df)

# Check examples/reporting.py for nicer looking reports
print(results)
print("\n\n")
print(results.report("summary"))
print("\n\n")
print(results.report("full"))

# Stop Spark Session
spark.stop()
