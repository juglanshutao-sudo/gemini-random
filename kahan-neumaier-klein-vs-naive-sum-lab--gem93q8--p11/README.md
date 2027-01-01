# Kahan vs Neumaier vs Klein 二阶补偿求和与朴素浮点求和精度/耗时对照实验

- **项目编号**：`kahan-neumaier-klein-vs-naive-sum-lab--gem93q8--p11`（批次 `20270101-gem-93q8` / 槽位 `P11`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体评审
- **官方实验结论**：`有条件成立`
- **状态**：已完成（V3 复验通过）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，基准 math.fsum，25 次中位数纳秒计时）：Klein 在 R2 尖峰抵消显著优于 Kahan（p<0.05），在 R3 三级分批抵消中达到 0.00e+00 误差并显著优于一阶 Neumaier（2.84e-14, t=-20.44），但纯 Python 耗时达朴素求和 9.11x（超过 5.0x 阈值）；官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 3 名独立子智能体逐行代码与实验评审。
- **V3**：响应 3 名独立评审（A/B/C）：重构 R3 为三级分批抵消使 Klein 与 Neumaier 清晰分离，采用 5 次预热 + 25 次 perf_counter_ns 中位数计时，修正 Panel 2 ylim(bottom=0) 与 Panel 3 精确零误差标注并完成视觉复核。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [W. Kahan, Further Remarks on Reducing Truncation Errors (CACM, 1965)](https://dl.acm.org/doi/10.1145/363707.363723)
- [A. Neumaier, Rundungsfehleranalyse einiger Verfahren zur Summation endlicher Summen (ZAMM, 1974)](https://onlinelibrary.wiley.com/doi/10.1002/zamm.19740540106)
- [A. Klein, A Generalized Kahan-Babuška-Summation-Algorithm (Computing, 2006)](https://link.springer.com/article/10.1007/s00607-005-0139-x)
