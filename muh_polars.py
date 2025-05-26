import polars as pl

from dqdq import *

df_users = pl.DataFrame({"id": [1, 2, 2], "amount": [100, 200, -50]})
df_orders = pl.DataFrame({"order_id": [1, 2, 4], "amount": [100, 200, -50]})

checks = [
    UniquenessCheck(columns="id"),
    SQLCheck(name="mein SQL", query="select * from df where amount between 100 and 200"),
    GreaterThanCheck(column="amount", threshold=0, name="Positive amount", table="df"),
    NotNull(columns=["id"]),
    NotNull(columns=["amounttt"]),
]

print("--validator 1")
validator = Validator(backend=PolarsBackend(), checks=checks, df=df_users)
# validator.on_data(dfs={"df": df_users})
# validator.on_data(df=df_users)
# validator.on_data(df = df_users, dfs={"df": df_users})


# validator.add_checks(checks)
# validator.add_check(UniquenessCheck(columns="id", table="df"))
# validator.add_check(SQLCheck(name="mein SQL", query="select * from df where amount between 100 and 200"))
# validator.add_check(GreaterThanCheck(column="amount", threshold=0, name="Positive amount", table="df"))
results = validator.run()
print(results)

report1 = results.to_html_report()
with open("report_polars1.html", "w") as f:
    f.write(report1)

print("--validator2")
checks2 = [
    UniquenessCheck(columns="id", table="users"),
    UniquenessCheck(columns="order_id", table="orders"),
    UniquenessCheck(columns="order_id", table="orders", name="unique2"),
    GreaterThanCheck(column="amount", threshold=0, table="users"),
    SQLCheck(name="mein SQL", query="select * from users where id == 2"),
    RangeCheck(column="amount", min_val=0, max_val=100, table="users"),
]
validator2 = Validator(backend=PolarsBackend(), dfs={"users": df_users, "orders": df_orders}, checks=checks2)
# validator2.add_check(UniquenessCheck(columns="id", table="users"))
# validator2.add_check(UniquenessCheck(columns="order_id", table="orders"))
# validator2.add_check(UniquenessCheck(columns="order_id", table="orders", name="unique2"))
# validator2.add_check(GreaterThanCheck(column="amount", threshold=0, name="positive", table="users"))
# validator2.add_check(SQLCheck(name="mein SQL", query="select * from users where id == 2"))
# print("BEFORE RESETTING")
# validator2.on_data(dfs={"users": df_users})
# print("AFTER RESETTING")
results2 = validator2.run()
print(results2)


print(len(results2.results))


report = results2.to_html_report()
with open("report_polars.html", "w") as f:
    f.write(report)

# print("--validator3")
# checks = checks +  [SQLCheck(name="falschcheck",
#              query="kein_echtes_sql_sondern_fehler")]

# validator3 = Validator(backend=PolarsBackend(), checks=checks, df=df_users)
# # validator3.on_data(df=df_users)
# results3 = validator3.run()
# from pprint import pprint
# pprint(results3)
