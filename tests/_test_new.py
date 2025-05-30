from dqdq import PolarsBackend, SQLCheck, new_interface


def test_run():
    check = SQLCheck(query="select 1", name="hello")

    new_interface.validate_checks(checks=[check], backend=PolarsBackend())
