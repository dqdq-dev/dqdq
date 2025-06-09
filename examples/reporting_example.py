import polars as pl
from dqdq.checks import NotNull, SeverityLevel
from dqdq.validate import validate
from dqdq.reporting import generate_html_report
from dqdq.results import ReportConfig

# Sample Data Setup
df_users = pl.DataFrame({
    "user_id": [1, None, 3, 4, 5],
    "name": ["Alice", "Bob", None, "David", "Eve"],
    "email": ["alice@test.com", "bob@test.com", "charlie@test.com", None, "eve@test.com"],
    "age": [25, 30, None, 35, 28],
    "department": ["Engineering", "Sales", "Engineering", "Marketing", None]
})

checks = [
    NotNull(column="user_id", name="User ID required", severity=SeverityLevel.CRITICAL),
    NotNull(column="name", name="Name required", severity=SeverityLevel.WARNING),
]

results = validate(checks=checks, backend="polars", df=df_users)

# =============================================================================
# Comprehensive Reporting Examples
# =============================================================================

print("=" * 60)
print("COMPREHENSIVE REPORTING EXAMPLES")
print("=" * 60)

# 1. Default string representation
print("\n1. Default Results String Representation:")
print(results)

# 2. All available report types using the legacy interface
print("\n2. Summary Report:")
print(results.report("summary"))

print("\n3. Failures Only Report:")
print(results.report("failures"))

print("\n4. Full Detailed Report:")
print(results.report("full"))

print("\n5. Status Overview Report:")
print(results.report("statuses"))

print("\n6. Compact Report:")
print(results.report("compact"))

print("\n7. Report with Different Timezone:")
print(results.report("summary", tz="CET"))

# 3. Custom report configurations
print("\n8. Custom Report - Failures Only with Details:")
custom_config = ReportConfig(
    title="Critical Issues Report - Polars Backend",
    show_passed=False,
    show_details=True,
    show_execution_times=True,
    max_sample_rows=5,
    use_emojis=True
)
print(results.custom_report(custom_config))

print("\n9. Quick Summary:")
print(results.quick_summary(title="Quick Validation Summary - Polars"))

print("\n10. Failures Only with Details:")
print(results.failures_only(title="Issues Found - Polars", show_details=True))

# 4. Rich console output examples
print("\n" + "=" * 60)
print("RICH CONSOLE OUTPUT EXAMPLES")
print("=" * 60)

print("\n11. Rich Default Report:")
results.print_report()

print("\n12. Rich Custom Report:")
results.print_custom_report(
    title="Comprehensive Validation Results - Polars Backend",
    show_details=True,
    show_execution_times=True,
    timezone="UTC"
)

print("\n13. Rich Quick Summary:")
results.print_quick_summary(title="Quick Overview - Polars")

print("\n14. Rich Failures Only:")
results.print_failures_only(title="Issues Requiring Attention - Polars")

# 5. HTML Report Generation
print("\n" + "=" * 60)
print("HTML REPORT GENERATION")
print("=" * 60)

html_report = generate_html_report(
    results, 
    max_rows=10, 
    title="Comprehensive Validation Report - Polars Backend"
)

with open("reporting_example.html", "w") as f:
    f.write(html_report)
print("HTML report saved to: reporting_example.html")
