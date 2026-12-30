# Adversarial Review & V2 Remediation Log (P01)

- **Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical).
- **Key Findings**:
  1. V1 used `TR-BDF2` self-reference for Van der Pol and Robertson (circular benchmark bias).
  2. V1 Newton solver used pure absolute tolerance, losing precision on `y2 ~ 1e-5` in Robertson.
  3. V1 Dahlquist window `t=1.0` decayed to `e^-50` (near machine epsilon) and legend overlapped curves.
- **V2 Remediations**:
  1. Replaced reference trajectories with independent SciPy `Radau` (`rtol=1e-12, atol=1e-14`).
  2. Upgraded Newton convergence to `atol=1e-15 + rtol=1e-12 * |y|`.
  3. Adjusted Dahlquist window to `t in [0, 0.2]` (`e^-10`), added warmup + 5 timing repeats, re-plotted `assets/benchmark.png`, and visually verified zero occlusion.
