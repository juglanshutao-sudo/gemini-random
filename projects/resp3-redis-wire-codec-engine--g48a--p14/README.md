# RESP3 (Redis Serialization Protocol v3) Wire Codec Engine

- **Batch / Slot**: `20270101-g48a` / `P14`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency strict Python RESP3 wire encoder/decoder supporting Simple Strings, Errors, Integers, Bulk Strings, Arrays, Nulls, Booleans, Doubles (inf/-inf/nan), BigNumbers, Verbatim Strings, Maps, Sets, and Push frames with cumulative DoS element budgets.

## Key Verified V2 Highlights

- Full RESP3 type coverage including Maps, Sets, Doubles, BigNumbers, Verbatim Strings, and streaming multi-frame decode.
- R5 V2 hardening: strict ASCII integer/double grammar (rejecting underscores, whitespace, leading '+', mixed-case NaN), clean RESP3Error on unhashable Set/Map keys & invalid UTF-8, and cumulative recursive max_elements DoS budget.

## Reference Projects & Gap Analysis

- **[redis-py (RESP3 parser)](https://github.com/redis/redis-py)**: Coupled to socket/connection pool lifecycle; lacks standalone pure-Python strict wire validator with cumulative DoS element budgets.
- **[hiredis-py](https://github.com/redis/hiredis-py)**: C extension dependency; not a zero-dependency readable reference RESP3 wire codec.
- **[Redis RESP3 Specification](https://github.com/redis/redis-specifications/blob/master/protocol/RESP3.md)**: Protocol spec document without an executable strict parser/encoder test suite.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R5 (Studios & Systems Engines QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
