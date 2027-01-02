# Off-Policy Evaluation Lab: DM vs IPS vs SNIPS vs DR vs Switch-DR

- **Batch**: `20261230-g6f4` | **Slot**: `P04` | **Category**: `E`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
100-trial contextual bandit off-policy evaluation benchmark comparing DM, IPS, SNIPS, DR, and Switch-DR(10) with 2-fold cross-fitted ridge reward models under good vs low propensity overlap.

## Core Mechanism
Unclipped unbiased Gaussian rewards, 2-fold cross-fitted ridge q_hat preventing in-sample overfitting bias, Kish ESS and max importance weight diagnostics, and shared-axis RMSE/|Bias| visualization.

## Verified V2/V3 Benchmark & Test Results
100 trials (N=1500): good_overlap_crossfit_biased (ESS=342.9, max_w=45.9) Switch-DR(10) RMSE=0.00699 (bias=-0.00190), DR 0.01143 (bias=+0.00011), SNIPS 0.01413, DM 0.03370, IPS 0.04620; low_overlap_crossfit_clean (ESS=28.6, max_w=236.7) SNIPS 0.05501, DR 0.06471 (bias=+0.00060), Switch-DR(10) 0.09532, DM 0.12346, IPS 0.18814; low_overlap_crossfit_biased (ESS=30.0) DM 0.02721, Switch-DR(10) 0.03985, SNIPS 0.05481, DR 0.06561, IPS 0.19711.

## Verified References
- https://arxiv.org/abs/1103.4601
- https://proceedings.neurips.cc/paper/2015/hash/39027dfad5138c9ca0c474d71db915c3-Abstract.html
- https://arxiv.org/abs/1612.01205
- https://arxiv.org/pdf/1802.03493
- https://github.com/st-tech/zr-obp
