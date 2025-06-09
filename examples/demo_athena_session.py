"""
The following isn't specific to dqdq.
It's rather a guide to help you with setting up a boto3 Session, which is 
needed for using the AthenaBackend.

You can also find more information on e.g.
- https://boto3.amazonaws.com/v1/documentation/api/latest/guide/session.html
- https://boto3.amazonaws.com/v1/documentation/api/latest/guide/configuration.html
"""

import boto3
from dqdq.backends.athena_backend import AthenaBackend

# 1. Default credentials
# Useful for:
# - AWS runtimes: Glue jobs, EC2 instances, Lambda Functions...
# - credentials supplied via environment variables
# - using named profile called "default"
athena_backend_default = AthenaBackend()

# 2. Using environment variables with specific region
session_env_region = boto3.Session(region_name="eu-west-1")
athena_backend_env_region = AthenaBackend(session=session_env_region)

# 3. Named profile (most common in development)
# These are typically defined in ~/.aws/credentials
session_profile = boto3.Session(profile_name="my-named-profile")
athena_backend_backend = AthenaBackend(session=session_profile)

# 4. Explicit credentials via session
# Remember to ensure secure handling of credentials in a real use case
session_explicit = boto3.Session(
    aws_access_key_id="AKIA...",
    aws_secret_access_key="secret...",
    region_name="us-east-1"
)
athena_backend_explicit = AthenaBackend(session=session_explicit)

# 5. Assume role - user handles role assumption
sts_client = boto3.client("sts")
assumed_role = sts_client.assume_role(
    RoleArn="arn:aws:iam::123456789012:role/AthenaRole", RoleSessionName="my-athena-session"
)
credentials = assumed_role["Credentials"]

session_with_role = boto3.Session(
    aws_access_key_id=credentials["AccessKeyId"],
    aws_secret_access_key=credentials["SecretAccessKey"],
    aws_session_token=credentials["SessionToken"],
    region_name="us-east-1",
)
athena_backend_assume_role = AthenaBackend(session=session_with_role)

# 6. Cross-account with external ID - user handles
sts_client = boto3.client("sts")
cross_account_role = sts_client.assume_role(
    RoleArn="arn:aws:iam::987654321098:role/CrossAccountRole",
    RoleSessionName="cross-account-session",
    ExternalId="my-external-id",
)
cross_credentials = cross_account_role["Credentials"]

session_cross_account = boto3.Session(
    aws_access_key_id=cross_credentials["AccessKeyId"],
    aws_secret_access_key=cross_credentials["SecretAccessKey"],
    aws_session_token=cross_credentials["SessionToken"],
)
athena_backend_cross_account = AthenaBackend(session=session_cross_account)

# 7. Multiple profiles for different environments
dev_session = boto3.Session(profile_name="dev")
prod_session = boto3.Session(profile_name="prod")

athena_backend_dev = AthenaBackend(session=dev_session)
athena_backend_prod = AthenaBackend(session=prod_session)
