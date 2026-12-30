# RFC 8949 CBOR Core Deterministic Wire-Format Binary Codec Engine

> Batch `20261231-g25e` · Slot `P16` · Domain `G` · Category `systems` · Stage `V3`

## Overview
Zero-dependency Python RFC 8949 CBOR binary encoder/decoder supporting all 8 major types, Section 4.2 Core Deterministic encoding (shortest int/float16/float32/float64, canonical NaN, bytewise-sorted map keys), indefinite-length decoding, and strict canonical wire validation.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
```

## V2 Adversarial Review Highlights

- Closed all 3 R5 P0s: strict_canonical=True now rejects indefinite-length bstr/tstr/array/map, non-canonical float32/float64/NaN encodings, and duplicate keys in both definite and indefinite maps.
- Enforced RFC 8949 §3.2.3 forbidding nested indefinite-length string chunks, added MAX_DECODE_DEPTH=64 recursion guard, and wrapped unhashable map keys in CBORDecodeError.
- Added adversarial wire-format unit tests covering all strict-canonical rejection vectors.

## Authoritative References

- [IETF RFC 8949 (STD 94): Concise Binary Object Representation (CBOR)](https://www.rfc-editor.org/info/rfc8949/)
- [cbor.io — Concise Binary Object Representation Overview](https://cbor.io/)
- [cbor.io — CBOR Companion Specifications Index](https://cbor.io/spec.html)
- [CBOR — Wikipedia](https://en.wikipedia.org/wiki/CBOR)
