# SQLGuard Migrate (`sqlguard-migrate--gem4c8d--p05`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P05` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `sqlguard.py` | **Independent Reviews**: `1`

## Overview

Zero-dependency SQL migration safety linter with quote/dollar-quote lexing, per-action ALTER TABLE lock checks, unbounded UPDATE/DELETE/TRUNCATE detection, and PostgreSQL/MySQL dialect support.

## Real-Demand Evidence

Production PostgreSQL/MySQL schema migrations routinely cause downtime via ACCESS EXCLUSIVE table locks (ADD COLUMN NOT NULL without DEFAULT, non-concurrent CREATE/DROP INDEX) or accidental unbounded DELETE/UPDATE/TRUNCATE statements in CI pipelines (cf. squawk, strong_migrations).

## References

- [Squawk — Linter for PostgreSQL Migrations](https://squawkhq.com/)
- [Strong Migrations (ActiveRecord Safety Linter)](https://github.com/ankane/strong_migrations)
- [PostgreSQL Docs — Explicit Locking & CREATE INDEX CONCURRENTLY](https://www.postgresql.org/docs/current/explicit-locking.html)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: Reviewer A caught MAJOR non-quote-aware comment/semicolon splitting and multi-action ALTER/DELETE ONLY false negatives; V2->V3 fixed with full quote/dollar-quote SQL lexer, per-action ALTER splitter, TRUNCATE detection, --dialect postgres|mysql flag, and expanded unit tests.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
