# PageRank Gauss-Seidel vs SOR / Aitken Δ² / Power 迭代收敛探索评测

- **项目编号**：`pagerank-gauss-seidel-vs-power-aitken-lab--gem80c5--p15`（批次 `20270101-gem-80c5` / 槽位 `P15`）
- **类别**：Category D | **探索项目**：是 | **真实需求证据**：否 | **独立评审数**：3
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 项目简介
12 种子可复现 PageRank 求解器收敛对照实验，诚实结论「部分成立」：Gauss-Seidel 在全部三类拓扑上均显著快于 Power 迭代（无标度 α=0.85：15.25 vs 24.17, t=-34.31；α=0.95：17.50 vs 28.17；近二分图：12.00 vs 64.25），但 Aitken Δ²（40.58 次）与 SOR(ω=1.15)（23.83 次）在严格 L1 收敛判据下未能加速（H2 未成立，H3 退化成立）。

## 可证伪假设与失败判据
- **研究假设**：假设 H1–H3：在 N=400 节点的无标度网页图（α=0.85/0.95）与近二分循环图（α=0.85）三类负载（12 种子，L1<1e-8）中，Gauss-Seidel 显著少于标准幂迭代；高阻尼 α=0.95 下 Aitken Δ² 亦显著加速幂迭代；但在近二分复/负次主特征值图上 SOR(ω=1.15) 退化慢于 Gauss-Seidel。
- **失败判据**：若任一子假设（H1: GS<Power, H2: 高阻尼下 Aitken<Power, H3: 近二分图下 SOR>GS）在 12 种子配对 t 检验（df=11, t_crit=2.201）下不显著成立，则整体判定降级为部分成立或已否证。
- **官方结论**：**部分成立**

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 3 名评审员）。
- **V3**：三名独立评审（Reviewer-A/B/C）指出 SOR 归一化后 diff 停机判据误差、冗余变量 ok=True 及注释误差 → V3 已统一使用归一化后 prev_x 重算 L1 残差并清理冗余代码，重跑诚实保持「部分成立」（H1=True, H2=False, H3=True），图表视觉复检无重叠。

## 权威参照（≥ 3 项）
- [Arasu, Novak, Tomkins, Tomlin (2002) — PageRank Computation and the Structure of the Web (WWW)](https://nlp.stanford.edu/IR-book/html/htmledition/pagerank-1.html)
- [Kamvar, Haveliwala, Manning, Golub (2003) — Extrapolation Methods for Accelerating PageRank Computations (WWW)](https://ilpubs.stanford.edu:8090/581/)
- [Langville & Meyer (2006) — Google's PageRank and Beyond (Princeton University Press)](https://press.princeton.edu/books/paperback/9780691152660/googles-pagerank-and-beyond)
