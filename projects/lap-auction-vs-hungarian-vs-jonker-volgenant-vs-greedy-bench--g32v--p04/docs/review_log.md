# Adversarial Review & V2 Remediation Log — P04 (`20261231-g32v`)

- **Project**: Linear Assignment Problem Benchmark (Greedy vs Auction vs Vectorized Hungarian vs LAPJV)
- **Reviewers**: 3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)
- **Final Stage**: `V3`

## Findings & Remediation
- R1 (Methodology): Flagged V1 scalar-Python Hungarian vs NumPy-assisted LAPJV as an unfair vectorization mismatch.
- R2 (Math): Flagged fixed Auction eps_min failing on fractional cost matrices and missing n==1 edge-case guards.
- R3 (Visual/Stats): Requested symlog Panel A and explicit x-ticks on Panel C; V2 visual inspection also caught and fixed log minor-tick overlap (3x10^1/32 and 6x10^1/64).
- V2 Remediation: Vectorized Hungarian, hardened Auction & edge cases, fixed minor-tick formatter, and verified zero defects on re-inspected V2 chart.

## Verification Status
- Automated `unittest` suite: **PASSED**
- Visual verification: `verified_v1_and_v2_matplotlib_png`
- Remote push status: `completed_local_pending_remote_push` (sandbox has no GitHub PAT; delivered via full multi-branch git archive).
