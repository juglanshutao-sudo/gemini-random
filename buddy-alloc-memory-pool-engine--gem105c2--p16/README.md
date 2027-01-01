# Binary Buddy Allocator 2 次幂内存池分裂与 XOR 伙伴合并引擎

- **项目编号**: `buddy-alloc-memory-pool-engine--gem105c2--p16`
- **批次**: `20270102-gem-105c2`（槽位 `P16`）
- **分类**: F · 系统算法与核心数据结构引擎
- **入口文件**: `buddy_allocator.py`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

零依赖 Python 二进制伙伴系统内存池引擎，实现 O(log N) 按需逐级分裂、XOR 地址伙伴递归合并、内外碎片率实时统计与全覆盖对齐不变式校验；V3 强化已分配块对齐及未合并伙伴对检测并扩充边界单测。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（PASS）：test_buddy.py 与额外边界测试全过；建议在 verify_invariants() 中增加已分配块对齐与同阶未合并伙伴对检查，并在单测中显式覆盖 double-free、负尺寸与单块池。
4. **V3**: 强化 verify_invariants() 校验已分配块对齐与无遗漏伙伴对，test_buddy.py 扩充至 4 组单测覆盖 double-free、超限/负尺寸与 min_block==total_size 并全部通过。

## 权威参照（≥ 3 项）

- [Knuth, D. E. — The Art of Computer Programming, Vol. 1 (Section 2.5: Buddy System)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Knowlton, K. C. (1965) — A Fast Storage Allocator (Communications of the ACM)](https://doi.org/10.1145/365628.365655)
- [Linux Kernel Documentation — Physical Memory Management & Buddy Allocator](https://docs.kernel.org/mm/page_allocation.html)
