# Huber M-估计 vs OLS / LAD-L1 / Theil-Sen 12 种子鲁棒回归对照实验

- **项目编号**：`huber-reg-vs-ols-lad-theilsen-robust-lab--gem97u3--p15`
- **所属批次**：`20270101-gem-97u3`（槽位 `P15`，分类 `D` · 探索性系统算法与鲁棒统计 12 种子对照实验）
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`有条件成立`
- **当前状态**：`V3 已完成`

## 核心摘要

12 种子配对 t 检验（N=120, df=11, t_crit=2.201）：R1 纯高斯噪声下 Huber 斜率误差 0.049 逼近 OLS（0.055）；R2 15% 纵向离群点下 Huber（0.034）显著优于 OLS（0.278，t=3.97）；R3 12% 高杠杆异常点下 Huber 崩溃至 3.686，显著劣于 Theil-Sen（0.342，t=-104.52）。官方结论：有条件成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 3 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应 3 名独立评审（A/B/C）：在 fit_theil_sen 中补齐全相同 x 坐标时的空 slopes 防护，12 种子复跑与统计检验全通过。

## 权威参照（≥ 3 项）

- [Peter J. Huber (1964), Robust Estimation of a Location Parameter (Annals of Mathematical Statistics 35(1):73–101)](https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-35/issue-1/Robust-Estimation-of-a-Location-Parameter/10.1214/aoms/1177703732.full)
- [P. K. Sen (1968), Estimates of the Regression Coefficient Based on Kendall's Tau (JASA 63(324):1379–1389)](https://doi.org/10.1080/01621459.1968.10480934)
- [R. A. Maronna, R. D. Martin, V. J. Yohai & M. Salibián-Barrera (2019), Robust Statistics: Theory and Methods (2nd ed., Wiley)](https://onlinelibrary.wiley.com/doi/book/10.1002/9781119214656)
