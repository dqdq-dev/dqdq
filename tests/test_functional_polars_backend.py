import polars as pl
import pytest
from src.dqdq.functional.backends.polars_backend import _run_not_null, _run_unique
from src.dqdq.functional.validate import validate
from src.dqdq.functional.checks import NotNull, Unique

@pytest.fixture
def sampleDf():
    """Fixture for a sample DataFrame with null and duplicate values."""
    return pl.DataFrame({
        "id": [1, None, 3],
        "name": ["Alice", "Bob", "Charlie"]
    })

@pytest.fixture
def sampleDfWithDuplicates():
    """Fixture for a sample DataFrame with duplicate values."""
    return pl.DataFrame({
        "id": [1, 1, 2],
        "name": ["Alice", "Alice", "Bob"]
    })

@pytest.fixture
def sampleDfNoNulls():
    """Fixture for a sample DataFrame with no null values."""
    return pl.DataFrame({"id": [1, 2, 3]})

def testRunNotNull_WithNullValues_ReturnsRowsWithNulls(sampleDf):
    # Arrange
    expected = pl.DataFrame({"id": [None], "name": ["Bob"]})
    
    # Act
    result = _run_not_null(sampleDf, "id")
    
    # Assert
    pl.testing.assert_frame_equal(result.df_result, expected)

def testRunNotNull_WithNullValues_HasNoError(sampleDf):
    # Arrange
    # Act
    result = _run_not_null(sampleDf, "id")
    
    # Assert
    assert result.error_message is None

def testRunNotNull_WithNullValues_HasNoDetails(sampleDf):
    # Arrange
    # Act
    result = _run_not_null(sampleDf, "id")
    
    # Assert
    assert result.details is None

def testRunNotNull_WithInvalidColumn_ReturnsNoneDataframe(sampleDfNoNulls):
    # Arrange
    # Act
    result = _run_not_null(sampleDfNoNulls, "invalid_col")
    
    # Assert
    assert result.df_result is None

def testRunNotNull_WithInvalidColumn_ReturnsErrorMessage(sampleDfNoNulls):
    # Arrange
    # Act
    result = _run_not_null(sampleDfNoNulls, "invalid_col")
    
    # Assert
    assert "ColumnNotFoundError" in result.error_message

def testRunUnique_WithDuplicateIds_ReturnsDuplicateRows(sampleDfWithDuplicates):
    # Arrange
    expected = pl.DataFrame({"id": [1], "count": [2]})
    
    # Act
    result = _run_unique(sampleDfWithDuplicates, ["id"])
    
    # Assert
    pl.testing.assert_frame_equal(result.df_result, expected)

def testRunUnique_WithDuplicateIds_HasNoError(sampleDfWithDuplicates):
    # Arrange
    # Act
    result = _run_unique(sampleDfWithDuplicates, ["id"])
    
    # Assert
    assert result.error_message is None

def testRunUnique_WithDuplicateIds_HasQueryDetails(sampleDfWithDuplicates):
    # Arrange
    # Act
    result = _run_unique(sampleDfWithDuplicates, ["id"])
    
    # Assert
    assert "SELECT id, COUNT(*) AS count" in result.details

def testValidate_WithNotNullCheck_ReturnsCorrectDataframe(sampleDf):
    # Arrange
    checks = [NotNull(column="id")]
    expected = pl.DataFrame({"id": [None], "name": ["Bob"]})
    
    # Act
    results = validate(checks, {"df_default": sampleDf})
    
    # Assert
    pl.testing.assert_frame_equal(results[0].df_result, expected)

def testValidate_WithNotNullCheck_HasCorrectCheck(sampleDf):
    # Arrange
    checks = [NotNull(column="id")]
    
    # Act
    results = validate(checks, {"df_default": sampleDf})
    
    # Assert
    assert results[0].check.column == "id"

def testValidate_WithUniqueCheck_ReturnsEmptyDataframeForUniqueValues(sampleDf):
    # Arrange
    checks = [Unique(columns=["name"])]
    expected = pl.DataFrame({"name": [], "count": []}, schema={"name": pl.String, "count": pl.Int64})
    
    # Act
    results = validate(checks, {"df_default": sampleDf})
    
    # Assert
    pl.testing.assert_frame_equal(results[0].df_result, expected)

def testValidate_WithInvalidColumn_ReturnsNoneDataframe(sampleDfNoNulls):
    # Arrange
    checks = [NotNull(column="invalid_col")]
    
    # Act
    results = validate(checks, {"df_default": sampleDfNoNulls})
    
    # Assert
    assert results[0].df_result is None

def testValidate_WithInvalidColumn_ReturnsErrorMessage(sampleDfNoNulls):
    # Arrange
    checks = [NotNull(column="invalid_col")]
    
    # Act
    results = validate(checks, {"df_default": sampleDfNoNulls})
    
    # Assert
    assert "ColumnNotFoundError" in results[0].error_message