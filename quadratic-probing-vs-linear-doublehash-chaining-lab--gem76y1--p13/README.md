# 哈希冲突消解：Quadratic Probing vs Linear / Double Hashing / Chaining 探索实验

- **批次与槽位**：`20270101-gem-76y1` / `P13`
- **类别**：E（探索研发与统计基准实验）
- **状态**：已完成（V0–V3）
- **独立评审数**：3
- **官方实验结论**：`成立`

## 项目概述

12 种子可复现实验（M=4096，α∈{0.50,0.75,0.90}，50% 命中/50% 未命中）量化比较三角步长二次探测、线性探测、双重哈希与拉链法的探测次数。高负载 α=0.90 时二次探测较线性探测降低 71.0% 查询探测（7.25 vs 25.02, t=12.59, df=11），双重哈希进一步降至 6.27（t=7.66），拉链法仅 1.38，全部假设与统计显著性门槛满足，判为「成立」。

## 验证与复验结果

V3 清理代码并持久化 per-seed 原始数据后重新运行 12 种子实验，结果与视觉检查图表完全一致（7.25 vs 25.02, -71.0%, t=12.59）。

## V3 独立评审修复记录

响应独立评审建议：移除 eval_chaining 中无操作分支（+= 0），并在 results.json 中保存每颗种子的 per_seed_lookup_probes 原始数组，复跑并视觉复查图表通过。

## 权威参照（≥3）

- [Knuth, D. E. (1998) The Art of Computer Programming, Vol. 3: Sorting and Searching (Section 6.4 Hashing)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Cormen, T. H. et al. (2022) Introduction to Algorithms (4th Ed.), Chapter 11: Hash Tables](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Google Abseil Swiss Tables Design Notes (Open Addressing)](https://abseil.io/about/design/swisstables)
