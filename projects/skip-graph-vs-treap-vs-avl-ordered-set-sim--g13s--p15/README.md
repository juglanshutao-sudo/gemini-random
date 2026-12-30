# 跳表、Treap 与 AVL 平衡有序集合对比引擎

- **批次 / 槽位**: `20261230-g13s` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/ordered_sets.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `not_applicable_library`

## 项目简介

从零实现确定性自平衡 AVL 树、随机堆序 Treap 与多层概率跳表（SkipList）三种经典有序集合，支持插入、删除、成员查询、范围查询以及前驱/后继检索，并内置微基准命令行对比器。

## 核心机制

Treap 采用无浮点偏移假设的 `_split_le` / `_split_lt` 通用比较分裂原语，确保对整数、浮点数与字符串键均严格正确；AVL 树维护高度因子并通过 LL/RR/LR/RL 四类旋转保证严格 $O(\log n)$ 最坏深度。

## V2–V3 实测结果与验收结论

全部 V2 有序集合一致性与边界测试 PASS：在随机插删序列、浮点数键与字符串键上，AVL、Treap 与 SkipList 的中序遍历、范围查询、`predecessor` 与 `successor` 结果与参考有序列表 100% 一致，CLI 基准入口运行正常。

## V2 独立对抗评审整改摘要

- 修复 BLOCKER：重构 `TreapSet.delete` 使用通用 `_split_le` 替代 `key - 1` 整数假设，彻底支持浮点数与字符串等任意可比较键类型。
- 为三种数据结构统一补齐 `predecessor` 与 `successor` 查询接口，并新增一键对比 CLI 基准入口。

## 参考项目与文献

- https://courses.csail.mit.edu/6.006/fall09/recitations/recitation04.pdf
- https://faculty.washington.edu/aragon/pubs/rst96.pdf
- https://homepage.divms.uiowa.edu/~ghosh/skip.pdf
- https://cp-algorithms.com/data_structures/treap.html
