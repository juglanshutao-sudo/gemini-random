# ChronicleSQL (`P06`)

- **Project ID**: `chronicle-sqlite--gem7f4a--p06`
- **Batch**: `20261230-gem-7f4a` | **Category**: `C` (实用软件与开发工具) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `chronicle_sql.py`

## Overview
Zero-dependency SQLite 12-step table-rebuild migration synthesizer (preserving partial indexes, triggers, and PRAGMA foreign_key_check) plus EXPLAIN QUERY PLAN visual profiler and index advisor.

## Real-Demand Evidence
SQLite lacks native ALTER COLUMN/DROP CONSTRAINT; developers routinely break foreign keys or lose partial indexes/triggers during manual table rebuilds (SQLite docs Section 7 & Django/Alembic batch-mode issues).

## References (>= 3)
- **SQLite Official 12-Step ALTER TABLE Procedure** (https://www.sqlite.org/lang_altertable.html): Automated transactional SQL synthesis with foreign_key_check & trigger replay
- **Alembic Batch Migrations** (https://alembic.sqlalchemy.org/en/latest/batch.html): Zero-dependency standalone CLI working directly on raw .db/.sql schemas
- **SQLite EXPLAIN QUERY PLAN Docs** (https://www.sqlite.org/eqp.html): Added automated SCAN detection and index recommendation with alias resolution

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed escaped double-quote table regex, verbatim partial/expression index & trigger preservation, added PRAGMA foreign_key_check before COMMIT, and alias-aware SCAN parsing.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
