# 19:1 Imbalanced Classification: Threshold Tuning vs Class Weighting vs SMOTE Lab

- **Project ID**: `imbalanced-threshold-vs-smote-lab--gem2a4c--p13`
- **Batch**: `20261230-gem-2a4c` (`P13`, Category `E`)
- **Entrypoint**: `imbalance_lab.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `3`

## Summary
12-seed exploratory benchmark on 19:1 (5% positive) imbalanced classification comparing Base (t=0.5), Threshold Tuning, Class-Weighted (t=0.5 & tuned), and SMOTE (t=0.5 & tuned) on F1, PR-AUC, and Brier calibration.

## Official Scientific Verdict
**`成立`** (3 independent reviewers audited code, fairness, and `results.json`; visual chart verified in `benchmark_plot.png`).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: All 3 Independent Reviewers (A, B, C) flagged a CRITICAL fairness bug in V1 where Class_Weighted and SMOTE were evaluated only at hardcoded t=0.5 while Threshold_Tuned optimized t on validation data.
- **V3**: Added CW_Tuned and SMOTE_Tuned alongside fixed t=0.5 baselines and re-ran 12 seeds: all three tuned methods gain +0.24 to +0.25 F1 over Base_t05 (0.2097 -> 0.4575 / 0.4634 / 0.4508), while CW (3.35x) and SMOTE (3.23x) distort Brier score without improving PR-AUC (-0.0045). Verdict: 成立.

## Authoritative References
- [Chawla, Bowyer, Hall & Kegelmeyer (2002) SMOTE: Synthetic Minority Over-sampling Technique, JAIR](https://arxiv.org/abs/1106.1813)
- [Elor & Averbuch-Elor (2022) To SMOTE, or not to SMOTE?, arXiv](https://arxiv.org/abs/2201.08528)
- [Dal Pozzolo et al. (2015) Calibrating Probability with Undersampling for Unbalanced Classification, IEEE SSCI](https://ieeexplore.ieee.org/document/7376606)
