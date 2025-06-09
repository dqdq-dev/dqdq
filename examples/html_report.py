
# 3.2 Export as HTML report
import webbrowser  # noqa: E402
from pathlib import Path  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

report_path = Path("dqdq_polars_report.html")
report_path.write_text(results.to_html_report(tz=ZoneInfo("UTC")))

print(f"HTML report written to '{report_path}'")
print(f"Opening '{report_path}' in your standard browser")
print("\n")
webbrowser.open(report_path.resolve().as_uri())

# 3.3 Programmatic post-processing
result_list = results.to_list()
result_df = results.to_polars()
print("Not performing any post-processing")
