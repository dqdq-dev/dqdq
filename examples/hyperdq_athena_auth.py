from hyperdq import 

# Mock BaseCheck class for demonstration
class MockCheck:
    def __init__(self, table_name: str):
        self.table_name = table_name
    
    def get_table_names(self) -> List[str]:
        return [self.table_name]

# DataFrame backends
import pandas as pd

# Create sample DataFrames
sample_dfs = {
    "users": pd.DataFrame({"id": [1, 2], "name": ["Alice", "Bob"]}),
    "orders": pd.DataFrame({"user_id": [1, 2], "amount": [100, 200]})
}

# DataFrame backend usage
pandas_backend = PandasBackend(dfs=sample_dfs)

# Valid checks - tables exist
valid_checks = [MockCheck("users"), MockCheck("orders")]
print("using valud checks")
validate_checks(valid_checks, pandas_backend)

# This would raise ValueError - table doesn't exist
try:
    invalid_checks = [MockCheck("users"), MockCheck("nonexistent_table")]
    validate_checks(invalid_checks, pandas_backend)
except ValueError as e:
    print(f"Expected error: {e}")

# Remote backend usage examples - Session-only authentication
import boto3

# 1. Default credentials (perfect for Glue jobs, EC2 instances, environment variables)
athena_default = AthenaBackend()

# 2. Named profile (most common in development)
session_profile = boto3.Session(profile_name='iamadmin-prod-north')
athena_profile = AthenaBackend(session=session_profile)

# 3. Explicit credentials via session
session_explicit = boto3.Session(
    aws_access_key_id='AKIA...',
    aws_secret_access_key='secret...',
    region_name='us-east-1'
)
athena_explicit = AthenaBackend(session=session_explicit)

# 4. Assume role - user handles role assumption
sts_client = boto3.client('sts')
assumed_role = sts_client.assume_role(
    RoleArn='arn:aws:iam::123456789012:role/AthenaRole',
    RoleSessionName='my-athena-session'
)
credentials = assumed_role['Credentials']

session_with_role = boto3.Session(
    aws_access_key_id=credentials['AccessKeyId'],
    aws_secret_access_key=credentials['SecretAccessKey'],
    aws_session_token=credentials['SessionToken'],
    region_name='us-east-1'
)
athena_assume_role = AthenaBackend(session=session_with_role)

# 5. Cross-account with external ID - user handles
cross_account_role = sts_client.assume_role(
    RoleArn='arn:aws:iam::987654321098:role/CrossAccountRole',
    RoleSessionName='cross-account-session',
    ExternalId='my-external-id'
)
cross_credentials = cross_account_role['Credentials']

session_cross_account = boto3.Session(
    aws_access_key_id=cross_credentials['AccessKeyId'],
    aws_secret_access_key=cross_credentials['SecretAccessKey'],
    aws_session_token=cross_credentials['SessionToken']
)
athena_cross_account = AthenaBackend(session=session_cross_account)

# 6. Using environment variables with specific region
session_env_region = boto3.Session(region_name='eu-west-1')
athena_env_region = AthenaBackend(session=session_env_region)

# 7. Multiple profiles for different environments
dev_session = boto3.Session(profile_name='dev')
prod_session = boto3.Session(profile_name='prod')

athena_dev = AthenaBackend(session=dev_session)
athena_prod = AthenaBackend(session=prod_session)

# Any checks can be passed to remote backends
validate_checks([MockCheck("any_table")], athena_default)