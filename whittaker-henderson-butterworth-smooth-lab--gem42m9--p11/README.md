# Whittaker-Henderson 惩罚最小二乘 vs Butterworth/高斯/滑动平均 12 种子平滑实验室

- **项目编号**：`whittaker-henderson-butterworth-smooth-lab--gem42m9--p11`（批次 `20261231-gem-42m9` / 槽位 `P11`）
- **分类**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`部分成立`

## 项目简介

采用 6 校准种子独立网格调优 + 12 测试种子（4201..4212）零泄漏对照：在尖峰信号上 Whittaker_PLS (RMSE=0.06951) 显著优于高斯 (t=-8.3906) 与滑动平均 (t=-13.9118)，与充分调优的零相位 Butterworth (0.06873, t=1.3356) 统计打平；阶跃信号胜 2/3。官方结论：部分成立。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 3 名独立只读子智能体评审。
- **V3**：根据 Reviewer #3 MAJOR 意见引入 6 个独立校准种子（4101..4106）公平调优全部 4 种方法的超参数，消除基线欠调偏差并将结论诚实修正为「部分成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)


## 权威参考资料

- [Eilers, P. H. C. (2003) — A Perfect Smoother, Analytical Chemistry 75(14)](https://pubs.acs.org/doi/10.1021/ac034173t)
- [Whittaker, E. T. (1923) — On a New Method of Graduation, Proc. Edinburgh Math. Soc.](https://doi.org/10.1017/S0013091500077853)
- [SciPy Signal — butter & filtfilt Documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.filtfilt.html)
