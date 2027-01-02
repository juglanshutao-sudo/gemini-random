# Dial 桶队列 Dijkstra vs 二叉堆 Dijkstra、SPFA 与 Bellman-Ford 最短路基准实验

- **项目 ID**: `dial-bucket-queue-vs-binary-heap-dijkstra-spfa-lab--gem114m1--p13`
- **所属批次**: `20270102-gem-114m1`（槽位 `P13`）
- **分类**: D. 探索研发与对照基准实验室
- **当前状态**: 已完成（`V3`，独立评审 3 份）

## 简介与核心验证

12 种子有向稀疏图最短路实验（N=2,000, avg_deg=8, 100% 最短距离一致性断言，df=11, t_crit=2.201）：在小整数边权 W=10 下，Dial 桶队列（1.70 ms）显著快于二叉堆 Dijkstra（3.71 ms，t=3.56）、SPFA（2.05 ms，t=4.45）与 Bellman-Ford（7.72 ms）；但在大边权 W=5,000 下，Dial（4.19 ms）相对二叉堆（4.46 ms，t=0.59）的加速优势不再显著。官方结论：部分成立。

## 探索实验与官方结论

- **官方结论标签**：`部分成立`
- **实验协议**：12 组固定随机种子、多基线对照、双侧配对 $t$ 检验（$\text{df}=11, t_{\text{crit}}=2.201$）、3 次中位数防抖计时与结果持久化至 `results.json`。
- **独立评审**：3 名独立只读子智能体评审完成代码、方法学与图表视觉复验。

![Benchmark Plot](benchmark_plot.png)

## 运行与验证

```bash
python3 experiment.py
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 3 名独立只读子智能体评审。
- **V3**: 依据 3 名独立评审的关键科研诚信意见：彻底修复原结论判定逻辑漏洞（严禁在 W=5000 无显著优势时输出「成立」）、修复对数轴 Panel B 误差棒下界截断、补充 SPFA 配对 t 检验并扩展 Panel C 至 12 种子，重跑并视觉复验通过，诚实改判官方结论为「部分成立」。

## 权威参照

- [Dial, R. B. (1969) — Algorithm 360: Shortest-Path Forest with Topological Ordering, Communications of the ACM 12(11): 632–633](https://doi.org/10.1145/363269.363610)
- [Ahuja, R. K., Mehlhorn, K., Orlin, J. & Tarjan, R. E. (1990) — Faster Algorithms for the Shortest Path Problem, JACM 37(2): 213–223](https://doi.org/10.1145/77600.77615)
- [Cormen, T. H. et al. — Introduction to Algorithms (CLRS, 4th ed., Single-Source Shortest Paths)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
