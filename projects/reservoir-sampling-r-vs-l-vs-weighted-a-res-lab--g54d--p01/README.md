# Vitter Algorithm R vs Algorithm L vs Weighted A-Res Reservoir Sampling Scaling Lab

- **Batch**: `20270102-g54d` | **Slot**: `P01` | **Category**: `exploratory_research` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Implements Vitter-R, geometric-skip Algorithm L, and log-key min-heap Weighted A-Res with Pearson chi-squared uniformity verification and scaling plots (`output.png`). At n=400,000, k=64, Algorithm L runs in 0.465 ms vs 79.961 ms for Vitter-R (172.1x speedup, 250.3x fewer RNG calls).

## Reference Projects & Gap Analysis
1. Vitter (1985) Random Sampling with a Reservoir (ACM TOMS)
2. Li (1994) Reservoir-Sampling Algorithms of Time Complexity O(n(1+log(N/n)))
3. Efraimidis & Spirakis (2006) Weighted Random Sampling with a Reservoir

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/reservoir_lab.py && python3 -m unittest tests/test_reservoir_lab.py -v
```
