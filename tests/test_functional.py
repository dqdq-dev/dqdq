from dqdq.core import validate_checks

import pandas as pd
df_users = pd.DataFrame({"id": [1, 2, None, 4], "name": ["Alice", "Bob", "Charlie", None]})
df_orders = pd.DataFrame({"user_id": [1, 2], "amount": [100, 200]})
df_dict = {"users": df_users, "orders": df_orders}



results = validate_checks(
    checks=mychecks,
    dfs=df_dict,
    backend="pandas",
)


# results = validate_checks(
#     checks=mychecks,
#     dfs=df_dict,
#     backend="athena",
#     backend_options={
#         "session": boto3.Session(...),
#         "database": "my_db",
#         "workgroup": "my_workgroup"
#     }
# )
