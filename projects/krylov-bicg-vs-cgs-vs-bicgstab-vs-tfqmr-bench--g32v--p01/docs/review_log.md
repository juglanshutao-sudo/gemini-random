# Adversarial Review & V2 Remediation Log — P01 (`20261231-g32v`)

- **Project**: Unsymmetric Krylov Linear Solvers Benchmark (BiCG vs CGS vs BiCGSTAB vs TFQMR)
- **Reviewers**: 3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)
- **Final Stage**: `V3`

## Findings & Remediation
- R1 (Methodology): Flagged shared A.T overhead outside BiCG, missing in-loop A@x count in TFQMR, and converged-only matvec bias.
- R2 (Math): Flagged dead first loop in TFQMR and fixed 1e-30 breakdown threshold failing under tiny RHS scaling.
- R3 (Visual/Stats): Requested shared top legend, Indefinite_N100 trajectory comparison in Panel C, and explicit n/N failure count annotations on Panel B.
- V2 Remediation: All R1-R3 items resolved and verified via 10-seed re-run, 4 unit tests (including tiny-RHS & skew breakdown), and V2 visual inspection.

## Verification Status
- Automated `unittest` suite: **PASSED**
- Visual verification: `verified_v1_and_v2_matplotlib_png`
- Remote push status: `completed_local_pending_remote_push` (sandbox has no GitHub PAT; delivered via full multi-branch git archive).
