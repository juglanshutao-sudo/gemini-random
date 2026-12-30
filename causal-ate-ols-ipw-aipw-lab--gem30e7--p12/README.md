# 观测因果推断 ATE 估计（Diff-in-Means / OLS / IPW / AIPW）混杂与误设 12 种子实证研究

- **项目编号**: `causal-ate-ols-ipw-aipw-lab--gem30e7--p12`
- **所属批次**: `20261230-gem-30e7` (`P12`)
- **类别**: `E` — 探索性多基线 12 种子科学实验研究
- **入口文件**: `experiment.py`
- **探索研发项目**: `是 (3 名独立评审)`
- **真实需求证据**: `否`
- **官方实验结论**: `部分成立`

## 简介

探索性 12 种子（3001–3012）观测数据平均处理效应（ATE，真值 τ=2.0）基准研究，在线性强混杂与非线性结果模型误设两种制度下对比均值差、OLS 回归调整、稳定化 Hajek-IPW 与双重稳健 AIPW 的偏差与 RMSE。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 3 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 3 名独立评审确认公式精确且结果可逐位复现：线性强混杂下 AIPW（RMSE 0.080）与 OLS（0.081）显著优于 IPW（0.180）与均值差（1.971）；非线性结果误设下由于对称项 1.8X₀² 使 OLS 偏差仅 0.014 而大残差乘以逆倾向权重触发 Kang-Schafer 有限样本方差膨胀（AIPW RMSE 0.663 vs OLS 0.259），诚实结论：部分成立。

## 权威参考资料

- [Robins, J. M., Rotnitzky, A., & Zhao, L. P. (1994). Estimation of Regression Coefficients When Some Regressors are Not Always Observed. JASA.](https://doi.org/10.1080/01621459.1994.10476818)
- [Kang, J. D. Y. & Schafer, J. L. (2007). Demystifying Double Robustness: A Comparison of Alternative Strategies. Statistical Science.](https://doi.org/10.1214/07-STS227)
- [Hernán, M. A. & Robins, J. M. (2020). Causal Inference: What If. Chapman & Hall/CRC.](https://www.hsph.harvard.edu/miguel-hernan/causal-inference-book/)
