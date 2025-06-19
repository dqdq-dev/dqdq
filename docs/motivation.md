# Motivation

Data quality testing is an easy enough concept, but a lot of data quality libraries make it harder than it needs to be.

This library gives you complete freedom to define your own checks, while also providing built-in checks.

Problems found with other data quality libraries:
- too inconvenient to setup
- too hard to understand
- too restrictive in what kind of checks are supported
- focused on only one type of DataFrame library
- doesn't help with post-processing its results

In contrast `dqdq`:
- is super lightweight
- has a simple API
- has built-in checks, raw SQL checks and allows you to define custom checks with one function
- runs anywhere, see Support above
- provides reports in multiple levels of detail
- enables programmatic post-processing
