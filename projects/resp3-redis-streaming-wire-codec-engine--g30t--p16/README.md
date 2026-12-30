# RESP3 Redis Streaming Wire Protocol Codec & Push/Attribute Parser Engine

- **Batch / Slot**: `20261231-g30t` / `P16`
- **Category**: `G` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/resp3.py`

## Overview

Zero-dependency incremental streaming RESP3 wire-protocol encoder and decoder supporting all RESP3 scalar and aggregate types (Simple/Blob/Verbatim Strings, BigNumbers, Doubles, Booleans, Null, Maps, Sets, Pushes, Attributes) with byte-by-byte fragmentation safety and DoS guards.

## Core Mechanism

Stateful streaming parser handling arbitrary TCP chunk splits, strict CRLF injection blocking in SimpleString/SimpleError, unhashable key/element handling in Maps/Sets, negative-length attribute rejection, and configurable nesting-depth / frame-size DoS caps.

## Reference Projects & Gap Analysis

- https://github.com/redis/redis-specifications/blob/master/protocol/RESP3.md
- https://github.com/redis/redis-py
- https://github.com/redis/hiredis-py

**Gap Analysis**: Minimal RESP parsers frequently omit RESP3 attributes/pushes or allow CRLF wire injection, negative attribute counts, and unbounded recursion DoS. This hardened streaming codec enforces strict wire safety while supporting byte-by-byte chunked decoding.

## Key Verified Results

- Passes full RESP3 round-trip, 1-byte-at-a-time streaming fragmentation, CRLF injection rejection, negative attribute rejection, unhashable set/map handling, and depth-limit DoS tests.
- **2/2 comprehensive unit & security test suites passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P16` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Rejected negative `|` attribute counts, blocked `\r`/`\n` injection in `SimpleString` and `SimpleError`, handled unhashable nested elements in RESP3 Sets/Maps cleanly without `TypeError`, and added configurable `max_depth` and `max_bulk_len` DoS limits.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
