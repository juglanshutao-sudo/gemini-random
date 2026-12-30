# API Rate Limiters: Fixed Window vs Token Bucket vs GCRA Isomorphism Lab (`P15`)

- **Project ID**: `token-bucket-vs-gcra-limiter-lab--gem10a8--p15`
- **Batch**: `20261230-gem-10a8` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `gcra_lab.py`
- **Independent Reviews**: `3`
- **Official Scientific Verdict**: `部分成立`

## Overview
12-seed exploratory R&D lab benchmarking Fixed Window, Token Bucket (C=25 & C=11), and GCRA (Tol=10) under adversarial window-boundary burst traffic, proving TB(C=11) == GCRA(Tol=10) isomorphism.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 audit discovery: all 3 reviewers proved Token Bucket(C=11) and GCRA(Tol=10) are mathematically isomorphic (0/12 mismatches). V3 adds Token_Bucket_C11 to verify exact isomorphism, fixes burst-size docstring (110 reqs), and honestly records 部分成立 (H2 algorithmic distinction 已否证).

## Authoritative References
- [ATM Forum UNI Specification — Generic Cell Rate Algorithm (GCRA)](https://en.wikipedia.org/wiki/Generic_cell_rate_algorithm)
- [Stripe Engineering — Scaling your API with rate limiters](https://stripe.com/blog/rate-limiters)
- [RFC 2697 — A Single Rate Three Color Marker (Token Bucket)](https://datatracker.ietf.org/doc/html/rfc2697)
