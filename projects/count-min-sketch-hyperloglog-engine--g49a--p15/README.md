# Count-Min Sketch & HyperLogLog++ Streaming Engine

- **Batch / Slot**: `20270101-g49a` / `P15`
- **Category**: `G` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency pure-Python streaming probabilistic data structures engine implementing Count-Min Sketch (with conservative update and mergeability) and HyperLogLog (with LinearCounting small-range correction and register merge) plus Zipfian accuracy telemetry.

## Reference Projects & Gap Analysis
- [Apache DataSketches](https://datasketches.apache.org/) — **Gap**: Heavy C++/Java library requiring native bindings rather than a zero-dependency pure-Python streaming engine with inspectable hash/register mechanics.
- [datasketch (ekzhu)](https://github.com/ekzhu/datasketch) — **Gap**: Depends on NumPy/SciPy and focuses primarily on MinHash/HLL without paired Count-Min Sketch conservative-update + Zipfian benchmark telemetry.
- [RedisBloom (CMS / PFADD)](https://github.com/RedisBloom/RedisBloom) — **Gap**: Requires a Redis server module rather than an embeddable offline Python library.

## V2 Verified Highlights & Remediation
- Count-Min Sketch (standard & conservative update, lossless merge) and HyperLogLog (64-bit SHA-256 hashing, LinearCounting correction, lossless register-max merge).
- R5 V2 hardening: strict integer validation in `CountMinSketch.add()` rejecting `bool`, `float`, `NaN`, `Inf`, and negative counts so sketch invariants (`est >= true_freq`) cannot be corrupted.
- Full test suite passed (`unittest`).

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
