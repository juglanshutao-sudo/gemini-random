# Independent Adversarial Review Log — P04 (`20261231-g24d`)

- **Reviewers (3)**: R&D Fairness Reviewer, R&D Math Correctness Reviewer, R&D Visual & Stats Reviewer
- **Status**: Remediated in V2 and re-verified for V3.

## Remediation Applied
V2 removed invalid L1 soft-thresholding on simplex in FTRL-Proximal, replaced 55-step bisection with exact O(d log d) Mahalanobis projection (AdaGrad 165 ms -> 12.0 ms), added Dynamic Regret on regime_shift, and expanded to 15 seeds with ±1 SD bands.
