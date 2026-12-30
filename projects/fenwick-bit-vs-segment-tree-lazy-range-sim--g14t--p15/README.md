# 区间数据结构对标模拟器 (Fenwick BIT vs Lazy Segment Tree vs Sparse Table)

- **批次 / 槽位**: `20261230-g14t` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/range_structures.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `not_applicable_library_sim`

## 项目简介

从零实现支持 $O(\log N)$ 二分查找的树状数组（Fenwick BIT）、支持区间加/区间赋值/区间求和与最值的懒标记线段树（Lazy Segment Tree）以及 $O(1)$ 静态 RMQ 稀疏表（Sparse Table），提供随机操作序列对拍验证与内存/耗时权衡基准。

## 核心机制

懒标记线段树同时维护 `lazy_set`（优先）与 `lazy_add` 双延迟标记，正确处理先赋值后加与先加后赋值的组合语义；完整覆盖空数组构建、`l > r` 非法查询区间的边界防护。

## V2–V3 实测结果与验收结论

全部 V2 对拍与边界单测 PASS：500+ 轮随机混合区间加、区间赋值、区间求和与区间最值查询与暴力参考数组 100% 零误差一致，空数组与 `l > r` 边界防护验证通过。

## V2 独立对抗评审整改摘要

- 为 `LazySegmentTree` 补齐 `range_assign`（区间赋值）与 `range_max`（区间最值）并正确处理双懒标记下推优先级。
- 为 `SparseTableRMQ` 增加空数组安全防护，并为 `FenwickTree` 增加 `l > r` 区间校验。

## 参考项目与文献

- https://blogs.asarkar.com/assets/docs/algorithms/Fenwick%20Tree%20-%20Fenwick.pdf
- https://cp-algorithms.com/data_structures/fenwick.html
- https://cp-algorithms.com/data_structures/segment_tree.html
- https://cp-algorithms.com/data_structures/sparse-table.html
