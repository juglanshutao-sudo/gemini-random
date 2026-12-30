# 数值求积精度（Gauss-Legendre/Clenshaw-Curtis/Simpson/Trapezoid）12 种子对照实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P11`
- **类别**：D（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审**：3 人次（已完成 V0—V3 闭环）

## 项目摘要

在 12 种子随机光滑解析函数与 C0 折点函数 |x−c| 上对比 N=16 评估预算的 4 种求积法。光滑函数上 Gauss-Legendre 均值 log10(|err|) 达 -15.40，显著优于 Clenshaw-Curtis（-10.75, t=28.38）、复合 Simpson（N=15, -4.41, t=45.48）与复合梯形（-2.18, t=87.12）；在 C0 折点函数上谱精度完全坍塌（-2.59 vs -2.64/-2.74/-2.57，全不显著）。官方结论：成立。

## 官方结论

**成立**

![Benchmark Plot](./benchmark_plot.png)

## V3 评审修复与复验

3 名独立评审确认解析原函数真值、Clenshaw-Curtis 权重与 6 项配对 t 检验精确至机器精度；V3 按评审建议将 kink_collapsed 判据收紧为 not any(...) 并优化图表标签排布避免遮挡。

## 权威参照

- [Trefethen, L. N. (2008) — Is Gauss Quadrature Better than Clenshaw-Curtis?, SIAM Review 50(1)](https://epubs.siam.org/doi/10.1137/060659831)
- [Davis, P. J. & Rabinowitz, P. (1984) — Methods of Numerical Integration](https://www.sciencedirect.com/book/9780122063602/methods-of-numerical-integration)
- [NumPy Documentation — numpy.polynomial.legendre.leggauss](https://numpy.org/doc/stable/reference/generated/numpy.polynomial.legendre.leggauss.html)
