# Right-Censored Survival Analysis Lab: Kaplan-Meier vs Cox PH (Exact Breslow) vs Weibull AFT

- **批次 / 槽位**: `20261230-g12r` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

10-seed right-censored survival analysis benchmark comparing Kaplan-Meier, semi-parametric Cox PH (exact Breslow tie-handling with analytical gradient), and parametric Weibull AFT across Weibull PH, Bimodal PH, and Non-PH Crossing-Hazards regimes using Uno's IPCW C-index.

## 核心机制

Exact Breslow partial likelihood grouping tied descending event times with max-shifted log-sum-exp and analytical gradient, Uno's IPCW C-index correcting censoring bias, Bimodal PH hazard-jump regime differentiating semi-parametric Cox PH from parametric Weibull AFT, and held-out Mean ± SD curve recovery.

## V2–V3 实测结果与验收结论

10 seeds (N=480, held-out test split): on Bimodal PH hazard jump [6,10], semi-parametric Cox PH achieves held-out curve MAE=0.0514 vs parametric Weibull AFT MAE=0.1009 (1.96x better calibration); under Non-PH Crossing Hazards, Uno IPCW C-index drops to 0.604 (vs ~0.75-0.77 under PH).

## V2 独立对抗评审整改摘要

- Fixed BLOCKER Breslow tie-handling bug in fit_cox_ph by grouping distinct descending event times with max-shifted log-sum-exp and analytical gradient; verified exact 3-way tie loss in unit tests.
- Added Bimodal PH regime distinguishing Cox PH from Weibull AFT, implemented Uno's IPCW C-index, and added strict positive-time / binary-event / shape validation guards.
- Added 10-seed Mean ± SD error bars to Panel 2, Oracle DGP ceiling to Panel 1, and held-out JSON-backed Mean ± SD curves to Panel 3; visually verified V2 survival_benchmark.png via view_file.

## 参考项目与文献

- https://web.stanford.edu/~lutian/coursepdf/KMpaper.pdf
- https://jhanley.biostat.mcgill.ca/c626/cox_jrssB_1972_hi_res.pdf
- https://pubmed.ncbi.nlm.nih.gov/7069920/
- https://pubmed.ncbi.nlm.nih.gov/10474158/
- https://github.com/CamDavidsonPilon/lifelines
- https://github.com/sebp/scikit-survival
