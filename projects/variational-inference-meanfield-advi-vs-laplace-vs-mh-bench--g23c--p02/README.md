# Posterior Inference: Mean-Field & Full-Rank ADVI vs Laplace vs Importance Sampling vs MH Bench

- **Batch / Slot**: `20261231-g23c` / `P02`
- **Domain**: `E` | **Status**: `V3` | **Independent Reviewers**: `3`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
12-seed benchmark: Mean-Field ADVI collapses to 0.367x true std at rho=0.9 (Full-Rank ADVI recovers 0.993x); on non-Gaussian 2D Banana (b=0.5), Laplace fails (mean L2 err 2.00) while IS (0.34) and MH (0.48) recover the curved posterior.

## V2 Adversarial Review & Remediation Highlights
Added non-Gaussian 2D Banana posterior exposing Laplace mode-trapping failure; added Full-Rank Cholesky ADVI; added Kish ESS (IS) and autocorrelation ESS + acceptance rate (MH); replaced 1e-8 clamped log panel with linear Banana error and Pareto frontier.
## Verified Reference Projects & Literature
- https://arxiv.org/abs/1601.00670
- https://arxiv.org/abs/1401.0118
- https://pubs.aip.org/aip/jcp/article/21/6/1087/202680/Equation-of-State-Calculations-by-Fast-Computing
- https://academic.oup.com/biomet/article-abstract/57/1/97/284580

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
