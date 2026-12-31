# Adversarial Review & V2 Remediation Log — P02 (`20261231-g32v`)

- **Project**: Sparse SPD Reordering & Cholesky Fill-In Benchmark (Natural vs RCM vs ExactMinDeg vs Fiedler)
- **Reviewers**: 3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)
- **Final Stage**: `V3`

## Findings & Remediation
- R1 (Methodology): Noted AMD label was actually Exact Minimum Degree; requested explicit naming, Cholesky FLOPs metric, and warmup-stabilized timing.
- R2 (Math): Flagged n==0 crash and Fiedler eigenvector sign ambiguity across eigensolvers.
- R3 (Visual/Stats): Recommended log-scale Panel D to resolve Natural vs RCM/ExactMinDeg/Fiedler runtimes spanning 3 orders of magnitude.
- V2 Remediation: Renamed to ExactMinDeg, added Cholesky FLOPs & sign canonicalization, verified symbolic==numerical Cholesky nnz in unit tests, and passed V2 visual inspection.

## Verification Status
- Automated `unittest` suite: **PASSED**
- Visual verification: `verified_v1_and_v2_matplotlib_png`
- Remote push status: `completed_local_pending_remote_push` (sandbox has no GitHub PAT; delivered via full multi-branch git archive).
