# 左偏树 (Leftist Tree) O(log n) 可合并优先队列引擎

- **项目编号**：`leftist-tree-meldable-heap-engine--gem20a7--p16`（Batch `20261230-gem-20a7` / `P16`）
- **类别**：`D` — 数据结构与算法引擎
- **入口文件**：`leftist_tree.py`
- **当前状态**：`已完成`（`V3`）

## 简介

纯 Python 迭代式右脊合并（无递归栈溢出风险）左偏树最小堆引擎，支持 O(log n) push/pop_min/meld 合并、不可比较负载安全处理与完整左偏不变量（npl(left)>=npl(right)）运行时自检。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #2 经 2,000 次跨 5 堆随机交错 push/pop_min/peek/meld 压测与 Python heapq 逐项比对、5,000 递增插入验证右脊长度 12==floor(log2(5001)) 及空堆/自合并边界测试，结论 PASS（0 CRITICAL/MAJOR）。
- **V3**：保留经 2,000 次压测与不变量认证的迭代左偏树实现，完成元数据与文档归档。

## 参考资料

- [Clark Allan Crane (1972) — Linear Lists and Priority Queues as Balanced Binary Trees (Stanford PhD Thesis)](https://en.wikipedia.org/wiki/Leftist_tree)
- [Donald E. Knuth — The Art of Computer Programming, Vol. 3 (Section 5.2.3)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Mark Allen Weiss — Data Structures and Algorithm Analysis (Leftist Heaps)](https://users.cs.fiu.edu/~weiss/)
