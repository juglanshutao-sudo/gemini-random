# Matrix Profile STOMP vs Naive Sliding Z-Normalized Motif & Discord Scaling Lab

- **Batch**: `20270102-g54d` | **Slot**: `P04` | **Category**: `exploratory_research` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Implements STOMP O(n^2) incremental sliding dot-product updates vs Naive O(n^2 m) reference (`output.png`). Achieves 0.0 max absolute numerical error against Naive, 4.28x speedup at n=1536, m=32, and accurate motif/discord localization within the m/2 exclusion radius.

## Reference Projects & Gap Analysis
1. Zhu et al. (ICDM 2016) Matrix Profile II: Exploiting a Novel Algorithm and GPUs to Break the One Hundred Million Barrier (STOMP)
2. STUMPY Python Matrix Profile Library
3. Matrix Profile Foundation (matrixprofile-ts)

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/matrix_profile_lab.py && python3 -m unittest tests/test_matrix_profile_lab.py -v
```
