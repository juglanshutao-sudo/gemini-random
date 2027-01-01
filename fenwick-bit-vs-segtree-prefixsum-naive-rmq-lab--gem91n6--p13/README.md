# 树状数组 (Fenwick BIT) vs 迭代线段树 / 前缀和重建 / 朴素数组动态区间和对比实验

- **项目编号**：`fenwick-bit-vs-segtree-prefixsum-naive-rmq-lab--gem91n6--p13`（批次 `20270101-gem-91n6` · 槽位 `P13`）
- **分类**：`D` — 探索性算法与系统基准实验
- **迭代状态**：`V3` 已完成（独立评审数：`3`）
- **官方实验结论**：`有条件成立`（12 种子配对 t 检验，`df=11, t_crit=2.201`）

## 简介与核心结果

12 种子配对 t 检验（df=11, N=4096, Q=8000）：在均衡读写 (50% 写) 下 Fenwick BIT (4.198 ms) 显著快于迭代线段树 (5.823 ms, t=-3.38)、前缀和重建 (147.662 ms) 与朴素数组 (19.565 ms)；但在 95% 极重写负载下朴素 O(1) 写数组 (2.458 ms) 反超 BIT (3.111 ms)，官方结论：有条件成立。

## 快速运行

- 入口文件：`experiment.py`
- 运行方式：`python3 experiment.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 3 名独立只读子智能体执行代码与实验审查。
- **V3**：根据 3 名独立评审修复 paired_t() 零方差负均值差符号分支并补充 deterministic 字段；在 README 中明确说明本实验测试可逆动态区间和（Range Sum）而非不可逆区间最值（RMQ）。

## 权威参照（References）

- [P. M. Fenwick, A New Data Structure for Cumulative Frequency Tables (Software: Practice and Experience, 1994)](https://onlinelibrary.wiley.com/doi/10.1002/spe.4380240306)
- [CP-Algorithms — Fenwick Tree & Iterative Segment Tree](https://cp-algorithms.com/data_structures/fenwick.html)
- [T. H. Cormen et al., Introduction to Algorithms (CLRS, 4th ed., MIT Press)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
