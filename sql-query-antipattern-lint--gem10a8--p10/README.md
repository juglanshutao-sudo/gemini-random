# Offline SQL Query Performance & Injection Anti-Pattern Linter CLI (`P10`)

- **Project ID**: `sql-query-antipattern-lint--gem10a8--p10`
- **Batch**: `20261230-gem-10a8` | **Category**: `D` | **Status**: `已完成 (V3)`
- **Entrypoint**: `sql_lint.py`
- **Independent Reviews**: `1`
## Overview
Quote-aware offline SQL linter flagging SELECT */alias.*, CTE/plain DELETE/UPDATE without WHERE, leading-wildcard LIKE, non-SARGable WHERE predicates, unbounded ORDER BY, and unsafe string interpolation without false-positiving parameterized %s.

## Real-World Demand Evidence
Backend teams routinely catch production incidents from unbounded DELETE/UPDATE without WHERE, non-SARGable WHERE functions, leading-wildcard LIKE scans, and unsafe string-concatenated SQL during PR review.

## V2 Independent Review -> V3 Fixes
MAJOR V2 rewrite: replaced naive regex splitting with a quote-aware SQL lexer/comment stripper, eliminated %s parameterized query false positives in SQL006, and added CTE-prefixed DELETE/UPDATE and SELECT u.* detection.

## Authoritative References
- [SQLFluff — Modular SQL Linter & Rules Reference](https://docs.sqlfluff.com/en/stable/rules.html)
- [Winand — Use The Index, Luke! (SARGability & LIKE Indexing)](https://use-the-index-luke.com/sql/where-clause/functions)
- [OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
