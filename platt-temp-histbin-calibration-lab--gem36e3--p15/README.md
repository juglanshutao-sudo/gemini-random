# 平移与缩放漂移下概率校准（Uncalibrated/TempScale/Platt/HistBin）实验室

- **项目编号**: `platt-temp-histbin-calibration-lab--gem36e3--p15`（批次 `20261231-gem-36e3` / 槽位 `P15`）
- **分类**: D — 探索研发与对照基准实验室
- **入口文件**: `experiment.py`
- **独立评审数**: 3
- **官方结论**: **部分成立**

## 概述

12 种子配对实验：Platt（ECE 0.0549）显著优于未校准（0.1465, t=-14.82），但在 ECE 上未显著优于 TempScale（0.0593, t=-1.543）与 HistBin（0.0597, t=-1.378）。官方结论：部分成立。

## V3 修订与复验

3 名独立评审确认零泄漏且收敛充分，建议补充 Brier 配对检验；V3 修复图表标签碰撞并补齐 paired_t_brier，维持 ECE 预注册下的部分成立结论。

## 权威参照

- [Guo, C. et al. (2017) — On Calibration of Modern Neural Networks, ICML](https://arxiv.org/abs/1706.04599)
- [Platt, J. (1999) — Probabilistic Outputs for Support Vector Machines](https://www.cs.colorado.edu/~mozer/Teaching/syllabi/6622/papers/Platt1999.pdf)
- [Zadrozny, B. & Elkan, C. (2001) — Obtaining calibrated probability estimates](https://dl.acm.org/doi/10.5555/645530.655658)
