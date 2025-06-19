"""
Reporting Variations Example

This example demonstrates different reporting options for data quality checks
using the Polars backend.
"""

import polars as pl
from dqdq.backends.polars_backend import PolarsBackend
from dqdq.checks import NotNull, Unique
from dqdq.reporting import generate_html_report

def main():
    # Create a sample DataFrame
    df = pl.DataFrame({
        'id': [1, 2, 3, 4, 5],
        'name': ['Alice', 'Bob', None, 'David', 'Eve'],
        'age': [25, 30, 35, 40, 45]
    })

    # Initialize the backend
    backend = PolarsBackend()

    # Perform multiple checks
    checks = [
        NotNullCheck(column='name'),
        UniqueCheck(column='id'),
        RangeCheck(column='age', min_value=18, max_value=50)
    ]

    # Validate and collect results
    results = [backend.validate(df, check) for check in checks]

    # Generate different report formats

    # 1. Console Report (default)
    print("Console Report:")
    for result in results:
        print(result)

    # 2. HTML Report
    html_report = generate_html_report(results, output_format='html')
    with open('data_quality_report.html', 'w') as f:
        f.write(html_report)
    print("\nHTML Report generated: data_quality_report.html")

    # 3. JSON Report
    json_report = generate_html_report(results, output_format='json')
    with open('data_quality_report.json', 'w') as f:
        f.write(json_report)
    print("JSON Report generated: data_quality_report.json")

if __name__ == '__main__':
    main()



print("--------------------------------")
print(results)
print("--------------------------------")
print(results.report("summary"))
print("--------------------------------")
print(results.report("failures"))
print("--------------------------------")
print(results.report("full"))
print("--------------------------------")
print(results.report("statuses"))
print("--------------------------------")
print(results.report("compact"))


print(results.report())
results.print_custom_report()
results.print_custom_report(title="Custom Validation Report", show_details=True, show_execution_times=True)

results.print_custom_report()
print(results)
print(results.report(tz="CET"))
