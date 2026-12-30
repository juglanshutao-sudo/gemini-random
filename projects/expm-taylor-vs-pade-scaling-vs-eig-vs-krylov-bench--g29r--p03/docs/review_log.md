# Adversarial Review & Remediation Log — P03 (`expm-taylor-vs-pade-scaling-vs-eig-vs-krylov-bench--g29r--p03`)

- **Batch**: `20261231-g29r`
- **Date**: `2026-12-31`
- **Review Panel**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)

## V1 -> V2 Remediation Summary

Unified all 5 methods on apples-to-apples exp(A)v action; added Taylor+S&S and double-pass MGS reorthogonalization (NearDefective Krylov error plunged from 7.85e-4 to 6.00e-16); at n=128 Krylov(m=16) runs in 0.769 ms (2.3x faster than Pade6+S&S, 19.2x faster than EigDecomp).

## Verification Evidence

- Unit tests (`python3 -m unittest discover -s tests -p "test_*.py" -v`): **PASSED**
- V1 & V2 Matplotlib charts (`assets/benchmark.png`) visually inspected and verified clean (zero legend overlap, mathtext labels, IQR dispersion).
- GitHub remote push status: `completed_local_pending_remote_push` (no GitHub PAT in sandbox; multi-branch archive delivered for local push).
