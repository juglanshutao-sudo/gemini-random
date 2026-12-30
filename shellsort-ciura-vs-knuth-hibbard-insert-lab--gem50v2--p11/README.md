# Shellsort Ciura 步长序列 vs Knuth、Hibbard 与插入排序多工况探索实验

- **批次 / 槽位**：`20261231-gem-50v2` / `P11`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 简介
在 n=4000 三种分布工况 × 12 种子（5001..5012）上以精确比较次数对比 Ciura、Knuth、Hibbard 与插入排序。官方结论：有条件成立（R1 随机排列下 Ciura 66.6k 较 Knuth 77.0k 降 13.52%, t=-15.184，较 Hibbard 80.1k 降 16.88%, t=-21.543；R2 95% 近乎有序下插入排序 4.5k 胜出，Ciura 因多出大步长扫描轮次输于 Knuth 27.4k）。

## V3 独立评审修复与复验
三名独立评审一致确认比较计数、排序断言与有条件成立结论严格一致，并在报告中显式解释 R2 的多 pass 扫描开销。

## 权威参照
- [Ciura (2001) — Best Increments for the Average Case of Shellsort, FCT 2001 LNCS 2138](https://doi.org/10.1007/3-540-44669-9_12)
- [Knuth — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Sedgewick — Analysis of Shellsort and Related Algorithms](https://sedgewick.io/wp-content/themes/sedgewick/papers/1996Shellsort.pdf)
