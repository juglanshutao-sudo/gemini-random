# P11 — 高维相关稀疏与稠密回归中 OLS、Ridge、Lasso 与 ElasticNet 对照探索实验室

- **项目 ID**：`elasticnet-lasso-ridge-sparse-lab--gem34c1--p11`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3401..3412，p=60, n=90）下对比 OLS-PinV、Ridge-L2、Lasso-CD 与 ElasticNet-CD：相关稀疏机制下 ElasticNet 显著优于 OLS（t=-10.24, 12/12）与 Ridge（t=-6.55, 12/12），对 Lasso 胜 10/12 种子但差异未达显著（-0.0278, t=-1.4501）；稠密机制下 Ridge 显著优于 Lasso（t=-3.96, 10/12），官方结论：部分成立。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **随机种子**：`3401..3412`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）均独立复算全部统计量（0 误差）并一致认可「部分成立」结论客观诚实，同时记录超参网格规模差异（12 vs 6 vs 5）作为解释边界。
- **V3**：在 README 与报告中如实呈现 4 项判据与超参搜索边界，复验 --self-test 2/2 PASSED 及 benchmark_plot.png 视觉检查清晰无重叠。

## 权威参照

- [Zou, H. & Hastie, T. (2005) — Regularization and Variable Selection via the Elastic Net, JRSS-B](https://doi.org/10.1111/j.1467-9868.2005.00503.x)
- [Tibshirani, R. (1996) — Regression Shrinkage and Selection via the Lasso, JRSS-B](https://doi.org/10.1111/j.2517-6161.1996.tb02080.x)
- [Friedman, J., Hastie, T., & Tibshirani, R. (2010) — Regularization Paths via Coordinate Descent (glmnet), JSS](https://doi.org/10.18637/jss.v033.i01)
