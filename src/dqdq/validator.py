from typing import List, Dict, Any, Optional
from .checks import BaseCheck, UniquenessCheck, RangeCheck, SQLCheck, IsInCheck
from .backends import Backend, RemoteBackend, DataFrameBackend
from .results import ValidationResults, CheckResult
from .internal_validation import validate_check
from typeguard import typechecked

@typechecked
class Validator:
    def __init__(self, backend: Backend, checks: Optional[List[BaseCheck]] = None):
        self.backend = backend
        self.checks: List[BaseCheck] = [] if not checks else checks
        self.dfs: Dict[str, Any] = {}
        self.data_registered = False

    def on_data(self, df: Optional[Any] = None, dfs: Optional[Dict[str, Any]] = None) -> 'Validator':
        """Register DataFrames using either a single df or a dictionary of named dfs."""
        if isinstance(self.backend, RemoteBackend):
            raise ValueError(
                f"on_data() is not supported for remote backends like the `{type(self.backend).__name__}` specified for this validator. "
                "Remote backends (e.g., AthenaBackend, BigQueryBackend) operate on remote tables, not local DataFrames. "
                "Specify table names directly in checks, e.g., UniquenessCheck(columns='id', table='schema.table')."
            )
        
        if (df is not None and dfs is not None) or (df is None and dfs is None):
            raise ValueError("Provide either a single DataFrame with 'df' or a dictionary with 'dfs', not both or neither.")
        
        if df is not None:
            self.dfs = {"df": df}
        else:
            if not dfs:
                raise ValueError("The 'dfs' dictionary cannot be empty. Provide named DataFrames, e.g., dfs={'users': df_users, 'orders': df_orders}.")
            self.dfs = dfs
        
        # Validate existing checks against new data (relevant when called again after adding checks)
        if self.checks:
            new_dfs = {"df": df} if df is not None else dfs or {}
            errors = []
            for check in self.checks:
                try:
                    validate_check(check, new_dfs, self.backend)
                except ValueError as e:
                    errors.append(f"Check '{check.get_name()}' failed: {str(e)}")
            if errors:
                raise ValueError("Data update failed due to validation errors in existing checks:\n- " + "\n- ".join(errors))

        self.data_registered = True
        return self

    def add_check(self, check: BaseCheck) -> 'Validator':
        """Add a single check with validation."""
        if self.data_registered:
            validate_check(check, self.dfs, self.backend)
        self.checks.append(check)
        return self

    def add_checks(self, checks: List[BaseCheck]) -> 'Validator':
        """Add multiple checks, validating each."""
        for check in checks:
            self.add_check(check)
        return self

    def run(self) -> ValidationResults:
        """Execute all registered checks on the registered DataFrames."""
        if not self.checks:
            raise ValueError("No checks registered. Add checks using add_check() or add_checks(), e.g., add_check(UniquenessCheck(columns='id')).")
        if not self.dfs:
            raise ValueError("No DataFrames registered. Register DataFrames using on_data(), e.g., on_data(df=df) or on_data(dfs={'users': df_users}).")

        # Validate checks if data was registered after adding checks
        if self.data_registered:
            for check in self.checks:
                validate_check(check, self.dfs, self.backend)

        results = []

        for check in self.checks:
            table_name = check.get_table()
            df = self.dfs.get(table_name) if table_name in self.dfs else None

            if isinstance(check, UniquenessCheck):
                result = self.backend.run_uniqueness_check(check, df, table_name)
            elif isinstance(check, RangeCheck):
                result = self.backend.run_range_check(check, df, table_name)
            elif isinstance(check, SQLCheck):
                result = self.backend.run_sql_check(check, self.dfs, table_name)
            elif isinstance(check, IsInCheck):
                result = self.backend.run_isin_check(check, self.dfs, table_name)
            else:
                result = CheckResult(check.get_name(), False, "Unknown check type")
            
            results.append(result)

        return ValidationResults(results)