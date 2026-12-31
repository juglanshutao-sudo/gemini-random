# Welford 在线方差 vs Naive/Shifted/Two-Pass 灾难性相消 12 种子探索实验

- **项目编号**：`welford-vs-naive-shifted-twopass-var-lab--gem62h5--p12`（批次 `20261231-gem-62h5` · 槽位 `P12`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是 ｜ **真实需求证据**：否 ｜ **独立评审数**：3
- **官方结论**：`有条件成立`

## 项目摘要

在 12 种子高偏置流（mean=1e8, σ=1, n=8000）上检验 Welford 单遍算法对抗 Naive 教科书公式、Shifted 单遍与 Two-Pass 的数值稳定性与耗时。Welford 相对误差 2.23e-09（log10=-9.01, 0/12 负方差, 0.45ms）远胜 Naive（41.89, log10=1.52, 6/12 负方差, 误差大 1.88e+10 倍, t=45.1266）；但 Shifted（6.22e-15, 0.27ms, t(W-S ms)=17.2010）与 Two-Pass（5.45e-14, 0.46ms）精度更高。官方结论：有条件成立。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）一致评定 PASS：评审员 C 逐比特复现全部 12 种子 log10 误差、负方差计数及配对 t 检验，视觉检查图表清晰可读，确认“有条件成立”结论客观严谨。
- **V3**：归档完整元数据与文档并通过 0 错误合规校验。

## 权威参照

- [Welford, B. P. (1962) — Note on a Method for Calculating Corrected Sums of Squares and Products, Technometrics 4(3):419–420](https://www.tandfonline.com/doi/abs/10.1080/00401706.1962.10490022)
- [Chan, T. F., Golub, G. H., & LeVeque, R. J. (1983) — Algorithms for Computing the Sample Variance: Analysis and Recommendations, The American Statistician 37(3):242–247](https://www.tandfonline.com/doi/abs/10.1080/00031305.1983.10483115)
- [Knuth, D. E. (1997) — The Art of Computer Programming, Vol. 2: Seminumerical Algorithms (Sec. 4.2.2)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
