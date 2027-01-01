# LSD 基数排序（Base-256）vs 快速/归并/堆排序与 C-Timsort 12 种子探索实验

- **项目 ID**：`radix-lsd-vs-quicksort-mergesort-heapsort-lab--gem101y7--p12`
- **批次 / 槽位**：`20270102-gem-101y7` / `P12`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（N∈{2000,8000,20000}，32-bit 无符号整数）对照实验：检验 Base-256 LSD 基数排序相对比较排序的 ≥2× 加速假设。实测 N=20,000 下相对纯 Python 快速/归并/堆排序分别达 2.48× / 3.29× / 4.96×（全部直接 2× 配对 t > 2.201），但弱于 C 语言实现的内置 Timsort（0.47×）。官方结论：有条件成立。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 3 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）修复 paired_t 负值分支、加入 32-bit 输入范围断言、增设 C-Timsort (sorted) 现实参照基线及 H0: T_base - 2*T_radix <= 0 直接检验，结论诚实限定为“有条件成立”。

## 权威参照（≥3）

- [Knuth, D. E. (1998): TAOCP Vol. 3 — Radix Sorting (Sec. 5.2.5)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Sedgewick, R. & Wayne, K. (2011): Algorithms (4th ed., Ch. 5.1 LSD String/Radix Sort)](https://algs4.cs.princeton.edu/51radix/)
- [CPython Objects/listsort.txt (Timsort Implementation)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
