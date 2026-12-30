# Numerical Quadrature Efficiency: Trapezoidal vs Adaptive Simpson vs Gauss-Legendre Lab

- **Project ID**: `adaptive-simpson-vs-gauss-quad-lab--gem11d4--p12`
- **Batch**: `20261230-gem-11d4` (`P12`, Category `E`)
- **Entrypoint**: `quadrature_lab.py`
- **Independent Reviews**: 3

## Overview
12-seed exploratory R&D lab comparing Composite Trapezoidal, 16-panel Adaptive Simpson, and Gauss-Legendre to 1e-8 relative error: smooth analytic GL cuts evals 99.96% vs Trap and 96.15% vs Simpson (H1 confirmed); sharp Gaussian peak (sigma=0.015) falsifies H2 due to Euler-Maclaurin trapezoidal super-convergence (129.0 evals) and global GL (144.0 optimal) beating 16-panel Adaptive Simpson (520.7 evals, max err 2.07e-10).

## Exploratory R&D Verdict
- **Official Verdict**: `部分成立`
- **Artifacts**: `results.json` (12-seed metrics), `benchmark_plot.png` (visually inspected)

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable quadrature_lab.py prototype, passed initial syntax/unit tests and 12-seed benchmark + PNG visual check.
- **V2**: Completed 3 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: CRITICAL V2 fix: seeded Adaptive Simpson with 16 initial subpanels so all 12/12 sharp-peak seeds achieve max_rel_err=2.07e-10 (down from 2.59e-02), added cumulative non-nested GL eval accounting, and preserved honest 部分成立 verdict (H1 成立, H2 已否证).

## Authoritative References
- [Trefethen (2008) Is Gauss Quadrature Better than Clenshaw-Curtis?, SIAM Review](https://doi.org/10.1137/060659831)
- [Trefethen & Weideman (2014) The Exponentially Convergent Trapezoidal Rule, SIAM Review](https://doi.org/10.1137/130932132)
- [Gander & Gautschi (2000) Adaptive Quadrature — Revisited, BIT Numerical Mathematics](https://doi.org/10.1023/A:1022318402393)
