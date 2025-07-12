- Benutzerdoku (siehe cuallee)
- Unit Tests
- E2E Tests
- (in separatem Container: Vergleich anderer Libraries)
- Parameter für "Fail early"
    - -> "not executed" für Checks, die nicht mehr ausgeführt wurden in Report
- Refactoring (composition over inheritance)

- Tutorials schreiben
    - 1x Tutorial
    - 1x Tutorial
    - ...
- Doku
    - basierend auf Readme
- ibis support

- Checks
    - values in set
    - values not in set
    - row_count(count=)
    - col_vals_regex
    - lambda-Pre-process (with dataframes) instead of Python check
        - pre = lambda df
        - condition (in SQL)
    - bespoke "specially" check like so, for custom Python code
        - https://posit-dev.github.io/pointblank/demos/custom-validation-specially/
- Convenienve function
    - hyperdq.starts_with("item_") -> list of columns
    - hyperdq.is_regex() -> list of columns
- Inpiration von sumeh
    - https://maltzsama.github.io/sumeh/#sql-schema
    - https://github.com/maltzsama/sumeh
- Inspiration optionale Imports
    - Splink: https://github.com/moj-analytical-services/splink/blob/master/splink/__init__.py

Dokustruktur:
index.md
About
    Motivation
    Comparison with other DQ libraries
Getting Started
    Installation
    Dependencies
    Concepts
        Backends
        Checks
    Basic Usage
Advanced User Guide / Tutorials
    Multi df
    Implementing Custom checks

    Reporting and customization
Backends
    Grafik mit Struktur
    Je Backend eine Seite
        Beispiele für Verbindungsaufbau
Checks
    List of built-in Checks
    SQLCheck
    Custom Checks
Features
Advanced User Guide

Code-Reference
    Doc-Strings benutzen or nicht?
    Beschreibung je Check
    Beschreibung je Backend
    Beschreibung für Reporting
