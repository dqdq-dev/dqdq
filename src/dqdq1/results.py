
class ValidationResult:
    def __init__(self, results: List[Dict[str, Any]]):
        self.results = results

    def __repr__(self):
        return f"ValidationResult({self.results})"

class CheckResult():
    def __init__(self) -> None:
        pass