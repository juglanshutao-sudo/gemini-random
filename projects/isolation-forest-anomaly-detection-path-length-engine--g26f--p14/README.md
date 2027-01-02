# Isolation Forest Anomaly Detection & Path-Length Scoring Engine

**Batch**: `20261231-g26f` | **Slot**: `P14` | **Domain**: `E` | **Category**: `ai_ml` | **Status**: `V3`

## Overview
Pure-Python Isolation Forest (Liu, Ting & Zhou 2008) with exact BST harmonic normalization c(n), subsampling, anomaly scoring, and pairwise ROC-AUC evaluation.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Added strict validation for sample_size >= 2, empty/ragged feature rows, query dimension mismatches, non-finite (NaN/Inf) values, and ROC-AUC length mismatches.
- Added dedicated validation unit test suite alongside the high-AUC outlier separation test.

## Verified References
- [Liu, Ting & Zhou (ICDM 2008) — Isolation Forest](https://www.semanticscholar.org/paper/Isolation-Forest-Liu-Ting/00a1077d298f2917d764eb729ab1bc86af3bd241)
- [scikit-learn — IsolationForest Documentation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html)
- [Wikipedia — Isolation forest](https://en.wikipedia.org/wiki/Isolation_forest)
