# Rendezvous (HRW) 哈希 vs 一致性哈希环 vs 取模哈希负载均衡与扰动对比实验

- **项目编号**：`rendezvous-hrw-vs-consistent-ring-modulo-hash-lab--gem92p7--p11`
- **批次号**：`20270101-gem-92p7`（槽位 `P11`）
- **分类**：D — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3

## 项目概述与实测结果

12 种子配对 t 检验（df=11, t_crit=2.201, 4,000 keys, 16→15 节点失效率）：Rendezvous (HRW) 负载均衡变异系数 CV=0.064 显著优于一致性哈希环 v=16 (0.167, t=-20.56) 与 v=128 (0.134, t=-10.18)，节点失效重映射率 6.3% 贴近理论最优 6.25%（远低于取模哈希 93.6%, t=-502.49），同时显式量化其 O(N) 计算开销（42.6 ms vs Ring128 3.2 ms, t=+10.20）；官方结论：成立。

## 探索实验官方结论

- **官方结论标签**：`成立`
- **独立评审数量**：3 名独立子智能体评审
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 3 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：3 名独立子智能体评审全部一次性 PASS（3/3 PASS）；图表视觉核验无重叠与裁切，12 种子统计结论严格成立。

## 真实权威参照

- [D. G. Thaler & C. V. Ravishankar, Using Name-Based Mappings to Increase Hit Rates (IEEE/ACM Trans. Networking, 1998)](https://ieeexplore.ieee.org/document/663936)
- [D. Karger et al., Consistent Hashing and Random Trees (STOC 1997)](https://dl.acm.org/doi/10.1145/258533.258660)
- [J. Lamping & E. Veach, A Fast, Minimal Memory, Consistent Hash Algorithm (arXiv:1406.2294)](https://arxiv.org/abs/1406.2294)
