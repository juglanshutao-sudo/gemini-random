# Galperin-Rivest 替罪羊树（α-权重平衡 BST）引擎（-O 安全不变量校验）

- **批次 / 槽位**：`20270101-g45f` / `P16`
- **分类**：`G`（探索研发：`False`，真实需求：`False`）
- **入口**：`src/engine.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

无需节点额外高度/颜色位、仅依赖局部拍平重构维持 α-权重平衡的 Galperin-Rivest 替罪羊树引擎，支持插入、延迟删除重构、闭区间范围查询与 `python3 -O` 下仍生效的显式不变量校验器。

## 核心机制与 V2 整改结论

V2 在 `verify_invariants()` 中补齐替罪羊树核心高度上界验证 `max_depth <= floor(log_{1/alpha}(max_size)) + 1`（R5 P2），并在 `python3 -O` 模式下全程通过有序插入与大比例删除重构测试。

## 真实参照项目与差距分析

- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/abseil/abseil-cpp
- https://github.com/gcc-mirror/gcc

**差距分析**：红黑树（libstdc++）与 B-Tree（Abseil/SortedContainers）在每个节点维护颜色或高扇出块；替罪羊树零每节点平衡元数据，通过可调 α 在查询高度与重构摊销成本间提供连续权衡。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 实测验证 `alpha=0.55/0.7/0.9` 下 300 次有序插入与清空删除均严格维持高度界，指出 `verify_invariants()` 未显式断言高度上界。V2 已补全并通过 `-O` 验证。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
