# P² (Jain-Chlamtac) vs 水塘抽样/GK/精确排序流式分位数探索评测

- **项目编号**：`psquare-vs-reservoir-gk-exact-quantile-lab--gem82e7--p11`
- **所属批次**：`20270101-gem-82e7`（槽位 `P11`，类别 `D`）
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审人数**：3
- **官方结论**：`成立`

## 简介

12 种子可复现流式 p=0.95 分位数（N=12,000）多基线对照实验，官方结论「成立」：P² 仅用 5 个标量（O(1) 空间）在平稳对数正态流上平均相对误差 0.47%（优于 Reservoir512 的 4.78% 与 GK_0.005 的 1.41%），在流中段分布突变工况下亦维持 1.28%（≤2% 阈值），而 GK_0.005 以约 152.5~234.4 个元组将最大秩误差严格控制在 0.00442 ≤ ε=0.005。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：三名独立评审（Reviewer-A/B/C）检出 GKQuantile.query() 秩边界条件偏差与 PSquareQuantile 初始化前 state_items() 硬编码 5 → V3 已按 Greenwald-Khanna 规范修正 query()（r+d > target+margin 返回前驱）并动态返回初始化状态数，实测全部 24 组数据流最大秩误差 0.00442 ≤ 0.005，图表视觉复检清晰无重叠。

## 参考资料

- [Jain & Chlamtac (1985) — The P² Algorithm for Dynamic Calculation of Quantiles and Histograms Without Storing Observations (CACM)](https://dl.acm.org/doi/10.1145/4372.4378)
- [Greenwald & Khanna (2001) — Space-Efficient Online Computation of Quantile Summaries (SIGMOD)](https://dl.acm.org/doi/10.1145/375663.375670)
- [Vitter (1985) — Random Sampling with a Reservoir (ACM TOMS)](https://dl.acm.org/doi/10.1145/3147.3165)
