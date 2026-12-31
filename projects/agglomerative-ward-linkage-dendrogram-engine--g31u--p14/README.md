# Agglomerative Hierarchical Clustering Engine (Lance-Williams Single/Complete/Average/Ward)

**Batch**: `20261231-g31u` | **Slot**: `P14` | **Category**: `D` | **Stage**: `V3`

## Overview
Pure-NumPy Lance-Williams agglomerative clustering engine supporting Single, Complete, Average, and Ward linkage with exact SciPy-parity merge heights, dendrogram cutting, and strict input guards.

## Core Mechanism
Lance-Williams distance recurrence across active cluster pairs with canonical `(dist, i, j)` tie-breaking, 2D/finite input validation, and `cut_tree(Z, k)` cluster extraction.

## Reference Projects & Gap Analysis
- https://github.com/Pranav123221/Agglomerative-Hierarchical-Clustering
- https://github.com/mikekestemont/HAC-python/blob/master/HACluster/linkage.py
- https://github.com/learn-co-curriculum/dsc-hierarchical-agglomerative-clustering-codealong

**Gap Analysis**: Educational HAC implementations often omit Ward's variance-minimizing Lance-Williams update, fail on 1D/NaN inputs, or diverge on ties; this engine achieves `rtol=1e-6` parity with `scipy.cluster.hierarchy.linkage` across all 4 methods.

## Verified V2 Results & Testing
- **Tests**: 2/2 `unittest` verified against `scipy.cluster.hierarchy.linkage` (`rtol=1e-6`) plus 1D/NaN/Inf guards.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P14` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Systems & Interactive QA reviewer (R5)): Added strict 2D shape, `n >= 2`, and `np.isfinite` (`NaN`/`Inf`) validation; switched tie-breaking to canonical `(dist, i, j)` order matching SciPy.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/agglomerative.py`
