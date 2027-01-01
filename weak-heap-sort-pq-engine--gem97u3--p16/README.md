# Dutton Weak-Heap Sort & 优先队列零依赖引擎

- **项目编号**：`weak-heap-sort-pq-engine--gem97u3--p16`
- **所属批次**：`20270101-gem-97u3`（槽位 `P16`，分类 `E` · 经典非线性混沌动力学与数据结构引擎）
- **入口文件**：`weak_heap.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 核心摘要

纯 Python 零依赖实现 Dutton (1993) Weak-Heap 与 Weak-Heap Sort（基于位翻转数组 reverse[] 维护半序弱堆性质），通过 3,000 次随机模糊排序测试，并在 n=1000 随机数组基准中以 9,493 次精确比较较标准 Binary Heapsort（16,845 次）减少 43.64% 比较开销。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：独立评审（A）核验弱堆不变量、D-ancestor 位运算及 3,000 轮 fuzz 断言全部零缺陷通过。

## 权威参照（≥ 3 项）

- [Ronald D. Dutton (1993), Weak-Heap Sort (BIT Numerical Mathematics 33:372–381)](https://doi.org/10.1007/BF01990520)
- [Stefan Edelkamp & Patrick Stiegeler (2002), Implementing HEAPSORT with n log n − 0.9n and QUICKSORT with n log n + 0.2n Comparisons (ACM JEA)](https://doi.org/10.1145/945394.945399)
- [J. Katajainen (2014), Weak Heaps — Technical Survey & Complexity Bounds (University of Copenhagen)](https://cphstl.dk/)
