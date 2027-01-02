# Adversarial Review & V2 Remediation Log (P04)

## Reviewers
- **R1 (Algorithm Correctness, subagent `c_c6beaa45f42c3826`)**: Caught P0 bug where `dlog_pohlig_hellman(2, 9, 1009, 1008)` returned `None` when given a multiple of the element's true order; also flagged `factor_int(0)` and inconsistent validation.
- **R2 (Benchmark Methodology, subagent `c_5a3c5c115a5d329c`)**: Caught `factor_int` running inside timed Pohlig-Hellman calls, single-instance Pollard Rho variance, and off-by-1 modulus vs subgroup-order bit-length labeling.
- **R3 (Visualization & Data Integrity, subagent `c_95b0aaa5a461aff8`)**: Verified CSV-to-JSON consistency; requested shared Y-axes and `±IQR/2` error bars.

## V2 Remediations Applied & Verified
1. Fixed `dlog_pohlig_hellman` to reduce `order` to exact element order `ord(g)` via prime-factor division before lifting (`dlog_pohlig_hellman(2, 9, 1009, 1008)` now returns exact valid `x`), added strict `factor_int` validation (`3/3` unit tests PASS).
2. Supported optional pre-factored `factors` parameter in `dlog_pohlig_hellman`, switched benchmark to 3-secret median across exact `Subgroup Order Bit-Length (bits)` (28 CSV rows).
3. Updated `assets/benchmark.png` with shared Y-axes and `±IQR/2` error bars; visually verified clean layout.
