from src.dqdq import Validator
from src.dqdq import SQLCheck
from src.dqdq.backends import PolarsBackend
import polars as pl



def test_simple() -> None:

    df = pl.DataFrame({"id": [1, 1, 2]})
    check = UniquenessCheck("Unique IDs", "id")
    validator = Validator([check], backend=PolarsBackend())

    checks = [
        SQLCheck(name="check 1",
                 query = "SELECT * FROM df"),
        SQLCheck(name="check 2"),
    ]
    validator = Validator(checks=checks)
    print(validator)