# Results & Reporting

After running your data quality checks, dqdq provides multiple ways to analyze and report the results. This guide covers all the options for understanding and sharing your validation outcomes.

## ValidationResult Overview

The `ValidationResult` object is returned by the `validate()` function and contains all information about your check outcomes:

```python
from dqdq import SQLCheck, validate
import pandas as pd

df = pd.DataFrame({
    "id": [1, 2, None],
    "email": ["alice@example.com", "invalid-email", "bob@example.com"]
})

checks = [
    SQLCheck("No missing IDs", "SELECT * FROM df WHERE id IS NULL"),
    SQLCheck("Valid emails", "SELECT * FROM df WHERE email NOT LIKE '%@%.%'")
]

results = validate(checks=checks, backend="pandas", df=df)
```

## Quick Status Checks

### Basic Summary

```python
# Quick overview
print(results)
# Output: ValidationResult(total=2, passed=1, failed=1, errors=0)

# Boolean checks
print(f"All passed: {results.all_passed()}")  # False
print(f"Any failed: {results.any_failed()}")  # True
print(f"Any errors: {results.any_errors()}")  # False
```

### Detailed Counts

```python
print(f"Total checks: {results.total_checks_count}")
print(f"Passed: {results.passed_checks_count}")
print(f"Failed: {results.failed_checks_count}")
print(f"Errors: {results.execution_errors_count}")
print(f"Critical failures: {results.critical_failures_count}")
print(f"Warning failures: {results.warning_failures_count}")
```

## Console Reporting

### Rich Console Output

dqdq provides beautiful console output using the Rich library:

```python
# Detailed console report with colors and formatting
results.print_custom_report()
```

This displays:
- ✅ **Status summary** with color-coded results
- 📊 **Summary table** with counts by category
- 📋 **Detailed check results** with status indicators
- 🔍 **Sample failed rows** for debugging

### Customizable Console Reports

Control what's displayed in console reports:

```python
from dqdq.results import ReportConfig

# Custom configuration
config = ReportConfig(
    title="Data Quality Report - Customer Data",
    timezone="EST",
    show_passed=False,  # Hide passed checks
    show_details=True,  # Show sample failed rows
    max_sample_rows=5,  # Show up to 5 failed rows
    use_emojis=True     # Use emoji status indicators
)

results.print_custom_report(config)
```

### Quick Summary Options

```python
# Just the summary, no individual check details
results.print_quick_summary(title="Customer Data Validation")

# Only failed checks
results.print_failures_only(show_details=True)
```

## HTML Reports

### Basic HTML Report

Generate rich HTML reports for sharing and documentation:

```python
from dqdq.reporting import generate_html_report

# Generate HTML report
html_report = generate_html_report(results)

# Save to file
with open("data_quality_report.html", "w") as f:
    f.write(html_report)
```

### HTML Report Features

The HTML report includes:

- **Executive Summary** - High-level pass/fail status
- **Interactive Details** - Expandable sections for each check
- **Sample Data** - Failed rows with syntax highlighting
- **Timestamps** - When the validation was performed
- **Responsive Design** - Works on desktop and mobile

### Customizing HTML Reports

```python
# Custom title and timezone
html_report = generate_html_report(
    results,
    title="Weekly Data Quality Report",
    timezone="UTC"
)

# Include additional metadata
html_report = generate_html_report(
    results,
    title="Customer Database Validation",
    description="Validation of customer data after ETL process",
    include_query_details=True  # Show SQL queries in report
)
```

## Programmatic Access

### Working with Individual Results

Access individual check results for custom processing:

```python
# Iterate through all results
for check_result in results.total_checks:
    print(f"Check: {check_result.check.name}")
    print(f"Status: {check_result.status}")
    if check_result.status == "FAILED":
        print(f"Failed rows: {len(check_result.df_result)}")

# Access specific result categories
failed_results = results.failed_checks
passed_results = results.passed_checks
error_results = results.execution_errors
```

### Converting to DataFrames

Convert results to DataFrames for analysis:

```python
# Convert all results to a summary DataFrame
summary_df = results.to_dataframe()
print(summary_df)

# Example output:
#     check_name    status severity  failed_rows
# 0  No missing IDs  PASSED CRITICAL           0
# 1  Valid emails    FAILED CRITICAL           1
```

### Extracting Failed Data

Get the actual failed rows for further analysis:

```python
for check_result in results.failed_checks:
    print(f"\nFailed check: {check_result.check.name}")
    if check_result.df_result is not None:
        print("Failed rows:")
        print(check_result.df_result)
        
        # Convert to pandas for analysis
        failed_df = check_result.df_result.to_pandas()  # If using Polars
        print(f"Failed row count: {len(failed_df)}")
```

## Report Customization

### Severity-Based Reporting

Focus on different severity levels:

```python
# Only critical failures
critical_failures = results.critical_failures
if critical_failures:
    print("CRITICAL ISSUES FOUND:")
    for failure in critical_failures:
        print(f"- {failure.check.name}")

# Only warnings
warnings = results.warning_failures
if warnings:
    print("WARNINGS:")
    for warning in warnings:
        print(f"- {warning.check.name}")
```

### Time-Based Reporting

Include timing information:

```python
# Show when validation was performed
print(f"Validation performed at: {results.created_utc}")

# Convert to different timezone
import pytz
est = pytz.timezone('US/Eastern')
local_time = results.created_timezone('US/Eastern')
print(f"Local time: {local_time}")
```

### Custom Report Formats

Create your own report format:

```python
def custom_report(results):
    """Generate a custom text report"""
    lines = []
    lines.append("=" * 50)
    lines.append("DATA QUALITY VALIDATION REPORT")
    lines.append("=" * 50)
    
    # Summary
    lines.append(f"Total Checks: {results.total_checks_count}")
    lines.append(f"Status: {'PASS' if results.all_passed() else 'FAIL'}")
    lines.append("")
    
    # Failed checks only
    if results.failed_checks:
        lines.append("FAILED CHECKS:")
        for check in results.failed_checks:
            severity = "🔴" if check.check.severity == "CRITICAL" else "🟡"
            lines.append(f"{severity} {check.check.name}")
            if check.df_result is not None:
                lines.append(f"   Failed rows: {len(check.df_result)}")
        lines.append("")
    
    # Passed checks
    if results.passed_checks:
        lines.append(f"✅ {len(results.passed_checks)} checks passed")
    
    return "\n".join(lines)

# Use custom report
print(custom_report(results))
```

## Integration Patterns

### Email Notifications

Send email notifications on failures:

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_failure_notification(results):
    if not results.all_passed():
        # Generate HTML report
        html_report = generate_html_report(results)
        
        # Create email
        msg = MIMEMultipart('alternative')
        msg['Subject'] = "Data Quality Check Failed"
        msg['From'] = "data-team@company.com"
        msg['To'] = "alerts@company.com"
        
        # Add HTML report as attachment
        html_part = MIMEText(html_report, 'html')
        msg.attach(html_part)
        
        # Send email (configure SMTP settings)
        # smtp_server.send_message(msg)

# Use in your pipeline
results = validate(checks=checks, backend="pandas", df=df)
send_failure_notification(results)
```

### Slack Integration

Post results to Slack:

```python
import requests
import json

def post_to_slack(results, webhook_url):
    if not results.all_passed():
        message = {
            "text": "Data Quality Check Failed",
            "attachments": [
                {
                    "color": "danger",
                    "fields": [
                        {
                            "title": "Failed Checks",
                            "value": str(results.failed_checks_count),
                            "short": True
                        },
                        {
                            "title": "Total Checks", 
                            "value": str(results.total_checks_count),
                            "short": True
                        }
                    ]
                }
            ]
        }
        
        requests.post(webhook_url, json=message)

# Use in your pipeline
webhook_url = "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
post_to_slack(results, webhook_url)
```

### Database Logging

Store results in a database for tracking:

```python
import sqlite3
from datetime import datetime

def log_results_to_db(results, db_path="data_quality.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS validation_runs (
            id INTEGER PRIMARY KEY,
            timestamp TEXT,
            total_checks INTEGER,
            passed_checks INTEGER,
            failed_checks INTEGER,
            execution_errors INTEGER,
            overall_status TEXT
        )
    """)
    
    # Insert run summary
    cursor.execute("""
        INSERT INTO validation_runs 
        (timestamp, total_checks, passed_checks, failed_checks, execution_errors, overall_status)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        results.created_utc.isoformat(),
        results.total_checks_count,
        results.passed_checks_count,
        results.failed_checks_count,
        results.execution_errors_count,
        "PASS" if results.all_passed() else "FAIL"
    ))
    
    conn.commit()
    conn.close()

# Use in your pipeline
log_results_to_db(results)
```

## Best Practices

### 1. Choose the Right Report Format

```python
# For interactive development
results.print_custom_report()

# For automated pipelines
if not results.all_passed():
    html_report = generate_html_report(results)
    send_notification(html_report)

# For data analysis
summary_df = results.to_dataframe()
failed_data = [r.df_result for r in results.failed_checks]
```

### 2. Handle Different Severity Levels

```python
# Different actions based on severity
if results.critical_failures_count > 0:
    # Stop processing, send alerts
    raise Exception("Critical data quality issues found")
elif results.warning_failures_count > 0:
    # Log warnings but continue
    print(f"Found {results.warning_failures_count} warnings")
    results.print_failures_only()
```

### 3. Provide Context in Reports

```python
# Add context to your reports
html_report = generate_html_report(
    results,
    title=f"Data Quality Report - {dataset_name}",
    description=f"Validation of {len(df)} records from {source_system}",
    include_metadata={
        "Dataset": dataset_name,
        "Source": source_system,
        "Record Count": len(df),
        "Validation Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
)
```

### 4. Archive Reports for Compliance

```python
from datetime import datetime
import os

# Create timestamped reports
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
report_dir = "data_quality_reports"
os.makedirs(report_dir, exist_ok=True)

# Save HTML report
html_report = generate_html_report(results)
with open(f"{report_dir}/dq_report_{timestamp}.html", "w") as f:
    f.write(html_report)

# Save summary CSV
summary_df = results.to_dataframe()
summary_df.to_csv(f"{report_dir}/dq_summary_{timestamp}.csv", index=False)
```

## Report Examples

### Executive Summary Report

```python
def executive_summary(results):
    """Generate an executive summary for stakeholders"""
    status = "✅ PASSED" if results.all_passed() else "❌ FAILED"
    
    summary = f"""
    DATA QUALITY EXECUTIVE SUMMARY
    ==============================
    
    Overall Status: {status}
    
    Summary:
    - Total Checks: {results.total_checks_count}
    - Passed: {results.passed_checks_count}
    - Failed: {results.failed_checks_count}
    - Critical Issues: {results.critical_failures_count}
    - Warnings: {results.warning_failures_count}
    
    """
    
    if results.critical_failures_count > 0:
        summary += "CRITICAL ISSUES REQUIRING IMMEDIATE ATTENTION:\n"
        for failure in results.critical_failures:
            summary += f"- {failure.check.name}\n"
    
    return summary

print(executive_summary(results))
```

### Technical Detail Report

```python
def technical_report(results):
    """Generate detailed technical report for data engineers"""
    report = []
    
    for check_result in results.total_checks:
        report.append(f"Check: {check_result.check.name}")
        report.append(f"Status: {check_result.status}")
        report.append(f"Severity: {check_result.check.severity}")
        
        if hasattr(check_result.check, 'query'):
            report.append(f"Query: {check_result.check.query}")
        
        if check_result.status == "FAILED" and check_result.df_result is not None:
            report.append(f"Failed rows: {len(check_result.df_result)}")
            report.append("Sample failed data:")
            report.append(str(check_result.df_result.head(3)))
        
        report.append("-" * 50)
    
    return "\n".join(report)

print(technical_report(results))
```

## Next Steps

- Learn about [Multiple DataFrames](multiple-dataframes.md) for cross-table validation
- Explore [Validation](validation.md) to understand the execution process
- Check out [Examples](../examples/basic-usage.md) for real-world scenarios
