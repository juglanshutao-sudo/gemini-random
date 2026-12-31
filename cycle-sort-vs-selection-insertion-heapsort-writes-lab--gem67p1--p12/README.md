# Cycle Sort 圈排序 vs Selection / Insertion / Heapsort 最小写操作 12 种子探索实验

- **项目编号**：`cycle-sort-vs-selection-insertion-heapsort-writes-lab--gem67p1--p12`（20261231-gem-67p1 / P12）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

**官方实验结论**：`成立`

## 项目简介

在 12 组独立随机种子（6721..6732，N=600）的 unique_random、high_duplicate 与 nearly_sorted 分布上对比 Cycle Sort 与 Selection / Insertion / Heapsort 的数组写入次数（模拟 EEPROM/Flash 写磨损场景）。Cycle Sort 在全部三类分布写入次数均显著最低（599.2 / 556.8 / 57.1，t<=-6.167），同时透明披露其 O(N²) 比较代价（532,855.3 vs Heapsort 9,257.5）。官方结论：成立。

## 实测验证指标

- `unique_random` 写入：CycleSort `599.2` vs Selection `1,185.7` / Insertion `91,670.8` / Heapsort `10,055.3`
- `high_duplicate` 写入：CycleSort `556.8` vs Selection `1,110.2` / Insertion `84,368.2` / Heapsort `9,511.7`
- `nearly_sorted` 写入：CycleSort `57.1` vs Selection `59.8` / Insertion `10,721.6` / Heapsort `10,734.8`（全 `t <= -6.167`）
- 代价披露：CycleSort 平均比较 `532,855.3` 次 vs Heapsort `9,257.5` 次
- **官方结论**：`成立`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉评审一致评 PASS：全量复现 12 种子写入次数与配对 t 检验，确认结果稳健、对 O(N²) 比较代价披露诚实、图表排版清晰无重叠。
- **V3**：保持核心实现零缺陷并通过终轮回归检查，结论保持「成立」。

## 权威参考资料

- [Haddon, B. K. (1990) — Cycle-Sort: A Linear Sorting Method, The Computer Journal 33(4), 365–367](https://doi.org/10.1093/comjnl/33.4.365)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Wikipedia — Cycle Sort (Theoretical Minimum Writes)](https://en.wikipedia.org/wiki/Cycle_sort)
