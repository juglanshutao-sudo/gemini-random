# Review & Remediation Log — P01 (20270102-g52b)

## Independent Adversarial Reviews (R1–R3)
- **R1 (Algorithm Correctness)**:
  - **[P0]** SSOR backward solve omitted the diagonal scaling factor $D$, causing non-symmetric $M^{-1}$ (asymmetry $3.13 \times 10^{-3}$ at $\omega=1.2$).
  - **[P0]** Zero diagonal entries triggered unhandled `ZeroDivisionError`.
  - **[P1]** Missing validation for $0 < \omega < 2$, non-SPD / NaN / `bool` inputs.
- **R2 (Benchmark Methodology)**:
  - **[P1]** Unconverged `steepest_descent` (hitting iteration cap 400 on `anisotropic`) was plotted identically to converged runs without DNF flagging.
  - **[P1]** Single-shot sub-millisecond timing suffered +1ms/+2ms OS scheduler tick spikes.
- **R3 (Visualization & Data Integrity)**:
  - Verified 100% CSV-to-JSON consistency (48 rows, 0 diffs).
  - **[P1/P2]** Requested explicit DNF hollow markers on charts and numeric `rel_res_med` instead of formatted strings in JSON.

## V2 Remediation & Verification
- Rewrote SSOR preconditioner to true symmetric $(D + \omega L) D^{-1} (D + \omega U) / (\omega (2 - \omega))$, verified exact symmetry and SPD convergence in unit tests.
- Added strict input validation for `omega`, zero diagonals, non-SPD/asymmetric matrices, `NaN`/`Inf`, and `bool` values.
- Upgraded benchmark harness with `gc.disable()`, warmup, and adaptive inner batching; added hollow DNF markers and caption `"Hollow = DNF (cap=400, res~1.7e-1)"`.
- Re-ran full 48-row benchmark and visually verified V2 `assets/benchmark.png` via `view_file` (zero label overlap, crisp log-scale curves and IQR bands).
