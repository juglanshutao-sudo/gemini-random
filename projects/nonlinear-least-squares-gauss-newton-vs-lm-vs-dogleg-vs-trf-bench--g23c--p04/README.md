# Nonlinear Least Squares: Armijo Gauss-Newton vs LM vs TRF vs Dogbox Bench

- **Batch / Slot**: `20261231-g23c` / `P04`
- **Domain**: `F` | **Status**: `V3` | **Independent Reviewers**: `3`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
15-seed stress tests: on noisy boundary-constrained Exp Decay, TRF/Dogbox achieve L2 error 0.567 vs unconstrained GN 1.832 and LM 3.812 (p75 blow-up 469.6); on Far-Start R=5.0 Dogbox leads (53.3% vs GN 40.0%); wrapped Rosenbrock calls: GN/Dogbox 11 vs TRF 16 vs LM 22.

## V2 Adversarial Review & Remediation Highlights
Fixed Gauss-Newton Armijo backtracking to reject uphill steps; added symmetric wrapped residual/Jacobian call counters; replaced non-discriminative warm-start panels with Far-Start success rate, Box-Constrained noisy boundary fit (log scale), and Rosenbrock call cost.
## Verified Reference Projects & Literature
- https://www.semanticscholar.org/paper/A-METHOD-FOR-THE-SOLUTION-OF-CERTAIN-NON-%E2%80%93-LINEAR-Levenberg/b1afd5740cdb03295f14e6c993b8d36844956dce
- https://epubs.siam.org/doi/10.1137/0111030
- https://epubs.siam.org/doi/10.1137/S1064827595289108
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
