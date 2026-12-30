# 离散分布采样算法对比实验室：线性扫描 vs 二分 CDF vs Vose 别名法 vs 拒绝采样

- **项目 ID**：`discrete-sampling-binary-alias-rejection-lab--gem26a3--p13`
- **所属批次**：`20261230-gem-26a3`（槽位 `P13`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **状态**：`已完成 (V3)`
- **独立评审人数**：`3`
- **主入口**：`experiment.py`
- **官方探索结论**：`部分成立`


## 简介

在 K=256 类、Q=30,000 次采样、12 种子下含预处理时间对比 4 种离散采样算法在 Zipf(s=1.2) 与均匀分布上的耗时与总变差距离（TVD）；Vose Alias 在 Zipf 上比拒绝采样快 51.69×（H2 成立）且全部 TVD < 0.05（H3 成立），但对比 C 实现 bisect_left 的 BinaryCDF 仅快 1.11×（<1.5×，H1 否证），诚实结论「部分成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)

## V2 独立评审与 V3 修复复验

3 名独立评审一致 PASS：Vose Alias 浮点尾项保护与索引截断严谨，TVD 严格复现，客观揭示 Python 解释器循环对比 C 级 bisect_left 的常数因子效应。

## 权威参考资料

- [Vose, M. D. (1991). A linear algorithm for generating random numbers with a given distribution. IEEE TSE](https://doi.org/10.1109/32.92917)
- [Schwarz, K. (2011). Darts, Dice, and Coins: Sampling from a Discrete Distribution](https://www.keithschwarz.com/darts-dice-coins/)
- [Walker, A. J. (1977). An Efficient Method for Generating Discrete Random Variables with General Distributions. ACM TOMS](https://doi.org/10.1145/355744.355749)
