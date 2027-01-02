# Review Log — P15 Count-Min Sketch & HyperLogLog++ Streaming Engine

## Independent Adversarial Review (R5 — Studios & Systems Engines QA)
- [P0] `CountMinSketch.add()` accepted `NaN`, `Inf`, `float`, and `bool` counts, allowing corruption of table counters and violating the non-negative integer overestimate guarantee.

## V2 Remediation & Verification
- Enforced `isinstance(count, int) and not isinstance(count, bool) and count >= 0` in `CountMinSketch.add()` (and conservative update).
- Added regression tests for `NaN`, `Inf`, `float`, `bool`, and negative counts; verified `unittest`.
