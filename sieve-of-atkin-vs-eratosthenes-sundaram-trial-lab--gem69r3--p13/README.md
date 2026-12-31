# P13 · Atkin 筛对比 Eratosthenes / Sundaram / 试除法在 CPython 中的实测边界探索实验

- **项目 ID**：`sieve-of-atkin-vs-eratosthenes-sundaram-trial-lab--gem69r3--p13`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`已否证`

## 简介

探索研发项目（12 轮复测，N∈{50k, 100k, 200k}，df=11 配对 t 检验）：检验理论渐近更优 O(N/loglogN) 的 Atkin 筛是否在惯用 CPython 实现中快于 Eratosthenes 筛。实测 N=200,000（π(N)=17,984）时，切片赋值的 Eratosthenes (2.17ms) 与 Sundaram (2.56ms) 比标量循环 Atkin (23.19ms) 快约 10.7 倍，证伪「理论渐近更优即在解释型语言中更快」假设，官方结论：已否证。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉审计：核验 π(50k)=5,133、π(100k)=9,592、π(200k)=17,984 素数集合完全一致，并确认 CPython 切片向量化与解释器循环常数项差异是 Atkin 慢 10.7× 的核心机制，诚实定论「已否证」无懈可击。
- **V3**：保留经 3 名评审核验通过的实验实现与三联图，明确注明「惯用 CPython 切片 vs 标量循环」适用边界并完成视觉复验。

## 参考资料

- [Atkin, A. O. L. & Bernstein, D. J. (2004) — Prime Sieves Using Binary Quadratic Forms, Math. Comp. 73(246), 1023–1030](https://doi.org/10.1090/S0025-5718-03-01501-1)
- [Crandall, R. & Pomerance, C. (2005) — Prime Numbers: A Computational Perspective (2nd ed.), Springer](https://doi.org/10.1007/0-387-28979-8)
- [Sorenson, J. (1990) — An Introduction to Prime Number Sieves, UW-Madison CS Tech Report #909](https://minds.wisconsin.edu/handle/1793/59277)
