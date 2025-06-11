from trino.dbapi import connect
from trino.auth import BasicAuthentication

conn = connect(
    host="your-trino-host",
    port=8080,
    user="your-username",
    catalog="hive",  # or whatever you're using
    schema="default",
    auth=BasicAuthentication("user", "password")
)

cur = conn.cursor()
cur.execute("SELECT * FROM my_table LIMIT 10")
rows = cur.fetchall()
print(rows)
