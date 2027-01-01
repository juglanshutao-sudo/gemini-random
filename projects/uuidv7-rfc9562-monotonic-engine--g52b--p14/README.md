# UUIDv7 (RFC 9562) Monotonic Sub-Millisecond Generator, Parser & Validator Engine

**Batch**: `20270102-g52b` | **Slot**: `P14` | **Category**: `E` | **Status**: `V3`

## Overview
Zero-dependency RFC 9562 UUIDv7 engine featuring 48-bit Unix millisecond timestamps, 12-bit monotonic `rand_a` counter with clock-regression & rollover handling, strict RFC 9562 version/variant parser, lexicographic sortability, and CLI.

## Key Result
Guarantees strict monotonic lexicographic ordering under sub-millisecond bursts and clock regression while enforcing 48-bit timestamp overflow protection and strict trailing-newline rejection.

## Reference Projects & Gap Analysis
- [IETF RFC 9562 — Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/rfc/rfc9562) — *Gap*: Normative specification; our engine provides a clean pure-Python reference implementation with monotonic counter rollover and strict parser validation.
- [uuid6-python](https://github.com/oittaa/uuid6-python) — *Gap*: Third-party package; our zero-dependency engine adds explicit 48-bit overflow guards, deterministic clock injection for testing, and CLI inspection.
- [PostgreSQL 18 Native uuidv7()](https://www.postgresql.org/docs/devel/functions-uuid.html) — *Gap*: Database-side C function; our standalone Python engine brings monotonic RFC 9562 generation and validation to application/CLI pipelines.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS
- **Review Summary**: Audited by R5 Studios & Systems QA. V2 fixed 48-bit timestamp overflow on sequence rollover (which could corrupt UUID bit layout) and rejected trailing newlines in regex validation; unittest passes with 0 ResourceWarnings.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
