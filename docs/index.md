# Introduction

`HyperDQ` is a lightweight, flexible **Data Quality Testing** Library for Python.

It puts the developer experience first by offering simplicity, flexibility and comprehensive documentation.

Data Quality Checks are *easy*. They require little abstraction. `HyperDQ` is here to free you from complex frameworks, unneeded dependencies, limited check-support... and just run the checks.

## Main Features

- Supports many Dataframes, Databases, DWHs and Lakehouses ([complete list](backends))
- Built-In checks for the most common use cases ([complete list](checks/built_in_checks))
- [Full SQL support](checks/sql_check) in your checks. No getting stuck with library limitations.
- [Built-In Reporting](user-guide/reporting), with multiple levels of detail
- [Built-In Control Flow Handling](user-guide/control-flow)

## Overview

In this Documentation you find:

- A [Getting Started Guide](getting-started) that shows a quick usage example and explains library concepts.
- A [List of all supported backends](backends) with guides on setting up connections for remote backends
- [Tutorials](tutorials) for use cases like
    - using multiple dataframes
    - implementing a control flow for handling check results
    - implementing your own templated checks
    - customizing reports
- Lists of all supported backends and built-in checks as mentioned above
- An [FAQ](faq) section
