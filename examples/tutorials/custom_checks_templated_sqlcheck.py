class EmailNotNull(SQLCheck):
    def __init__(self):
        super().__init__("SELECT * FROM {df} WHERE email IS NULL")
