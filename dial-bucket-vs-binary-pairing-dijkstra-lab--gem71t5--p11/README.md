# P11 · Dial 桶队列 vs 二叉堆 / 配对堆 / 无序数组 Dijkstra 探索实验

- **项目 ID**：`dial-bucket-vs-binary-pairing-dijkstra-lab--gem71t5--p11`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`有条件成立`

## 项目简介

探索研发项目（12 种子，df=11 配对 t 检验）：检验小整数边权下 Dial 循环桶队列能否显著降低 Dijkstra 优先队列操作数，并在大边权稀疏图上因空桶扫描发生退化。实测 R1/R2 小边权（W∈[1,15]）Dial 仅需 1664.42 / 1342.75 次操作（显著优于二叉堆 t=-143.85/-77.79 与配对堆 t=-97.33/-81.29）；但 R3 大边权（W∈[1,20000]）飙升至 38276.33 次，显著劣于二叉堆（14433.58, t=+23.03）与配对堆（10418.75, t=+26.72）。官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：3 名独立评审员（A/B/C）全票通过实验复现与图表视觉检查（0 统计误差），建议移除未使用的 import heapq 并在 r3_degrades 判定中同时校验配对堆退化条件。
- **V3**：移除冗余 import heapq 并将 r3_degrades 扩展为同时校验 BinaryHeap 与 PairingHeap；重跑 12 种子复验结果完全一致，官方结论保持「有条件成立」。

## 权威参照

- [Dial, R. B. (1969) — Algorithm 360: Shortest-Path Forest with Topological Ordering, CACM 12(11), 632–633](https://doi.org/10.1145/363269.363610)
- [Fredman, M. L. et al. (1986) — The Pairing Heap: A New Form of Self-Adjusting Heap, Algorithmica 1, 111–129](https://doi.org/10.1007/BF01840439)
- [Ahuja, R. K., Magnanti, T. L., & Orlin, J. B. (1993) — Network Flows: Theory, Algorithms, and Applications, Prentice Hall](https://doi.org/10.1007/978-1-4419-7997-1)
