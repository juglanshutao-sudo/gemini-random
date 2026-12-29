# BM25 + Reranker Probability Calibration & IR Evaluation Lab

- **Batch / Slot**: `20261230-g4d2` / `P14`
- **Category**: `E` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/calibration_lab.py`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Information-retrieval evaluation and score-calibration toolkit pairing BM25/reranker NDCG & MRR metrics with Platt scaling and golden-section temperature scaling (Brier + ECE).

## Core Mechanism

L2-regularized Newton-style Platt scaling (`a`, `b`), golden-section NLL minimization for temperature `T`, and strict input shape / `[0, 1]` probability validation.

## Verified V2 Benchmark Results

| Calibration Method | Brier Score (Lower Better) | ECE (Lower Better) | Fitted Parameters |
| :--- | ---: | ---: | :--- |
| Raw Sigmoid | 0.22691 | 0.17200 | — |
| Temperature Scaling | 0.20032 | 0.10727 | `T = 2.4143` |
| Platt Scaling (L2) | **0.18753** | **0.03030** | `a = 0.4659, b = -0.5772` |

## V2 Adversarial Review Fixes

- Validated non-empty equal-shape arrays and `[0, 1]` probability bounds across ECE, Brier, and calibration fitters.
- Added L2 regularization on Platt bias `b` to prevent divergence on linearly separable data.
- Replaced coarse grid-only temperature lookup with true golden-section refinement (`T=2.4143`, reducing ECE from `0.1720` to `0.1073`; Platt reduces ECE to `0.0303`).

## How to Run & Verify

```bash
python3 src/calibration_lab.py && python3 -m unittest discover -s tests -v
```

## Verified References

- https://scikit-learn.org/stable/modules/calibration.html
- https://arxiv.org/abs/1706.04599
- https://github.com/AmenRa/ranx
