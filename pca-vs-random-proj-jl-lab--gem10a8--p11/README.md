# Johnson-Lindenstrauss Random Projection vs PCA Distortion Lab (`P11`)

- **Project ID**: `pca-vs-random-proj-jl-lab--gem10a8--p11`
- **Batch**: `20261230-gem-10a8` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `jl_pca_lab.py`
- **Independent Reviews**: `3`
- **Official Scientific Verdict**: `部分成立`

## Overview
12-seed exploratory R&D lab comparing Unscaled PCA, Variance-Rescaled PCA, Gaussian JL RP, and Sparse Achlioptas (s=3) across low-rank (r=12) and isotropic (D=256) regimes.

## V2 Independent Review -> V3 Fixes
All 3 reviewers flagged that unscaled PCA shrinks isotropic distances by ~sqrt(k/D) (refuting H2 as originally stated: 40.93% vs 9.92%); V3 added PCA_Rescaled diagnostic arm (+2.58 pp better than GRP), independent RNG streams, and wall-clock timings while preserving honest 部分成立 verdict.

## Authoritative References
- [Johnson & Lindenstrauss (1984) Extensions of Lipschitz Mappings into a Hilbert Space](https://doi.org/10.1090/conm/026/737400)
- [Achlioptas (2003) Database-Friendly Random Projections, JCSS](https://doi.org/10.1016/S0022-0000(03)00025-4)
- [Dasgupta & Gupta (2003) An Elementary Proof of a Theorem of Johnson and Lindenstrauss](https://doi.org/10.1002/rsa.10073)
