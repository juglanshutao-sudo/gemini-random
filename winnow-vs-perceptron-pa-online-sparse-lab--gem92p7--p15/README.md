# Balanced Winnow vs Perceptron / PA-I / Logistic SGD 稀疏与稠密在线学习对比实验

- **项目编号**：`winnow-vs-perceptron-pa-online-sparse-lab--gem92p7--p15`
- **批次号**：`20270101-gem-92p7`（槽位 `P15`）
- **分类**：D — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3

## 项目概述与实测结果

12 种子配对 t 检验（df=11, d=256, T=1200）：在稀疏目标 (k=8) 上乘法更新的 Balanced Winnow 累计错误 68.6 次，显著低于 Perceptron (175.2, t=-24.19) 与 PA-I (101.8, t=-16.03)；但在稠密目标 (k=128) 上趋势完全反转，Winnow (319.8) 显著劣于 Perceptron (265.1, t=+5.98) 与 PA-I (213.1, t=+11.42)；官方结论：有条件成立。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **独立评审数量**：3 名独立子智能体评审
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 3 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：3 名独立子智能体评审全部一次性 PASS（3/3 PASS）；稀疏优势与稠密反转均在双子图与配对 t 检验中清晰呈现。

## 真实权威参照

- [N. Littlestone, Learning Quickly When Irrelevant Attributes Abound: A New Linear-Threshold Algorithm (MLJ, 1988)](https://link.springer.com/article/10.1007/BF00116827)
- [K. Crammer et al., Online Passive-Aggressive Algorithms (JMLR, 2006)](https://jmlr.org/papers/v7/crammer06a.html)
- [S. Shalev-Shwartz, Online Learning and Online Convex Optimization (FnT ML, 2012)](https://www.nowpublishers.com/article/Details/MAL-018)
