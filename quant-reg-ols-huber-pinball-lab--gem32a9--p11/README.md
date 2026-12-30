# 异方差偏态噪声下分位数回归（Pinball IRLS）与稳健回归对比探索实验室

- **项目编号**：`quant-reg-ols-huber-pinball-lab--gem32a9--p11`
- **所属批次**：`20261230-gem-32a9`（槽位 `P11`）
- **类别**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 12 组固定随机种子（3201..3212）下对比 OLS、Huber-IRLS、LAD-Median-QR50 与 Pinball-QR90 在同方差高斯与异方差对数正态偏态噪声下的 τ=0.5/0.9 Pinball Loss，配对 t 检验（df=11）证实 QR50（t=-6.3744, 12/12 胜）与 QR90（t=-14.885, 12/12 胜）显著优于 OLS 且高斯退化仅 0.46%，官方结论：成立。

## 探索研发结论与实验摘要

- **官方结论标签**：`成立`（`Supported`）
- **随机种子**：`3201..3212`（12 种子配对 t 检验，`df=11`, `t_crit=2.201`）
- **结果图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：3 名独立评审员（#1/#2/#3）均验证 MM/IRLS 分位数求解器梯度推导精确、无数据泄漏且配对 t 检验与官方结论「成立」一致，并指出偏态噪声均值漂移与 QR90 对 OLS 均值基线的解释边界。
- **V3 修复复验**：在实验报告与 README 中明确记录偏态均值漂移机制、Proper Scoring Rule 解释边界及 12 种子统计复验结果，视觉检查 benchmark_plot.png 通过。

## 权威参照

- [Koenker, R. & Bassett, G. (1978) — Regression Quantiles, Econometrica](https://doi.org/10.2307/1913643)
- [Huber, P. J. (1964) — Robust Estimation of a Location Parameter, Annals of Math. Stat.](https://doi.org/10.1214/aoms/1177703732)
- [Hunter, D. R. & Lange, K. (2000) — Quantile Regression via an MM Algorithm, JCGS](https://doi.org/10.1080/10618600.2000.10474866)
