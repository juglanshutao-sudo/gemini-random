# RFC 8949 CBOR Deterministic Codec Engine

- **Batch / Slot**: `20270101-g49a` / `P14`
- **Category**: `E` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency pure-Python RFC 8949 CBOR encoder/decoder supporting all 8 major types including Major 6 `CBORTag`, Core Deterministic Encoding (shortest float/int lengths, canonical NaN `f97e00`, sorted map keys), and strict duplicate-key & `1`/`True` collision rejection.

## Reference Projects & Gap Analysis
- [cbor2](https://github.com/agronholm/cbor2) — **Gap**: External C/Python package; this engine provides a self-contained zero-dependency RFC 8949 reference implementation with strict deterministic validation.
- [PyCBOR / cbor](https://github.com/brianolson/cbor_py) — **Gap**: Legacy library lacking full RFC 8949 Core Deterministic Encoding rules (canonical float16/NaN and strict map-key ordering).
- [RFC 8949 Official Test Vectors](https://github.com/cbor/test-vectors) — **Gap**: Specification vector dataset rather than an executable encoder/decoder engine.

## V2 Verified Highlights & Remediation
- Full RFC 8949 major types 0..7 including Major 6 `CBORTag(tag, value)`, IEEE-754 float16/32/64, simple values, and Core Deterministic Encoding.
- R5 V2 hardening: rejects duplicate map keys on decode and `1`/`True` (or `0`/`False`) Python dict-key collisions on encode, added Major 6 `CBORTag` round-trip support, and implemented shortest-representation canonical float + canonical NaN (`0xf97e00`) encoding.
- Full test suite passed (`unittest`).

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
