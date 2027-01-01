# Brent vs Floyd vs Gosper 与 HashSet 函数图判环算法求值次数与空间对照实验

- **项目编号**：`brent-vs-floyd-gosper-cycle-detect-lab--gem93q8--p15`（批次 `20270101-gem-93q8` / 槽位 `P15`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体评审
- **官方实验结论**：`有条件成立`
- **状态**：已完成（V3 复验通过）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，全部精确恢复 μ 与 λ）：O(1) 空间的 Brent 在三类 ρ 图均显著少于 Floyd（R1 降 30.8%、R2 降 27.9%、R3 降 7.8%，长环场景低于 20% 目标），而 O(log n) 空间的 Gosper（仅 10–12 槽）在三类场景均实现 27.9%–39.4% 降幅（R3 降 28.5%）；官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 3 名独立子智能体逐行代码与实验评审。
- **V3**：响应 3 名独立评审（A/B/C）：完整补齐 Gosper 算法（HAKMEM Item 132, O(log n) 幂次表）作为第 4 基线使源码与目录名严格一致，并优化 Panel 3 纵轴范围 (1–15000)、水平图例与柱顶数值标注。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [R. P. Brent, An Improved Monte Carlo Factorization Algorithm (BIT Numerical Mathematics, 1980)](https://link.springer.com/article/10.1007/BF01933190)
- [M. Beeler, R. W. Gosper, R. Schroeppel, HAKMEM Item 132 (MIT AI Memo 239, 1972)](https://dspace.mit.edu/handle/1721.1/6086)
- [D. E. Knuth, The Art of Computer Programming Vol. 2, Section 3.1 Exercise 6 (Floyd's Cycle Finding)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
