# 数值求积算法对比实验室：梯形 vs 辛普森 vs 龙贝格 vs 高斯-勒让德（N=17 同预算）

- **项目 ID**：`quadrature-trapezoid-simpson-romberg-gauss-lab--gem26a3--p11`
- **所属批次**：`20261230-gem-26a3`（槽位 `P11`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **状态**：`已完成 (V3)`
- **独立评审人数**：`3`
- **主入口**：`experiment.py`
- **官方探索结论**：`部分成立`


## 简介

在严格相同 N_eval=17 函数求值预算下，跨 12 随机种子对比复合梯形、复合辛普森、5 级龙贝格与 17 点高斯-勒让德求积在解析光滑峰与 |x-c|^1.5 尖点函数上的绝对误差；光滑函数上 Gauss-17 精度领先 Simpson 689.65×、领先 Romberg 1588.03×，但在非光滑尖点上 H3 证伪（比值 0.83× < 10×），诚实给出「部分成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)

## V2 独立评审与 V3 修复复验

3 名独立评审一致 PASS：N_eval=17 严格同预算、解析真值精确（<1e-12）、12 种子结果可完全复现，H1=True/H2=True/H3=False 对应「部分成立」结论客观严谨。

## 权威参考资料

- [Trefethen, L. N. (2008). Is Gauss Quadrature Better than Clenshaw-Curtis? SIAM Review](https://doi.org/10.1137/060659831)
- [Gaussian quadrature — Wikipedia](https://en.wikipedia.org/wiki/Gaussian_quadrature)
- [Romberg's method — NIST DLMF / Numerical Recipes](https://en.wikipedia.org/wiki/Romberg%27s_method)
