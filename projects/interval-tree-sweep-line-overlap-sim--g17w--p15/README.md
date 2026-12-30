# 自平衡 AVL 增强区间树与扫描线（Sweep-Line）区间重叠仿真引擎

- **批次 / 槽位**: `20261230-g17w` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/interval_tree.py`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

实现维护子树最大右端点（max_hi）的完整自平衡 AVL 增强区间树（支持 O(log n) 插入、删除、点刺查询与区间重叠查询），并与 O(n log n + k) 扫描线批量重叠检测及暴力基线进行全量等价验证。

## 核心机制

在 AVL 左旋/右旋与节点删除（含双子节点后继替换）过程中同步维护节点高度与子树 max_hi 不变量，严格拦截 NaN 与 lo>hi 非法区间。

## V2–V3 实测结果与验收结论

全部单元测试 PASS（随机插删混合压力测试验证 AVL 平衡因子、max_hi 不变量、区间重叠与扫描线结果 100% 精确一致，并拦截 NaN 区间）。

## V2 独立对抗评审整改摘要

- 补齐完整的自平衡 AVL delete() 实现（含双子节点中序后继替换、回溯重平衡与 max_hi 重算）。
- 新增 math.isnan / math.isinf 区间端点校验，杜绝 NaN 静默破坏 BST 序。

## 参考项目与文献

- https://en.wikipedia.org/wiki/Interval_tree
- https://en.wikipedia.org/wiki/Sweep_line_algorithm
- https://ocw.mit.edu/courses/6-046j-introduction-to-algorithms-sma-5503-fall-2005/resources/lecture-11-augmenting-data-structures-dynamic-order-statistics-interval-trees/
