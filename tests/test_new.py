from dqdq import new_interface, PolarsBackend, SQLCheck


def test_run():

    check = SQLCheck(
        query="select 1",
        name="hello"
    )

    new_interface.validate_checks(checks=[check],
                                  backend=PolarsBackend())