import polars as pl
import pytest

from dqdq import Unique, validate


@pytest.fixture
def df_input() -> pl.DataFrame:
    df_input = pl.DataFrame({"id": [1, None, 3], "name": ["Alice", "Bob", "Charlie"]})
    return df_input


@pytest.fixture
def unique_test() -> Unique:
    return Unique(column="id")


def test_polars_backend_unique(df_input, unique_test):
    # Arrange
    checks = [unique_test]

    # Act
    result = validate(df=df_input, checks=checks, backend="polars")

    # Assert
    print(result)


def test_polarsbackend_fails_on_non_df():
    df_input = "not_a_df"
    checks = [Unique(column="id")]

    with pytest.raises(TypeError, match="not a Polars DataFrame"):
        validate(df=df_input, checks=checks, backend="polars")
