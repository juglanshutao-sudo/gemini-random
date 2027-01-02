# Adversarial Review & V2 Remediation Log (P03)

- **Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical).
- **Key Findings**:
  1. V1 `LP-Rounding` included asymmetric post-minimalization not given to `2-Approx`, biasing approximation ratios.
  2. V1 `GreedyTrap` did not actually trap Greedy.
  3. V1 Panel B bar chart on log scale distorted zero-baseline visual perception.
- **V2 Remediations**:
  1. Removed asymmetric post-minimalization from `LP-Rounding(NT)`.
  2. Constructed true Chvatal bipartite `GreedyTrap(k=12)` where Greedy hits `1.9167x` OPT and LP hits `1.0000x` OPT.
  3. Batched 5-rep timings and switched Panel B to point ± IQR/2 on log scale; visually verified `assets/benchmark.png`.
