# Community Detection: 2-Phase Louvain vs Label Prop vs Girvan-Newman vs k-Free Spectral Bench

- **Batch / Slot**: `20261231-g23c` / `P01`
- **Domain**: `F` | **Status**: `V3` | **Independent Reviewers**: `3`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
All k-free 15-seed SBM benchmark: 2-Phase Louvain leads Noisy SBM (NMI 0.800) while Label Prop collapses (NMI 0.000, k_hat=1); Girvan-Newman leads Unequal SBM (NMI 0.915) at ~N^4.5 scaling vs Louvain ~N^1.5.

## V2 Adversarial Review & Remediation Highlights
Fixed Newman-Girvan modularity sum over all same-community pairs; upgraded Louvain to full 2-phase weighted graph contraction; removed oracle k leakage from Spectral and Girvan-Newman; added Unequal SBM (24/12/6) and log-log runtime scaling plot.
## Verified Reference Projects & Literature
- https://arxiv.org/abs/0803.0476
- https://arxiv.org/abs/0709.2938
- https://www.pnas.org/doi/10.1073/pnas.122653799
- https://networkx.org/documentation/stable/reference/algorithms/community.html

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
