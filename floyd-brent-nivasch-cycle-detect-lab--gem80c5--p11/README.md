# Floyd / Brent / Nivasch / Hash-Set 迭代函数判圈算法多负载探索评测

- **项目编号**：`floyd-brent-nivasch-cycle-detect-lab--gem80c5--p11`（批次 `20270101-gem-80c5` / 槽位 `P11`）
- **类别**：Category D | **探索项目**：是 | **真实需求证据**：否 | **独立评审数**：3
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 项目简介
12 种子×25 试验可复现判圈对照实验，官方结论「成立」：在长尾短圈（Floyd 5581.2 vs Brent 3955.8 vs Nivasch 3390.2, t(B-F)=-107.96）、短尾长圈（4473.8 vs 3971.7 vs 2847.3, t(B-F)=-34.76）及SplitMix64 随机映射生日图（2314.7 vs 1783.2 vs 1583.5, t(B-F)=-19.17）中全部显著成立且 100% 精确恢复 (μ, λ)。

## 可证伪假设与失败判据
- **研究假设**：假设 H1–H3：在长尾短圈、短尾长圈及 64-bit SplitMix64 随机映射生日图（M=200,000）三类负载（12 种子×25 试验）上，Brent 算法在 f(x) 求值次数上显著少于 Floyd，Nivasch O(log n) 栈算法在保持次线性空间的同时进一步显著少于 Brent，且全部算法精确恢复真实 (μ, λ)。
- **失败判据**：若任一负载下 12 种子配对 t 检验（df=11, t_crit=2.201）未达到 Brent < Floyd 或 Nivasch < Brent 显著差异，或存在任意 (μ, λ) 恢复误差，则假设降级为部分成立或已否证。
- **官方结论**：**成立**

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 3 名评审员）。
- **V3**：三名独立评审（Reviewer-A/B/C）指出二次多项式映射退化为全周期置换的问题 → V3 已替换为 64-bit SplitMix64 混合哈希随机映射并修正 (μ+λ) 文档说明，重跑验证三负载全部显著成立（verdict=成立），图表视觉复检无重叠。

## 权威参照（≥ 3 项）
- [Brent (1980) — An Improved Monte Carlo Factorization Algorithm (BIT Numerical Mathematics)](https://maths-people.anu.edu.au/~brent/pd/rpb051i.pdf)
- [Nivasch (2004) — Cycle Detection Using a Stack (Information Processing Letters)](https://www.sciencedirect.com/science/article/abs/pii/S0020019004000377)
- [Flajolet & Odlyzko (1990) — Random Mapping Statistics (EUROCRYPT)](https://algo.inria.fr/flajolet/Publications/FlOd90.pdf)
