# UBJSON Draft-12 Typed-Container Wire Codec Engine

- **Batch / Slot**: `20261231-g33w` / `P16`
- **Category**: `G` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency Python UBJSON Draft-12 binary wire encoder/decoder supporting optimized typed arrays (`[$U#N`), typed objects (`{$T#N`), high-precision `Decimal` (`H`), and strict error handling.

## Verified Results & Verification Notes

Python `unittest` verified full Draft-12 round-trip, `{$U#U\x01U\x01a\x05}` typed object decoding, `Decimal('1.25')`, and `UBJSONError` on all 5 malformed fuzz vectors.

## Reference Projects & Gap Analysis

- [Iotic-Labs/py-ubjson](https://github.com/Iotic-Labs/py-ubjson) — C-extension library; our engine provides a compact, auditable pure-Python Draft-12 codec for educational and embedded tooling.
- [kxepal/simpleubjson](https://github.com/kxepal/simpleubjson) — Older Draft-9/12 library; we implement unified `UBJSONError` framing and strict `Decimal` high-precision parsing.
- [conda-forge/py-ubjson-feedstock](https://github.com/conda-forge/py-ubjson-feedstock/blob/main/README.md) — Packaging metadata for `py-ubjson`; highlights demand for lightweight pure-Python UBJSON tooling without native compiler toolchains.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Wrapped all truncated-buffer `struct.error`, `IndexError`, `UnicodeDecodeError`, and malformed `H` parsing into `UBJSONError`, and added Draft-12 optimized object container (`{$T#N` / `{#N`) + `N` no-op support.
- Switched `H` decoding to strict `decimal.Decimal` (rejecting `'--4'`) and fixed double-escaped binary literals in `src/cli.py` and `tests/test_ubjson.py`.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
