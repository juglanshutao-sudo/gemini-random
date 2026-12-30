# 1D Bin Packing: Next-Fit vs Harmonic-10 vs First-Fit vs FFD vs BFD vs Exact HiGHS ILP Bench

- **Batch / Slot**: `20261231-g23c` / `P03`
- **Domain**: `G` | **Status**: `V3` | **Independent Reviewers**: `3`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
12-seed exact ILP benchmark (N=24): FFD & BFD hit 1.000x OPT across Uniform/Bimodal/Hard Triplets vs First-Fit 1.071x/1.083x/1.000x and Next-Fit 1.223x; log-log scaling confirms O(N^1.0) vs O(N^1.8-1.9).

## V2 Adversarial Review & Remediation Highlights
Added exact Kantorovich MILP baseline via scipy.optimize.milp (HiGHS) with symmetry breaking; added Martello-Toth L2 lower bound and true Hard Triplets; fixed Panel C xlim clipping on Next-Fit and added oversized-item validation.
## Verified Reference Projects & Literature
- https://dspace.mit.edu/entities/publication/b6bde6a7-fedf-4f2a-9184-24318ff54c85
- https://www.sigmod.org/publications/dblp/db/journals/jcss/jcss8.html
- https://d-nb.info/1365945634/34
- http://yalma.fime.uanl.mx/~roger/work/teaching/class_MILP/Docs/1990%20Knapsack%20Problems.pdf

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
