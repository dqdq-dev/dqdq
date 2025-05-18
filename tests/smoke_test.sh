#!/bin/bash
set -e  # Exit on any error

# List of optional dependency groups to test
OPTIONAL_GROUPS=("pandas" "polars" "pyspark" "all")
# OPTIONAL_GROUPS=("polars")

# Identify the wheel and tar.gz files (assuming one of each in dist/)
WHEEL_FILE=$(ls dist/*.whl | head -n 1)
TARGZ_FILE=$(ls dist/*.tar.gz | head -n 1)

# Validate that both files exist
if [ -z "$WHEEL_FILE" ]; then
    echo "Error: No .whl file found in dist/"
    exit 1
fi
if [ -z "$TARGZ_FILE" ]; then
    echo "Error: No .tar.gz file found in dist/"
    exit 1
fi

# List of build types to test
BUILD_TYPES=("wheel" "targz")

for GROUP in "${OPTIONAL_GROUPS[@]}"; do
    for BUILD_TYPE in "${BUILD_TYPES[@]}"; do
        # Select the file based on build type
        if [ "$BUILD_TYPE" = "wheel" ]; then
            BUILD_FILE="$WHEEL_FILE"
            BUILD_LABEL="wheel (.whl)"
        else
            BUILD_FILE="$TARGZ_FILE"
            BUILD_LABEL="source (.tar.gz)"
        fi

        # Define a unique temporary virtual environment path for each group and build type
        VENV_DIR=".venv-smoke-test-$GROUP-$BUILD_TYPE"

        echo -e "\nTesting optional dependency group: $GROUP with $BUILD_LABEL"
        echo "Creating isolated environment with uv in $VENV_DIR..."
        uv venv "$VENV_DIR"

        echo "Activating the virtual environment..."
        source "$VENV_DIR/bin/activate"

        echo "Initial package list:"
        uv pip list

        echo "Installing dqdq with [$GROUP] from $BUILD_FILE..."
        uv pip install --force-reinstall "$BUILD_FILE[$GROUP]"

        echo "Package list after installing dqdq[$GROUP]:"
        uv pip list

        echo "Running smoke tests for dqdq[$GROUP] from $BUILD_LABEL..."
        python -c "import dqdq; print('dqdq imported successfully')"
        python -c "from dqdq import SQLCheck; print('SQLCheck:', SQLCheck)"
        python -c "from dqdq import Validator; print('Validator:', Validator)"

        # Test imports specific to the optional dependency group
        case $GROUP in
            "polars")
                python -c "import polars; print('polars installed')"
                python -c "import dqdq; print('dqdq installed')"
                python -c "from dqdq.engines.polars_engine import PolarsEngine; print('PolarsEngine:', PolarsEngine)"
                # python -c "from dqdq.engines.pyspark_engine import PysparkEngine; print('PysparkEngine:', PysparkEngine)"
                # python -c "from dqdq.engines.pandas_engine import PandasEngine; print('PandasEngine:', PandasEngine(checks=None))"
                ;;
            "pandas")
                python -c "import pandas; print('pandas installed')"
                python -c "import dqdq; print('dqdq installed')"
                python -c "from dqdq.engines.pandas_engine import PandasEngine; print('PandasEngine:', PandasEngine)"
                ;;
            "pyspark")
                python -c "import pyspark; print('pyspark installed')"
                python -c "import dqdq; print('dqdq installed')"
                python -c "from dqdq.engines.pyspark_engine import PysparkEngine; print('PysparkEngine:', PysparkEngine)"
                ;;
            "all")
                python -c "import pandas; print('pandas installed')"
                python -c "import polars; print('polars installed')"
                python -c "import pyspark; print('pyspark installed')"
                python -c "import dqdq; print('dqdq installed')"
                python -c "from dqdq.engines.pandas_engine import PandasEngine; print('PandasEngine:', PandasEngine)"
                python -c "from dqdq.engines.polars_engine import PolarsEngine; print('PolarsEngine:', PolarsEngine)"
                python -c "from dqdq.engines.pyspark_engine import PysparkEngine; print('PysparkEngine:', PysparkEngine)"
                ;;
        esac

        echo "Completed tests for $GROUP with $BUILD_LABEL"

        # Clean up this environment before moving to the next test
        deactivate
        rm -rf "$VENV_DIR"
    done
done

echo -e "\nAll smoke tests passed for both wheel and tar.gz builds!"
