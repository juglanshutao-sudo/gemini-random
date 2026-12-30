# P11 — 异方差回归下共形预测区间（Split-Conformal vs CQR）适应性探索实验室

- **项目 ID**：`split-conformal-cqr-interval-lab--gem33b2--p11`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3301..3312）下对比 Gaussian-Parametric、Split-Conformal-OLS、Locally-Weighted-CP 与 CQR-Quantile 在同方差与异方差机制下的 90% 预测区间覆盖率与宽度：异方差下 CQR 平均宽度缩窄 1.2615（t=-5.0499, 12/12 胜）、高噪声尾区条件覆盖率提升 +14.19%（0.8941 vs 0.7521, t=+8.196, 12/12 胜）且双机制边际覆盖均 ≥ 90.2%，官方结论：成立。

## 探索实验官方结论

- **官方结论标签**：`成立`
- **随机种子**：`3301..3312`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）均验证有限样本共形分位数公式 ceil((1-α)(n+1))/n 严格无泄漏、12 种子配对 t 检验与官方结论「成立」一致；评审员 #2 指出顶部 docstring 误写为 Heteroscedastic-Skewed（实际为 Heteroscedastic Gaussian，MINOR）。
- **V3**：V3 修正 docstring 命名一致性，复验 --self-test 2/2 PASSED 及 benchmark_plot.png 视觉检查清晰无重叠。

## 权威参照

- [Romano, Y., Patterson, E., & Candès, E. (2019) — Conformalized Quantile Regression, NeurIPS](https://arxiv.org/abs/1905.03222)
- [Lei, J. et al. (2018) — Distribution-Free Predictive Inference for Regression, JASA](https://doi.org/10.1080/01621459.2017.1307116)
- [Angelopoulos, A. N. & Bates, S. (2023) — Conformal Prediction: A Gentle Introduction, Foundations & Trends in ML](https://arxiv.org/abs/2107.07511)
