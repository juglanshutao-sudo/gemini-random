# Frequent Directions 流式矩阵素描 vs 高斯随机投影 / 行采样 / 精确 SVD 12 种子对照实验

- **项目编号**：`frequent-directions-vs-random-proj-colsample-exact-svd-lab--gem96t2--p15`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P15`)
- **类别**：`D` — 探索性统计与流式矩阵算法对照实验
- **入口文件**：`experiment.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`3` 名
- **官方实验结论**：`成立`

## 项目概述

12 种子幂律谱矩阵（600×48, 输出预算 ℓ=16）流式协方差素描实验：V3 严格采用 Liberty (2013) 标准阈值 δ=σ_(ℓ+1)²，Frequent Directions 归一化谱误差 0.021435±0.000148 较 Gaussian-RP（0.213198, t=10.1267）降低 90.0%，显著逼近 Exact-SVD 下界（0.011204）；同时如实披露其 2ℓ=32 工作缓冲及小矩阵周期 SVD 耗时（5.43ms）。官方结论：成立。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应 3 名独立评审（A/B/C）：将截断阈值由 s[ell-1]^2 修正为 Liberty (2013) 原始论文标准 s[ell]^2，加入 BLAS 预热与 time_ms_sd 误差棒，并明文披露 2ℓ 峰值内存及小矩阵场景与 Exact-SVD 的耗时权衡，12 种子复验及图表视觉检查通过。

## 实验基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [E. Liberty (2013), Simple and Deterministic Matrix Sketching (KDD 2013)](https://dl.acm.org/doi/10.1145/2487575.2487623)
- [M. Ghashami, E. Liberty, J. M. Phillips & D. P. Woodruff (2016), Frequent Directions: Simple and Deterministic Matrix Sketching (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/15M1009718)
- [D. P. Woodruff (2014), Sketching as a Tool for Numerical Linear Algebra (Foundations and Trends in TCS)](https://www.nowpublishers.com/article/Details/TCS-060)
