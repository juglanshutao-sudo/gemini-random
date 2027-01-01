# SipHash-2-4 / 1-3 / 128-bit PRF & Streaming Codec Engine

- **Batch**: `20270101-g50a` | **Slot**: `P14` | **Category**: `E` | **Track**: `standard` | **Stage**: `V3`

## Overview

Pure-Python zero-dependency implementation of SipHash-c-d (SipHash-2-4, SipHash-1-3, and 128-bit SipHash-2-4-128) with streaming incremental hasher, constant-time digest verification, and official Aumasson & Bernstein test vectors.

## Reference Projects & Gap Analysis

- [veorq/SipHash Reference C Implementation](https://github.com/veorq/SipHash): Official C reference; our pure-Python engine matches all 64-bit and 128-bit official test vectors bit-for-bit.
- [CPython pyhash.c (PEP 456)](https://peps.python.org/pep-0456/): Internal CPython SipHash-1-3/2-4; not directly exposed as a keyed streaming PRF API with configurable c/d rounds.
- [Rust siphasher crate](https://docs.rs/siphasher/latest/siphasher/): Rust crate; our zero-dependency Python library provides both one-shot and streaming `SipHasher` with strict input validation.

## Key Verification & Empirical Findings (V2 -> V3)

Verified bit-exact agreement with official Aumasson & Bernstein test vectors for SipHash-2-4, SipHash-1-3, and SipHash-2-4-128, streaming equivalence across arbitrary chunk boundaries, and strict parameter validation.

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Verified all official SipHash-2-4, SipHash-1-3, and SipHash-2-4-128 test vectors pass bit-for-bit; flagged `bool`/`float` checks on `c_rounds`/`d_rounds`/`out_bits` (P2). Hardened type validation in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
