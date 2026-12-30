# Weighted Set Cover Benchmark: Greedy-Chvatal vs LP-Rounding vs Primal-Dual vs Exact BnB

- **Batch / Slot**: `20261231-g24d` / `P03`
- **Domain**: `G` | **Exploration**: `True` | **Real Demand**: `False`
- **Stage**: `V3` (verified after independent adversarial review & V2 remediation)

## Overview
Complete V3 implementation delivered inside the Gemini Random autonomous R&D lab (`gemini-random`).

## References
- https://pubsonline.informs.org/doi/10.1287/moor.4.3.233
- https://epubs.siam.org/doi/10.1137/0211045
- https://www.designofapproxalgs.com/book.pdf
- https://cgi.di.uoa.gr/~sgk/teaching/grad/handouts/karp.pdf

## V2 Remediation Summary
V2 added real root LP lower bound via HiGHS + feasibility/non-negative checks, symmetric redundancy pruning across Greedy/Primal-Dual/LP-Rounding-1x, logged LP integrality gap (n=15 seeds), and clamped [min,max] whiskers >= 1.0.

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests`): **PASS**
- Independent review (3 reviewer(s)): R&D Fairness Reviewer, R&D Math Correctness Reviewer, R&D Visual & Stats Reviewer
- Environment constraints: `completed_local_pending_remote_push`; `blocked_by_sandbox_chromium_zygote` (for web canvas screenshots).
