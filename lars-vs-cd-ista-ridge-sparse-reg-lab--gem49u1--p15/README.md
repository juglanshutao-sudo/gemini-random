# 最小角回归 LARS vs 热启动坐标下降 Lasso、ISTA 与岭回归稀疏恢复探索实验

- **项目编号**：`lars-vs-cd-ista-ridge-sparse-reg-lab--gem49u1--p15`（批次 `20261231-gem-49u1` · 槽位 `P15`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 简介
在高维回归（n_train=120, n_val=60, n_test=200, p=200, 3 工况 × 12 种子，20 点热启动网格）上对比纯 LARS、CD-Lasso、ISTA 与 Ridge。官方结论：有条件成立（R1/R2 稀疏场景 LARS 以 9.1ms 达到与 CD-Lasso/ISTA 同等 MSE 与 Precision@s=0.992 且显著击败 Ridge；R3 稠密信号下 Ridge 以 12.59 显著反超 LARS 15.55, t=+3.04）。

## 探索实验官方结论
- **官方结论标签**：**有条件成立**（12 种子 `4901..4912`，配对 $t$ 检验 `df=11, t_crit=2.201`）
- **结果数据与图表**：`results.json`、`benchmark_plot.png`（已视觉复验无遮挡）

## V3 评审修复与验证记录
采纳 3 名评审高优意见：将 CD-Lasso/ISTA/Ridge 网格加密至 20 点并启用 CD/ISTA 热启动以对齐搜索预算、新增阈值无关排序指标 Precision@s 公平评估 Ridge，复验结论保持有条件成立。

## 权威参照
- [Efron, Hastie, Johnstone & Tibshirani (2004) — Least Angle Regression, Annals of Statistics 32(2)](https://doi.org/10.1214/009053604000000067)
- [Friedman, Hastie & Tibshirani (2010) — Regularization Paths for Generalized Linear Models via Coordinate Descent, JSS 33(1)](https://doi.org/10.18637/jss.v033.i01)
- [Beck & Teboulle (2009) — A Fast Iterative Shrinkage-Thresholding Algorithm (FISTA/ISTA), SIAM J. Imaging Sci.](https://doi.org/10.1137/080716542)
