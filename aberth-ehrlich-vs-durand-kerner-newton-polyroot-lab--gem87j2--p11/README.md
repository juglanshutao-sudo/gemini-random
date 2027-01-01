# P11 — Aberth-Ehrlich 三次收敛 vs Durand-Kerner、Newton 降阶与伴随矩阵 QR 多项式求根探索实验室

- **项目 ID**: `aberth-ehrlich-vs-durand-kerner-newton-polyroot-lab--gem87j2--p11`
- **批次**: `20270101-gem-87j2` | **分类**: `D` (探索研发与对照基准实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `experiment.py` | **独立评审**: `3 名`
- **探索研发官方结论**: `部分成立`

## 概述

12 种子多项式求根对照实验（df=11, t_crit=2.201）：H1 成立（良态 12 次多项式 AE 13.33 次迭代显著少于 DK 27.75 次，t=10.54）；H2 被否证（病态 14 次类 Wilkinson 多项式在 max_iter=200 下 AE Hausdorff 误差 6.92e-7 反而大于 Newton-Deflation 2.23e-7 与 DK 5.39e-8，t=-46.47）；H3 成立（聚簇近重根 AE 19.83 vs DK 34.83 迭代 t=36.74，且 LAPACK 伴随矩阵 QR 0.105ms 显著快于纯 Python AE 1.018ms，t=15.18）。官方结论：部分成立。

## 12 种子对照实验图表

![基准实验三联图](benchmark_plot.png)

完整 12 种子逐项原始统计结果与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## 验证与 V3 迭代记录

- **实测验证**: 12 种子复现通过；verdict=部分成立（H1_t=10.54 成立，H2_t=-46.47 否证，H3a_t=36.74 / H3b_t=15.18 成立）。
- **V3 修复与复验**: 根据 3 名独立评审意见修复：Panel A 中对触及 max_iter=200 上限的 Durand-Kerner 柱体明确标注为 '200+' 避免误读为已收敛，在项目目录内重跑 12 种子并完成图表视觉复验。

## 参考来源

- [Aberth, O. (1973) — Iteration Methods for Finding All Zeros of a Polynomial Simultaneously, Math. Comp. 27(122): 339-344](https://doi.org/10.1090/S0025-5718-1973-0329236-7)
- [Bini, D. A. (1996) — Numerical Computation of Polynomial Zeros by Means of Aberth's Method, Numerical Algorithms 13: 179-200](https://doi.org/10.1007/BF02207694)
- [Wilkinson, J. H. (1963) — Rounding Errors in Algebraic Processes, Prentice-Hall](https://archive.org/details/roundingerrorsin0000wilk)
