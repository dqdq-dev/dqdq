import boto3

from ..backends import RemoteBackend


class AthenaBackend(RemoteBackend):
    def __init__(self, session: boto3.Session, database: str, workgroup: str = "primary"):
        if not session:
            raise ValueError("AthenaBackend requires a boto3 session.")
        if not database:
            raise ValueError("AthenaBackend requires a database name.")

        self.session = session
        self.database = database
        self.workgroup = workgroup
