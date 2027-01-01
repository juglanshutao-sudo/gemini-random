# DAG 拓扑排序算法（Kahn FIFO vs 迭代后序 DFS vs Kahn 最小堆）12 种子对照实验

- **批次编号**：`20270102-gem-102z8`（`P11` / `gem102z8`）
- **项目目录**：`kahn-topo-vs-dfs-heap-dag-lab--gem102z8--p11`
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：`V3`（已完成）
- **官方结论标签**：`成立`

## 项目简介

12 种子（n=800 节点，稀疏 p=0.005 / 中等 p=0.020 / 稠密 p=0.060 三种边密度）探索实验：验证纯 Python 下 Kahn FIFO（deque）在三种密度下壁钟耗时均显著快于迭代后序 DFS 与字典序 Kahn 最小堆。实测三种密度均达统计显著（vs DFS: t=−15.38/−15.81/−12.47；vs Heap: t=−15.09/−4.01/−2.53，df=11，|t|>2.201）。官方结论：成立。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 3 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）将 paired_t_test 零方差分支由 ±inf 改为 JSON 安全 null，修正 benchmark_plot.png 中 avg_edges 四舍五入标注并复验全部 12 种子实验，结论保持“成立”。

## 运行与复验方式

```bash
python3 experiment.py
```

## 权威参照（References）

- [Kahn, A. B. (1962): Topological Sorting of Large Networks (Communications of the ACM)](https://doi.org/10.1145/368996.369025)
- [Tarjan, R. E. (1976): Edge-disjoint spanning trees and depth-first search (Acta Informatica)](https://doi.org/10.1007/BF00265224)
- [Cormen, T. H. et al. (2022): Introduction to Algorithms (CLRS 4th ed., Sec. 20.4 Topological Sort)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
