# Suffix Array (Prefix Doubling) & Kasai LCP String Index Engine

- **Batch / Slot**: `20270101-g49a` / `P16`
- **Category**: `G` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency pure-Python string indexing engine implementing O(n log n) prefix-doubling Suffix Array construction, O(n) Kasai LCP array computation, O(m log n) binary-search pattern occurrence queries, distinct-substring counting, and longest repeated substring extraction.

## Reference Projects & Gap Analysis
- [libdivsufsort](https://github.com/y-256/libdivsufsort) — **Gap**: C-only SA-IS / induced-sorting library without integrated Kasai LCP, distinct-substring queries, or pure-Python inspectability.
- [pydivsufsort](https://github.com/louisabraham/pydivsufsort) — **Gap**: Requires Cython/NumPy compilation rather than zero-dependency pure-Python execution.
- [SDSL-lite (Succinct Data Structure Library)](https://github.com/simongog/sdsl-lite) — **Gap**: C++ template library requiring compilation rather than a lightweight embeddable Python string index.

## V2 Verified Highlights & Remediation
- O(n log n) prefix-doubling Suffix Array + O(n) Kasai LCP array with verified exact substring search, count, longest repeated substring, and exact distinct-substring formula `n(n+1)/2 - sum(LCP)`.
- R5 QA passed with 0 P0/P1 defects; expanded edge-case coverage for empty strings, single characters, repeated symbols, and Unicode inputs.
- Full test suite passed (`unittest`).

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
