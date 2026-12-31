# Independent Adversarial Review & V2 Remediation Log

- **Project**: `opt1d-golden-section-vs-fibonacci-vs-brent-vs-nelder-mead-bench--g33w--p03`
- **Batch / Slot**: `20261231-g33w` / `P03`
- **Review Date**: `2026-12-31`
- **Independent Reviewers**: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification)

## V1 -> V2 Remediation Summary

- R1: Added hostile `Kinked_Abs` (C0 non-smooth) and `Boundary_Near` regimes, harmonized `tol_sweep` to 10 seeds with full raw CSV logging, and reported paired-seed median + IQR of `fevals(GoldenSection)/fevals(Brent)`.
- R2: Fixed `nelder_mead_1d` premature boundary collapse (verified on `(x - 0.02)^2` on `[0, 1]`), added `a < b` & `tol > 0` validation across all 4 solvers, fixed `fibonacci_search` `b - a <= tol` negative-index wraparound, and parameterized Brent's `abs_floor = min(1e-11, 0.1*tol)`.
- R3: Fixed matplotlib `set_xticklabels` UserWarning in Panel D via `set_xticks`, overlaid jittered seed points in Panel A, added `iqr_x_err` dot+IQR plot in Panel B, added IQR bands to Panel C, and labeled `tol=1e-8` & `1x parity` lines.

## Verification Evidence

- Automated unit tests (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual inspection of V1 & V2 `assets/benchmark.png` via image viewer: **PASS**
- Environment note: Remote GitHub push pending due to absent PAT in sandbox (`completed_local_pending_remote_push`).
