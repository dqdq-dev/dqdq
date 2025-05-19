from dqdq import *

# Simulate Athena table references (no local DataFrames)
# Assume tables "schema.df" and "schema.users", "schema.orders" exist in Athena

# Validator 1
validator = Validator(backend=AthenaBackend())
checks = [
    UniquenessCheck(columns="id", table="schema.df"),
    SQLCheck(name="mein SQL", query="select * from schema_df where amount between 100 and 200"),
    GreaterThanCheck(column="amount", threshold=0, name="Positive amount", table="schema.df"),
]
validator.add_checks(checks)
results = validator.run()
print(results)

# Validator 2
validator2 = Validator(backend=AthenaBackend())
validator2.add_check(UniquenessCheck(columns="id", table="schema.users"))
validator2.add_check(UniquenessCheck(columns="order_id", table="schema.orders"))
validator2.add_check(GreaterThanCheck(column="amount", threshold=0, name="positive", table="schema.users"))
validator2.add_check(SQLCheck(name="mein SQL", query="select * from schema_users where id = 2"))
results2 = validator2.run()
print(results2)
