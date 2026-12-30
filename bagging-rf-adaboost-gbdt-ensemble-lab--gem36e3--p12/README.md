# 20% 标签噪声下集成学习（Bagging/RF-Stump/AdaBoost/GBDT）探索实验室

- **项目编号**: `bagging-rf-adaboost-gbdt-ensemble-lab--gem36e3--p12`（批次 `20261231-gem-36e3` / 槽位 `P12`）
- **分类**: D — 探索研发与对照基准实验室
- **入口文件**: `experiment.py`
- **独立评审数**: 3
- **官方结论**: **有条件成立**

## 概述

12 种子非线性二分类（20% 标签噪声）实验：GBDT（0.6215）与 AdaBoost（0.6208）均显著优于 Bagging（0.5576, t=5.23 与 9.014），但 GBDT 与 AdaBoost 无显著差异（t=0.051）。官方结论：有条件成立。

## V3 修订与复验

3 名独立评审认可统计结果与无泄漏切分；V3 修复图表标签遮挡并补充 RF_vs_Bagging 配对检验，维持有条件成立结论。

## 权威参照

- [Breiman, L. (1996) — Bagging Predictors, Machine Learning](https://link.springer.com/article/10.1007/BF00058655)
- [Freund, Y. & Schapire, R. (1997) — AdaBoost, JCSS](https://www.sciencedirect.com/science/article/pii/S002200009791504X)
- [Friedman, J. H. (2001) — Greedy Function Approximation (GBDT), Annals of Statistics](https://projecteuclid.org/journals/annals-of-statistics/volume-29/issue-5/Greedy-function-approximation-A-gradient-boosting-machine/10.1214/aos/1013203451.full)
