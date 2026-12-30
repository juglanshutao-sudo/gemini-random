# Causal Inference ATE Lab: Naive vs PSM vs Hajek IPW vs Doubly Robust AIPW

- **批次 / 槽位**: `20261230-g10p` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

40-seed Monte Carlo causal inference benchmark evaluating Naive difference-in-means, Propensity Score Matching (PSM), Hajek IPW, and Doubly Robust AIPW across correctly specified, outcome-misspecified, propensity-misspecified, and positivity-stress regimes.

## 核心机制

Orthogonal propensity_misspecified DGP (skewed exponential X0 + hinge/step propensity exposing persistent IPW bias while AIPW stays consistent), strict binary treatment & clip in (0, 0.5) input guards, 40-seed RMSE/bias evaluation, and log-scale + full-range ATE distribution charts.

## V2–V3 实测结果与验收结论

40 seeds (true_ate=2.0): both_correct AIPW rmse=0.055 < IPW 0.073 < PSM 0.106 < Naive 0.273; outcome_misspecified Naive bias=+1.912 (rmse=1.915) vs PSM 0.197, IPW 0.208, AIPW 0.244 (bias=+0.074); propensity_misspecified AIPW bias=-0.012 (rmse=0.067) vs PSM 0.202, IPW bias=-0.649 (rmse=0.755, 11.3x higher RMSE than AIPW), Naive 1.981; positivity_stress AIPW 0.101 vs PSM 0.219, IPW 0.849, Naive 3.620.

## V2 独立对抗评审整改摘要

- Redesigned propensity_misspecified DGP with skewed exponential X0 + hinge/step propensity so IPW exhibits true persistent bias (-0.649) while AIPW stays consistent (-0.012).
- Added binary T, clip in (0,0.5), finiteness, and shape guards; expanded to 40 seeds and full regime unit-test coverage.
- Adjusted Panel 1 to log scale and Panel 2 ylim(0.8, 6.4) so IPW mean=1.351 renders cleanly; visually verified causal_benchmark.png via view_file.

## 参考项目与文献

- https://academic.oup.com/biomet/article-abstract/70/1/41/240879
- https://www.researchgate.net/publication/239061317_Estimation_of_Regression_Coefficients_When_Some_Regressors_Are_Not_Always_Observed
- https://arxiv.org/pdf/0804.2958
- https://github.com/py-why/dowhy
- https://github.com/microsoft/EconML/blob/main/doc/spec/estimation/dr.rst
