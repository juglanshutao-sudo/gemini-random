# Timsort 自然有序段自适应排序 vs Mergesort、Quicksort 与 Heapsort 探索实验

- **批次 / 槽位**：`20261231-gem-51w3` / `P11`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`部分成立`
- **入口文件**：`experiment.py`

## 简介
在 n=4096 三工况 × 12 种子（5101..5112）上对比 Timsort（自然段+二分插入+栈合并，无 Galloping）、Mergesort、3-way Quicksort 与 Heapsort 的精确比较次数。官方结论：部分成立（R1 结构化有序段 Timsort 21.0k 较 Mergesort 32.3k 降 35.1%；R2 随机排列持平 43.8k vs 44.0k；R3 5% 随机交换打碎长有序段使 Timsort 40.6k 反略高于 Mergesort 39.6k）。

## V3 独立评审修复与复验
三名独立评审一致核验排序断言与统计检验无误，明确记录 R3 随机交换打碎自然段及未启用 Galloping 模式导致的反转机制。

## 权威参照
- [Peters (2002) — CPython listsort.txt (Timsort Design Specification)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [Auger, Jugé, Nicaud & Pivoteau (2018) — On the Worst-Case Complexity of TimSort, ESA](https://doi.org/10.4230/LIPIcs.ESA.2018.4)
- [Knuth — The Art of Computer Programming, Vol. 3: Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
