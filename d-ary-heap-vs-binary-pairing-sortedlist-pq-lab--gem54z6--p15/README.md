# 4-ary 堆 (d=4) vs 二叉堆、配对堆与有序列表优先队列探索实验

- **项目编号**：`d-ary-heap-vs-binary-pairing-sortedlist-pq-lab--gem54z6--p15`
- **所属批次**：`20261231-gem-54z6`（槽位 `P15`）
- **分类**：D · 探索研发与多基线统计基准实验
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`3`
- **入口文件**：`experiment.py`

## 项目简介

在 Dijkstra 密集 decrease-key、80% 插入/20% 弹出混合流与全量 extract-min 排空 3 类负载 × 12 种子上验证弹出序列 100% 一致并对比键比较次数。官方结论：有条件成立（4-ary 堆凭借减半上浮高度在 Dijkstra 7,346.6 vs 7,565.5 [t=-21.28] 及 80/20 插入流 16,536.4 vs 18,879.8 [t=-83.26] 显著胜出二叉堆，但在全量排空负载上因每层下滤比较 4 个子节点以 28,284.2 显著劣于二叉堆 27,698.4 [t=+33.43]；同期 Pairing Heap 在三类负载键比较均更低）。

## 官方探索结论

- **结论标签**：`有条件成立`
- **多基线与图表**：见同目录 `results.json` 与 `benchmark_plot.png`。

## 验证与复测结果

- 12 种子 df=11：Dijkstra t(d4-bin)=-21.2837 (sig=True); 80/20 Insert t(d4-bin)=-83.2617 (sig=True); Drain t(d4-bin)=+33.4279 (sig=True)。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 3 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 A/B/C 意见：移除未使用的 bisect 导入与冗余变量 drain_start，对齐 run_drain_workload 注释为总比较次数（insert+drain），在文档中显式注明 SortedListPQ 的 O(n) 移位/索引扫描未计入键比较数，复跑 12 种子验证数值完全一致。

## 权威参照

- [Johnson, D. B. (1975) — Priority Queues with Update and Finding Minimum Spanning Trees (d-ary Heaps), IPL 4(3)](https://doi.org/10.1016/0020-0190(75)90001-0)
- [Fredman, M. L. et al. (1986) — The Pairing Heap: A New Form of Self-Adjusting Heap, Algorithmica 1(1)](https://doi.org/10.1007/BF01840439)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th Ed.), MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
