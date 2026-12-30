# Probability Calibration Lab: Temperature Scaling vs Platt Scaling vs Isotonic PAVA

- **批次 / 槽位**: `20261230-g9k4` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

10-seed disjoint-split calibration benchmark comparing Temperature Scaling, Platt Scaling, and Laplace-smoothed Isotonic PAVA across ECE, adaptive ECE, Brier, NLL, and calibration sample-size ablation.

## 核心机制

Bounded L-BFGS-B optimization on exact log-sum-exp BCE with Platt regularization, Laplace-smoothed PAVA (alpha=0.5) with tied-score aggregation and flat block endpoints, fixed test set for N_cal ablation, and adaptive ECE.

## V2–V3 实测结果与验收结论

N_cal=500, N_test=2000 (10 seeds): overconfident_id Uncal ECE=0.1317/NLL=0.6710 -> Temp 0.0358/0.5275, Platt 0.0380/0.5284, Isotonic 0.0529/0.5447; shifted_bias Uncal 0.1667/0.7150 -> Temp 0.1040/0.5577 -> Platt 0.0378/0.5284; nonlinear_skew Isotonic wins ECE 0.0426 (NLL=0.4602 < Uncal 0.4930).

## V2 独立对抗评审整改摘要

- Fixed BLOCKER Isotonic-PAVA 0/1 tail NLL blowup with Laplace smoothing (alpha=0.5), flat block endpoints (xmin, xmax), and tied-score aggregation.
- Fixed non-fixed test set in N_cal ablation and upgraded Temperature/Platt fitting to bounded L-BFGS-B on exact log-sum-exp BCE.
- Added adaptive_ece and empty-array guards; visually verified V2 calibration chart via view_file.

## 参考项目与文献

- https://arxiv.org/abs/1706.04599
- https://home.cs.colorado.edu/~mozer/Teaching/syllabi/6622/papers/Platt1999.pdf
- https://scikit-learn.org/stable/modules/calibration.html
- https://arxiv.org/abs/1904.01685
- https://github.com/gpleiss/temperature_scaling
