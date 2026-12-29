# Python pyproject.toml Packaging & Dependency Hygiene Auditor CLI (`toml-pyproject-auditor--gem5d7b--p07`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P07` | **Category**: `C`
- **Entrypoint**: `pyproject_audit.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Stdlib tomllib CLI auditing PEP 517/518/621 pyproject.toml files for build-system hygiene, dynamic-field violations, duplicate/unconstrained deps, and Poetry drift.

## Real-World Demand Evidence
Real-world engineering demand: Migrating Python libraries to PEP 621 pyproject.toml frequently causes silent build-system fallbacks, Poetry/PEP 621 dependency drift, and broken PEP 508 specifiers.

## Independent Review & V3 Iteration
Reviewer B caught CRITICAL crash on malformed PEP 508 strings (@bad), false positives on environment markers & direct URLs, and PEP 621 dynamic violations; all fixed in V3 (3/3 tests PASS).

## References
- [PEP 621 — Storing project metadata in pyproject.toml](https://peps.python.org/pep-0621/)
- [PEP 508 — Dependency specification for Python Software Packages](https://peps.python.org/pep-0508/)
- [Python Packaging User Guide: Writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
