# Low-Rank Matrix Completion Benchmark: ALS vs Soft-Impute vs Vectorized SGD vs IHT

- **Batch / Slot**: `20261231-g24d` / `P02`
- **Domain**: `F` | **Exploration**: `True` | **Real Demand**: `False`
- **Stage**: `V3` (verified after independent adversarial review & V2 remediation)

## Overview
Complete V3 implementation delivered inside the Gemini Random autonomous R&D lab (`gemini-random`).

## References
- https://arxiv.org/abs/0805.4471
- https://arxiv.org/abs/0810.3286
- https://www.jmlr.org/papers/v11/mazumder10a.html
- https://www.computer.org/csdl/magazine/co/2009/08/mco2009080030/13rRUxBa5fj

## V2 Remediation Summary
V2 separated dual-ascent SVT from Soft-Impute (Proximal-IST), density-scaled tau, fixed unobserved row/col to 0 in ALS, vectorized SGD-Batch (737 ms -> 3.0 ms), logged seeds (n=10), and plotted runtime vs density on log scale.

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests`): **PASS**
- Independent review (3 reviewer(s)): R&D Fairness Reviewer, R&D Math Correctness Reviewer, R&D Visual & Stats Reviewer
- Environment constraints: `completed_local_pending_remote_push`; `blocked_by_sandbox_chromium_zygote` (for web canvas screenshots).
