# Brent 指数倍增判圈算法 vs Floyd 龟兔双指针与 HashSet 判圈对照实验

- **项目编号**：`brent-cycle-vs-floyd-hashset-cycle-detect-lab--gem88k3--p11`
- **所属批次**：`20270101-gem-88k3` (`P11`)
- **类别**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

## 项目摘要

12 种子随机 ρ 形函数图判圈对照实验（df=11, t_crit=2.201，100% 精确恢复环长 λ 与起点 μ）：在短尾长环（Brent 11,099.2 vs Floyd 13,083.5 次 f(x) 求值，-15.17%, t=7.679）、均衡型（8,225.5 vs 11,120.7，-26.03%, t=5.008）与长尾短环（11,116.0 vs 16,221.3，-31.47%, t=21.674）全部三种拓扑下，O(1) 空间的 Brent 算法均显著少于 Floyd（HashSet 需 O(μ+λ) 内存，求值 3,502.1/3,089.2/3,510.5）。官方结论：成立。

## 探索实验与官方结论

- **官方结论标签**：`成立`
- **独立评审数**：3 名
- **结果文件**：`results.json`、`benchmark_plot.png`

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：3 名独立评审一致确认 12 种子结果 100% 比特级可复现、scipy 配对 t 检验精确一致、3 子图清晰无遮挡且 O(1) 空间 vs O(μ+λ) 空间权衡分析诚实严谨。

## 权威参考（≥3）

- [Brent, R. P. (1980) — An Improved Monte Carlo Factorization Algorithm, BIT Numerical Mathematics 20(2): 176-184](https://doi.org/10.1007/BF01933190)
- [Knuth, D. E. (1997) — The Art of Computer Programming, Vol. 2: Seminumerical Algorithms (3rd Ed., Section 3.1, Exercise 6)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Nivasch, G. (2004) — Cycle Detection Using a Stack, Information Processing Letters 90(3): 135-140](https://doi.org/10.1016/j.ipl.2004.01.016)
