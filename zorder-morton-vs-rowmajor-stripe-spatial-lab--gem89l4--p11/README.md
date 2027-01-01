# Z-Order (Morton) 空间填充曲线 vs 行优先与一维条带索引范围查询对照实验

- **项目编号**：`zorder-morton-vs-rowmajor-stripe-spatial-lab--gem89l4--p11`（Batch `20270101-gem-89l4` / 槽位 `P11`）
- **类别**：D — 探索研发与对照基准实验室
- **当前阶段**：`V3`（已完成，独立评审：3 名）
- **入口文件**：`experiment.py`

## 概述
12 种子 2D 空间范围查询对照实验（N=6,000 点，100% 召回一致性校验，df=11, t_crit=2.201）：在 96×96 正方形查询下，Z-Order 平均扫描 144.04 候选点，较 Row-Major（568.58）减少 74.67%（t=272.22）、较 1D X-Stripe（751.51）减少 80.83%（t=378.65）；但在 512×32 水平长条查询（16:1 纵横比）下，Z-Order 扫描 309.89 候选点反劣于按 Y 排序的 Row-Major（193.6，变化 -60.07%，t=-33.19）。官方结论：有条件成立。

## 探索研发结论与图表
- **官方结论标签**：`有条件成立`
- **实验方法**：12 独立随机种子（`101..112`），双侧配对 t 检验（`df=11, t_crit=2.201`），完整原始聚合数据见 `results.json`。
- **对比图表**：见同目录 `benchmark_plot.png`（已通过视觉核验，无文字重叠或截断）。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见，将未使用的 max_splits 参数替换为实际生效的 max_depth=4，并在 results.json 持久化墙钟耗时与 square X-Stripe 配对 t 检验，重跑 12 种子实验并视觉复验图表无重叠。

## 参考资料
- [Morton, G. M. (1966) — A Computer Oriented Geodetic Data Base and a New Technique in File Sequencing (IBM Technical Report)](https://dominoweb.draco.res.ibm.com/reports/Morton1966.pdf)
- [Orenstein, J. A. & Merrett, T. H. (1984) — A Class of Data Structures for Associative Searching, ACM PODS 1984: 181-190](https://doi.org/10.1145/588011.588037)
- [Samet, H. (2006) — Foundations of Multidimensional and Metric Data Structures (Morgan Kaufmann)](https://www.cs.umd.edu/~hjs/)
