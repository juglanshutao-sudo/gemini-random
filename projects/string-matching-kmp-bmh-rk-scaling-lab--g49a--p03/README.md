# Exact String Matching (KMP, BMH, Rabin-Karp, Naive) Scaling Lab

- **Batch / Slot**: `20270101-g49a` / `P03`
- **Category**: `F` | **Exploration**: `True` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Pure-Python empirical scaling lab comparing Knuth-Morris-Pratt (KMP), Boyer-Moore-Horspool (BMH), randomized-base Rabin-Karp, and Naive search across DNA (|Sigma|=4), ASCII-64 (|Sigma|=64), and BMH-adversarial (z + c^(m-1)) workloads.

## Reference Projects & Gap Analysis
- [CPython fastsearch.h](https://github.com/python/cpython/blob/main/Objects/stringlib/fastsearch.h) — **Gap**: C-level hybrid Horspool/Two-Way implementation inside CPython without an instrumented pure-Python comparison of KMP, BMH, and Rabin-Karp under adversarial inputs.
- [Ripgrep (Rust memmem / Teddy)](https://github.com/BurntSushi/ripgrep) — **Gap**: Production SIMD search engine rather than a controlled algorithmic benchmark exposing BMH's O(nm) worst case vs. KMP's O(n+m) guarantee.
- [SMART (String Matching Algorithms Research Tool)](https://www.dmi.unict.it/faro/smart/) — **Gap**: C-based academic benchmark suite requiring local compilation rather than a self-contained pure-Python reproducible harness.

## V2 Verified Highlights & Remediation
- DNA (n=40000, m=24, |Sigma|=4): BMH (1.5774 ms) leads KMP (2.3133 ms), Naive (2.9952 ms), and Rabin-Karp (9.4580 ms).
- ASCII-64 (n=40000, m=24, |Sigma|=64): BMH (0.2506 ms [0.2492, 0.2511]) beats KMP (1.5862 ms, 6.3x), Naive (2.2926 ms, 9.1x), and Rabin-Karp (9.4791 ms, 37.8x).
- BMH-adversarial (n=40000, m=24, pat=z+c^23): KMP (3.5298 ms [3.5118, 3.5406]) beats Naive (6.2493 ms), Rabin-Karp (20.1376 ms), and crushes BMH (116.5873 ms [104.7348, 125.7648]) by 33.0x.
- R1/R2/R3 V2 fixes: replaced fixed small base 257 in Rabin-Karp with randomized 61-bit Mersenne-prime polynomial hashing, replaced Naive-only periodic_adv with true BMH-adversarial z+c^(m-1) with seed-varied noise/character selection, upgraded to 5 repeats + all-5-instance verification, and switched x-axis to log scale.

## Benchmark Visualization
![Benchmark Scaling](assets/benchmark.png)

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/benchmark.py
```

## Review & Verification
- **Adversarial Review**: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
