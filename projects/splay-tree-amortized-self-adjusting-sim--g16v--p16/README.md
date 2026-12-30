# Sleator-Tarjan 自调整伸展树均摊复杂度与工作集局部性仿真器

- **批次 / 槽位**: `20261230-g16v` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/splay_tree.py`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

从零实现支持 Zig / Zig-Zig / Zig-Zag 伸展旋转的 Sleator-Tarjan 自调整二叉搜索树，内置细粒度旋转分类遥测与工作集局部性深度追踪，验证高频热点键访问深度快速收敛至 O(log k)。

## 核心机制

每次插入、查找与删除均维护完整父指针不变量并将访问节点伸展至根部，提供 zig/zig_zig/zig_zag/rotations 细粒度计数器与 reset_stats() 接口。

## V2–V3 实测结果与验收结论

Python 单元测试 2/2 通过，验证 typing.get_type_hints 正常解析、增删后全树父指针不变量与 BST 中序有序性，256 节点树中 4 个热点键稳态平均访问深度 <4.5。

## V2 独立对抗评审整改摘要

- 修复 P0/P1 类型注解缺陷：补充导入 Tuple 与 Dict，消除 typing.get_type_hints(SplayTree.find) 抛出 NameError。
- 补齐 zig_count / zig_zig_count / zig_zag_count 细粒度遥测与 reset_stats()，单测新增全树 parent 指针不变量断言与空树边界检查。

## 参考项目与文献

- https://www.cs.princeton.edu/courses/archive/fall03/cs528/handouts/self%20binary.pdf
- https://www.semanticscholar.org/paper/Self-adjusting-binary-search-trees-Sleator-Tarjan/bb3c073053d93d6abfef9a9c76ec2c5d7f09c313
- https://en.wikipedia.org/wiki/Splay_tree
- https://opendsa-server.cs.vt.edu/ODSA/Books/duke/cs201/spring-2025/MW/html/Splay.html
