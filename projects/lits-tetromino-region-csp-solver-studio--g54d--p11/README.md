# Nikoli LITS Tetromino-per-Region Connectivity & No-2x2 CSP Solver Studio

- **Batch**: `20270102-g54d` | **Slot**: `P11` | **Category**: `interactive_application` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Exact backtracking CSP solver enforcing 1 L/I/T/S tetromino per region, no adjacent congruent shapes across borders, no 2x2 shaded blocks, and single orthogonal connectivity, paired with rendered `preview.png` and standalone interactive `index.html` studio.

## Reference Projects & Gap Analysis
1. Nikoli LITS Official Rules
2. Simon Tatham Portable Puzzle Collection
3. Z3 / Python Constraint Satisfaction Grid Solvers

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/lits_solver.py && python3 -m unittest tests/test_lits_solver.py -v
```
