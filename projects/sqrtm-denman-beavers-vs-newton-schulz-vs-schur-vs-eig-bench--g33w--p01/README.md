# Matrix Square Root Benchmark: Denman-Beavers vs Scaled-DB vs Newton-Schulz vs Schur-Bjorck vs EigDecomp

- **Batch / Slot**: `20261231-g33w` / `P01`
- **Category**: `F` (Exploration R&D)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Multi-seed numerical accuracy, iteration, and N=16..96 scaling benchmark comparing 5 principal matrix square root algorithms across SPD, ill-conditioned (cond=1e8), and Jordan-perturbed non-normal regimes.

## Verified Results & Verification Notes

V2 N=32 results (8 seeds, warmup+3 reps): On `NonNormal_JordanPert`, `EigDecomp` degrades to `1.52e-11` residual while `DenmanBeavers` (`4.87e-16`), `ScaledDB` (`5.36e-16`), `NewtonSchulz` (`9.01e-16`), and `SchurBjorck` (`7.20e-15`) remain near machine precision; on `SPD_WellCond`, `EigDecomp` (`0.133 ms`) and `NewtonSchulz` (`0.204 ms`) lead in wall time.

## Benchmark Visualization (V2)

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- [msubhransu/matrix-sqrt](https://github.com/msubhransu/matrix-sqrt) — Focuses on GPU Newton-Schulz iterations for deep learning covariance layers; lacks Schur-Bjorck, Scaled-DB, and ill-conditioned non-normal stability comparisons.
- [XD-DENG/sqrt-matrix](https://github.com/XD-DENG/sqrt-matrix) — Small educational implementation without multi-seed statistical error bars, overflow-safe pre-scaling, or defective Jordan-block guards.
- [michael-hartmann/expm](https://github.com/michael-hartmann/expm) — Matrix function reference focused on expm rather than head-to-head principal square root accuracy vs runtime Pareto tradeoffs.

## V2 Adversarial Review Remediations

Reviewed by: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification).

- R1: Added missing EigDecomp baseline (`np.linalg.eigh`/`eig`), moved residual verification outside timed region, added warmup + 3x repetition timing with randomized method order, and added N=16..96 scaling sweep + hostile NearSingular_1e8 & NonNormal_JordanPert regimes.
- R2: Replaced absolute `1e-7` imag cutoff with scale-relative threshold (`1e-10 * max(|X|)`), added overflow-safe Frobenius pre-scaling in Newton-Schulz (`1e200*I` verified), replaced `inv` with `solve` + determinant sign validation in ScaledDB, and flagged nilpotent Jordan blocks as `converged=False`.
- R3: Replaced flat 100% Panel B with N=16..96 scaling + IQR bands, upgraded Panel A & D to dot+IQR plots with labeled `tol=1e-6`/`1e-12` lines, added `iqr_iters` + hatched direct bars in Panel C, and cleared log-x minor tick label overlap.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
