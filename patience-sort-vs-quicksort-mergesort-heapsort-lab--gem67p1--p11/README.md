# Patience Sorting 耐心排序 vs Quicksort / Mergesort / Heapsort 12 种子探索实验

- **项目编号**：`patience-sort-vs-quicksort-mergesort-heapsort-lab--gem67p1--p11`（20261231-gem-67p1 / P11）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

**官方实验结论**：`有条件成立`

## 项目简介

在 12 组独立随机种子（6701..6712，N=4,000）的 3 类输入分布上对比 Patience Sorting（二分找堆顶+k 路最小堆归并）与三路 Quicksort、自顶向下 Mergesort 及 Heapsort 的键比较次数。实测仅在 nearly_descending（少牌堆）以 18,454.5 显著优于全部基线（t<=-13.166）；在 uniform_random（64,457.2）与 nearly_ascending（117,188.5）落后。官方结论：有条件成立。

## 实测验证指标

- `nearly_descending`: Patience `18,454.5` vs Mergesort `24,467.0` (`t=-42.656`) / Quicksort `37,283.8` / Heapsort `80,095.8`
- `uniform_random`: Patience `64,457.2` vs Mergesort `42,824.6` / Quicksort `55,508.7` / Heapsort `83,417.2`
- `nearly_ascending`: Patience `117,188.5` vs Mergesort `24,036.8` / Quicksort `37,264.8` / Heapsort `86,574.2`
- **官方结论**：`有条件成立`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉评审：均评 PASS_WITH_MINOR，独立复现全部 12 种子比较次数与 t 检验完全一致、图表清晰无遮挡；指出顶部存在未使用的 import heapq 与 class Counter 死代码。
- **V3**：清理未使用的 import heapq 与 class Counter，重跑 12 种子实验复验数值与图表 100% 稳定，结论保持「有条件成立」。

## 权威参考资料

- [Mallows, C. L. (1962) — Patience Sorting, Bulletin of the Institute of Mathematics and Its Applications](https://en.wikipedia.org/wiki/Patience_sorting)
- [Aldous, D. & Diaconis, P. (1999) — Longest Increasing Subsequences: From Patience Sorting to the Baik-Deift-Johansson Theorem, Bull. AMS 36(4), 413–432](https://doi.org/10.1090/S0273-0979-99-00796-X)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
