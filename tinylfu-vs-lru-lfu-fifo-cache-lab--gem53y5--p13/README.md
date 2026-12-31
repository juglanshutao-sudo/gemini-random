# W-TinyLFU 缓存准入淘汰 vs LRU、LFU-Aging 与 FIFO 探索实验

- **项目编号**：`tinylfu-vs-lru-lfu-fifo-cache-lab--gem53y5--p13`（P13 / 批次 `20261231-gem-53y5`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论标签**：`有条件成立`

## 项目摘要

在容量 128、8000 次访问三工况 × 12 种子上对比 W-TinyLFU（5% Window LRU + 95% SLRU + 4-bit 4×512 CMS）与 LRU、LFU-Aging 及 FIFO。官方结论：有条件成立（扫描污染 Zipf 47.11% vs LRU 39.38% [t=+98.33] 与平稳 Zipf 65.96% vs 59.23% [t=+57.85] 均显著胜出；但在每 2000 步工作集突变工况下受频次惯性拖累，命中率 56.15% 较 LRU 86.31% 低 30.16 pp [t=-116.10]）。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 3 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 A/B/C 意见：修正文档字符串与代码的三处参数不一致（5%/95% Window/Main、25%/75% Probation/Protected、2000 ops 切换周期），并显式披露 4×512 4-bit CMS 约 1 KB 辅助内存开销。

## 权威参照（≥ 3 项）

- [Einziger, Friedman & Manes (2017) — TinyLFU: A Highly Efficient Cache Admission Policy, ACM TOS](https://doi.org/10.1145/3149371)
- [Cormode & Muthukrishnan (2005) — An Improved Data Stream Summary: The Count-Min Sketch, J. Algorithms](https://doi.org/10.1016/j.jalgor.2003.12.001)
- [Caffeine Cache Design Documentation (W-TinyLFU)](https://github.com/ben-manes/caffeine/wiki/Design)
