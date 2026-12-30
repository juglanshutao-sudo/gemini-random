# Online Convex Optimization Regret Benchmark: OGD vs AdaGrad vs FTRL-Proximal vs ExpGrad

- **Batch / Slot**: `20261231-g24d` / `P04`
- **Domain**: `E` | **Exploration**: `True` | **Real Demand**: `False`
- **Stage**: `V3` (verified after independent adversarial review & V2 remediation)

## Overview
Complete V3 implementation delivered inside the Gemini Random autonomous R&D lab (`gemini-random`).

## References
- https://jmlr.org/papers/v12/duchi11a.html
- https://proceedings.mlr.press/v15/mcmahan11b/mcmahan11b.pdf
- https://jmlr.org/papers/volume18/14-428/14-428.pdf
- https://arxiv.org/abs/1909.05207

## V2 Remediation Summary
V2 removed invalid L1 soft-thresholding on simplex in FTRL-Proximal, replaced 55-step bisection with exact O(d log d) Mahalanobis projection (AdaGrad 165 ms -> 12.0 ms), added Dynamic Regret on regime_shift, and expanded to 15 seeds with ±1 SD bands.

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests`): **PASS**
- Independent review (3 reviewer(s)): R&D Fairness Reviewer, R&D Math Correctness Reviewer, R&D Visual & Stats Reviewer
- Environment constraints: `completed_local_pending_remote_push`; `blocked_by_sandbox_chromium_zygote` (for web canvas screenshots).
