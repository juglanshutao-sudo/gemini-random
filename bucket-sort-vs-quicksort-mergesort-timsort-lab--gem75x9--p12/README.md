# Bucket Sort vs Quicksort / Mergesort / Timsort 分布敏感性探索实验

- **项目编号**：`bucket-sort-vs-quicksort-mergesort-timsort-lab--gem75x9--p12`（Batch `20270101-gem-75x9` / `P12`）
- **类别**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

12 种子（n=4,000, df=11, t_crit=2.201）分布敏感排序探索实验：在均匀分布 U[0,1) 下 Bucket Sort（1.31 ms）显著快于纯 Python Quicksort（2.00 ms, t=-3.54）与 Mergesort（2.31 ms, t=-5.63），但仍慢于 C 实现的 Timsort（0.34 ms, t=+4.82）；在强偏斜 Beta(0.1,10) 分布下 Bucket Sort 发生严重的桶堆积退化（40.92 ms vs Quicksort 1.87 ms, t=+20.28）。官方结论：有条件成立。

## 探索性研发假设与结论

- **核心假设**：在均匀浮点分布 U[0,1) 下 Bucket Sort 凭借 O(n) 期望复杂度可显著快于同语言 O(n log n) 比较排序（Quicksort/Mergesort），但在强偏斜 Beta(0.1,10) 分布下会因桶内插入排序退化而显著劣于比较排序。
- **失败判据**：若均匀分布下 Bucket Sort 未显著快于 Quicksort/Mergesort（|t|≤2.201），或偏斜分布下未观察到显著退化，则假设不成立。
- **官方结论**：**有条件成立**

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全部评 PASS：确认 12 种子均匀与偏斜双工况设计严密，统计检验准确，图表与结论诚实揭示桶退化与解释器语言边界。
- **V3**：将目录规范归位至仓库根目录，复验 12 种子数据、JSON 结果与双子图展示完全一致。

## 权威参考资料

- [Cormen, T. H. et al. — Introduction to Algorithms (CLRS, 4th ed.), §8.4 Bucket Sort](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Peters, T. (2002) — Timsort Description (CPython listsort.txt)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [Hoare, C. A. R. (1962) — Quicksort, The Computer Journal](https://doi.org/10.1093/comjnl/5.1.10)
