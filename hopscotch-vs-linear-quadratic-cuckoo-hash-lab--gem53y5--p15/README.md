# Hopscotch 邻域哈希 vs 线性探测、二次探测与 2-Choice Cuckoo 探索实验

- **项目编号**：`hopscotch-vs-linear-quadratic-cuckoo-hash-lab--gem53y5--p15`（P15 / 批次 `20261231-gem-53y5`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论标签**：`成立`

## 项目摘要

在容量 2048 三负载工况（α=0.45/0.85/0.90）× 12 种子上对比 Hopscotch-32 与线性探测、三角数二次探测及 2-Choice Cuckoo。官方结论：成立（计入桶位图读取探测后，Hopscotch-32 平均探测 1.116/1.302/1.357 全面显著优于线性 1.665/12.768/22.466 与二次 1.551/4.557/6.396 [|t|>=9.88]，且在 α=0.90 维持 100% 插入而 Cuckoo-2 跌至 88.41%，代价为每槽 32-bit hop 位图元数据）。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 3 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 A/B/C 意见：修正 Hopscotch lookup_probes 计费口径（统一计入 home 桶读取 1 次探测及非零偏移槽探测）、在 results.json 显式记录 32-bit/slot 位图开销并对齐 α=0.90 文档说明，重跑 12 种子并视觉复验图表。

## 权威参照（≥ 3 项）

- [Herlihy, Shavit & Tzafrir (2008) — Hopscotch Hashing, DISC 2008](https://doi.org/10.1007/978-3-540-87779-0_24)
- [Pagh & Rodler (2004) — Cuckoo Hashing, Journal of Algorithms 51(2)](https://doi.org/10.1016/j.jalgor.2003.12.002)
- [Knuth — The Art of Computer Programming, Vol. 3 §6.4 Open Addressing](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
